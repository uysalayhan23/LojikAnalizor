"""LA05 page-local eight-channel waveform controls and rendering."""
from tkinter import ttk
from gui import COLORS
from timing_core import metrics, first_delay
from event_core import PERIOD_US
from dwell_reference import coverage
from wave_view import Viewport
from wave_edges import EdgeIndex


def time_ms(tick):
    us=tick*PERIOD_US
    return f'{us//1000}.{us%1000:03d}'


class WaveWorkbench:
    def init_wave_controls(self):
        bar=ttk.Frame(self.window,padding=3);bar.pack(fill='x',before=self.canvas)
        self.wave_buttons={}
        for key,tr,en,fn in (
            ('in','Yakınlaştır +','Zoom +',lambda:self.wave_zoom(True)),
            ('out','Uzaklaştır −','Zoom −',lambda:self.wave_zoom(False)),
            ('left','← Kaydır','← Pan',lambda:self.wave_pan(-1)),
            ('right','Kaydır →','Pan →',lambda:self.wave_pan(1)),
            ('fit','Tüm sayfa','Fit page',self.wave_fit),
            ('focus','Teşhis konumu','Diagnostic marker',self.wave_focus),
        ):
            b=ttk.Button(bar,text=self.t(tr,en),command=fn);b.pack(side='left',padx=2);self.wave_buttons[key]=b
        self.wave_label=ttk.Label(bar);self.wave_label.pack(side='left',padx=4,fill='x',expand=True)
        self.wave_scroll=ttk.Scrollbar(self.window,orient='horizontal',command=self.wave_scroll_command)
        self.wave_scroll.pack(fill='x',before=self.info)
        edgebar=ttk.Frame(self.window,padding=3);edgebar.pack(fill='x',before=self.canvas)
        ttk.Label(edgebar,text=self.t('Kenar (kaynak CH)','Edge (source CH)')).pack(side='left')
        self.edge_mode=ttk.Combobox(edgebar,state='readonly',values=(self.t('Örnek','Sample'),self.t('Kenara hizala','Snap to edge')),width=15);self.edge_mode.current(0);self.edge_mode.pack(side='left',padx=3)
        self.edge_polarity=ttk.Combobox(edgebar,state='readonly',values=(self.t('Tümü','Both'),self.t('Yükselen','Rising'),self.t('Düşen','Falling')),width=10);self.edge_polarity.current(0);self.edge_polarity.pack(side='left',padx=3)
        self.edge_cursor=ttk.Combobox(edgebar,state='readonly',values=('A','B'),width=3);self.edge_cursor.current(0);self.edge_cursor.pack(side='left',padx=3)
        self.edge_buttons={}
        for direction,tr,en in ((-1,'← Önceki kenar','← Previous edge'),(1,'Sonraki kenar →','Next edge →')):
            b=ttk.Button(edgebar,text=self.t(tr,en),command=lambda d=direction:self.edge_step(d));b.pack(side='left',padx=3);self.edge_buttons[direction]=b
        for widget in (self.edge_mode,self.edge_polarity,self.edge_cursor):widget.bind('<<ComboboxSelected>>',lambda e:self.draw())
        self.edge_note=ttk.Label(edgebar);self.edge_note.pack(side='left',padx=4,fill='x',expand=True)
        self.draw()

    def current_view(self):
        if getattr(self,'_wave_source',None) is not self.segments:
            self._wave_source=self.segments
            self.wave_view=Viewport(self.segments) if self.segments else None
            self.edge_index=EdgeIndex(self.segments) if self.segments else None
        return getattr(self,'wave_view',None)

    def refresh_wave(self):
        if not hasattr(self,'wave_buttons'):return
        v=self.current_view();j=self.active_jump;ready=v is not None and not self.worker and not self.closing
        enabled={'in':ready and v.span>1,'out':ready and v.span<v.total,
                 'left':ready and v.lo>v.start,'right':ready and v.hi<v.end,
                 'fit':ready and v.span<v.total,'focus':ready and j is not None and j.page==self.page_no}
        for k,b in self.wave_buttons.items():b.configure(state='normal' if enabled[k] else 'disabled')
        self.refresh_edges(ready)
        if not v:self.wave_scroll.set(0,1);self.wave_label.configure(text='');return
        self.wave_scroll.set(*v.fractions())
        outside=j is not None and not v.lo<=j.tick<v.hi
        self.wave_label.configure(text=f'{v.total/v.span:.2f}× | {v.lo}–{v.hi} tick'+(' | '+self.t('İşaret dışarıda','Marker offscreen') if outside else ''))

    def edge_filter(self):return (None,1,0)[self.edge_polarity.current()]

    def refresh_edges(self,ready):
        if not hasattr(self,'edge_buttons'):return
        for w in (self.edge_mode,self.edge_polarity,self.edge_cursor):w.configure(state='readonly' if ready else 'disabled')
        channel=self.channel.get()-1;which=self.edge_cursor.current()
        for direction,b in self.edge_buttons.items():
            possible=ready and self.edge_index.adjacent(self.cursors[which],channel,self.edge_filter(),direction) is not None
            b.configure(state='normal' if possible else 'disabled')
        self.edge_note.configure(text=f'CH{channel+1} / '+('AB'[which]))

    def edge_step(self,direction):
        v=self.current_view()
        if not v or self.worker or self.closing:return
        which=self.edge_cursor.current();edge=self.edge_index.adjacent(self.cursors[which],self.channel.get()-1,self.edge_filter(),direction)
        if edge is None:return
        tick=edge[0];self.cursors[which]=tick
        if not v.lo<=tick<v.hi:v.focus(tick)
        self.draw()

    def wave_action(self,fn):
        v=self.current_view()
        if not v or self.worker or self.closing:return
        fn(v);self.draw()

    def wave_zoom(self,inward):
        j=self.active_jump
        self.wave_action(lambda v:v.zoom(inward,j.tick if j and v.lo<=j.tick<v.hi else None))

    def wave_pan(self,direction):self.wave_action(lambda v:v.pan(direction))
    def wave_fit(self):self.wave_action(lambda v:v.fit())
    def wave_focus(self):
        if self.active_jump:self.wave_action(lambda v:v.focus(self.active_jump.tick))

    def wave_scroll_command(self,*args):
        if args[0]=='moveto':self.wave_action(lambda v:v.moveto(args[1]))
        elif args[0]=='scroll':self.wave_action(lambda v:v.pan(int(args[1])))

    def cursor(self,event,which):
        v=self.current_view()
        if not v or self.worker or self.closing:return
        tick=v.snap(event.x-65,max(1,self.canvas.winfo_width()-80))
        if tick is None:return
        if hasattr(self,'edge_mode') and self.edge_mode.current()==1:
            edge=self.edge_index.nearest(tick,self.channel.get()-1,self.edge_filter(),v.lo,v.hi)
            if edge is None:return
            tick=edge[0]
        self.cursors[which]=tick;self.draw()

    def draw(self):
        c=self.canvas;c.delete('all');v=self.current_view()
        self.page_label.configure(text=f'{self.page_no+1 if v else 0}/{len(self.index.offsets) if self.index else 0}')
        self.refresh_wave()
        if not v:self.info.configure(text=self.t('Gözlenen aralık yok','No observed interval'));return
        w=max(1,c.winfo_width()-80);h=max(1,c.winfo_height()-45);row=h/8
        x=lambda t:65+w*(t-v.lo)/v.span
        visible=v.visible()
        for a,b in v.gaps():
            c.create_rectangle(x(a),22,x(b),22+h,fill='#334155',outline='',stipple='gray50',tags='unobserved')
        for tick in sorted({v.lo+v.span*i//5 for i in range(6)}):
            c.create_line(x(tick),22,x(tick),22+h,fill='#344155',tags='time_grid')
            c.create_text(x(tick),12,text=time_ms(tick)+' ms',fill='white',font=('TkDefaultFont',9),tags='time_grid')
        for bit in range(8):
            y=22+bit*row;tag=f'channel_{bit+1}'
            c.create_text(8,y+row/2,text=f'CH{bit+1}',anchor='w',fill=COLORS[bit],tags=tag)
            c.create_line(65,y+row,65+w,y+row,fill='#263448')
            previous=None
            for a,b,state in visible:
                yy=y+row*(.2 if state&(1<<bit) else .8)
                if previous and previous[0]==a and previous[1]!=yy:
                    c.create_line(x(a),previous[1],x(a),yy,fill=COLORS[bit],width=2,tags=tag)
                c.create_line(x(a),yy,x(b),yy,fill=COLORS[bit],width=2,tags=tag);previous=(b,yy)
        for name,tick,col in zip('AB',self.cursors,('#f87171','#facc15')):
            if v.lo<=tick<=v.hi:
                c.create_line(x(tick),22,x(tick),22+h,fill=col,dash=(4,3),tags='cursor_'+name)
                c.create_text(x(tick),22+h-2,text=name,fill=col,anchor='se',tags='cursor_'+name)
                polarity=self.edge_index.at(tick,self.channel.get()-1)
                if polarity is not None:
                    yy=22+(self.channel.get()-1)*row+row*(.2 if polarity else .8);xx=x(tick)
                    c.create_oval(xx-4,yy-4,xx+4,yy+4,fill=col,outline='white',tags=('edge_marker','edge_'+name))
        j=self.active_jump
        if j and j.page==self.page_no and v.lo<=j.tick<v.hi:
            c.create_line(x(j.tick),22,x(j.tick),22+h,fill='#fb923c',width=3,tags='diagnostic_jump')
            c.create_text(x(j.tick),26,text=f'#{j.ordinal} | {j.tick}',fill='#fb923c',anchor='nw' if x(j.tick)<c.winfo_width()-140 else 'ne',tags='diagnostic_jump')
        cov=coverage(self.index) if self.index else 'unknown'
        c.create_text(65,c.winfo_height()-6,anchor='sw',fill='#cbd5e1',text=self.t('Yalnız gözlenen sayfa • ','Observed page only • ')+cov,tags='coverage')
        a,b=sorted(self.cursors)
        states=[]
        for name,tick in zip('AB',self.cursors):
            raw=v.sample(tick);polarity=self.edge_index.at(tick,self.channel.get()-1)
            label='' if polarity is None else (' ↑' if polarity else ' ↓')
            states.append(f'{name}={time_ms(tick)} ms ['+(f'{raw:02X}' if raw is not None else self.t('sınır/örnek yok','boundary/no sample'))+']'+label)
        prefix=' | '.join(states)
        if a==b:self.info.configure(text=prefix+' | A = B');return
        try:
            region=self.edge_index.measurement_block(a,b)
            m=metrics(region,self.channel.get()-1,a,b);d=first_delay(region,self.channel.get()-1,self.target.get()-1,a,b)
            detail=self.edge_index.interval(a,b,self.channel.get()-1)
        except ValueError:self.info.configure(text=prefix+' | '+self.t('Kesintisiz ölçüm aralığı yok','No contiguous measurement interval'));return
        kinds={'span':self.t('Aralık','Span'),'high':'HIGH','low':'LOW','period':self.t('Tek periyot','One period')}
        prefix+=f" | CH{self.channel.get()} {kinds[detail['kind']]} {detail['ticks']} tick | "+self.t('Kenar','Edges')+f"={detail['edges']}"
        fmt=lambda n:'—' if n is None else f'{n:.3f}'
        self.info.configure(text=prefix+f" | Δt={m['delta_us']} µs | CH{self.channel.get()} {fmt(m['frequency_hz'])} Hz  {fmt(m['duty_pct'])}% | HIGH/LOW µs {m['high_us'][:5]}/{m['low_us'][:5]} | CH{self.target.get()} Δrise={fmt(d)} µs")
