"""LA05 page-local eight-channel waveform controls and rendering."""
import tkinter as tk
from pathlib import Path
from tkinter import ttk
from gui import COLORS
from timing_core import metrics, first_delay
from event_core import PERIOD_US
from dwell_reference import coverage
from wave_view import Viewport
from wave_edges import EdgeIndex
from wave_display_controls import WaveDisplayControls
from wave_bookmarks import live


def time_ms(tick):
    us=tick*PERIOD_US
    return f'{us//1000}.{us%1000:03d}'


class WaveWorkbench(WaveDisplayControls):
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
        edgebar=self.section_row('edges',padding=3)
        ttk.Label(edgebar,text=self.t('Kenar (kaynak CH)','Edge (source CH)')).pack(side='left')
        self.edge_mode=ttk.Combobox(edgebar,state='readonly',values=(self.t('Örnek','Sample'),self.t('Kenara hizala','Snap to edge')),width=15);self.edge_mode.current(0);self.edge_mode.pack(side='left',padx=3)
        self.edge_polarity=ttk.Combobox(edgebar,state='readonly',values=(self.t('Tümü','Both'),self.t('Yükselen','Rising'),self.t('Düşen','Falling')),width=10);self.edge_polarity.current(0);self.edge_polarity.pack(side='left',padx=3)
        self.edge_cursor=ttk.Combobox(edgebar,state='readonly',values=('A','B'),width=3);self.edge_cursor.current(0);self.edge_cursor.pack(side='left',padx=3)
        self.edge_buttons={}
        for direction,tr,en in ((-1,'← Önceki kenar','← Previous edge'),(1,'Sonraki kenar →','Next edge →')):
            b=ttk.Button(edgebar,text=self.t(tr,en),command=lambda d=direction:self.edge_step(d));b.pack(side='left',padx=3);self.edge_buttons[direction]=b
        for widget in (self.edge_mode,self.edge_polarity,self.edge_cursor):widget.bind('<<ComboboxSelected>>',lambda e:self.draw())
        self.edge_note=ttk.Label(edgebar);self.edge_note.pack(side='left',padx=4,fill='x',expand=True)
        pairbar=self.section_row('edges',padding=3)
        self.pair_mode=ttk.Combobox(pairbar,state='readonly',values=(self.t('Ortak CH','Shared CH'),self.t('Bağımsız A/B','Independent A/B')),width=17);self.pair_mode.current(0);self.pair_mode.pack(side='left',padx=3)
        self.pair_channels=[];self.pair_polarities=[]
        for name,initial in (('A',0),('B',1)):
            ttk.Label(pairbar,text=name).pack(side='left',padx=3)
            ch=ttk.Combobox(pairbar,state='readonly',values=tuple(f'CH{i}' for i in range(1,9)),width=5);ch.current(initial);ch.pack(side='left');self.pair_channels.append(ch)
            pol=ttk.Combobox(pairbar,state='readonly',values=(self.t('Tümü','Both'),self.t('Yükselen','Rising'),self.t('Düşen','Falling')),width=10);pol.current(0);pol.pack(side='left',padx=3);self.pair_polarities.append(pol)
        for widget in (self.pair_mode,*self.pair_channels,*self.pair_polarities):widget.bind('<<ComboboxSelected>>',lambda e:self.draw())
        display=self.section_row('edges',padding=3)
        ttk.Label(display,text=self.t('Görünür CH','Visible CH')).pack(side='left',padx=3)
        self.channel_visibility=[tk.BooleanVar(self.window,value=True) for _ in range(8)]
        self.visibility_buttons=[]
        for bit,var in enumerate(self.channel_visibility):
            b=ttk.Checkbutton(display,text=f'CH{bit+1}',variable=var,command=lambda bit=bit:self.change_visibility(bit))
            b.pack(side='left',padx=1);self.visibility_buttons.append(b)
        self.show_all_button=ttk.Button(display,text=self.t('Tüm kanallar','All channels'),command=self.show_all_channels)
        self.show_all_button.pack(side='left',padx=3)
        self.init_display_profile()
        self.pair_info=ttk.Label(self.window,wraplength=1050,padding=4);self.pair_info.pack(fill='x',before=self.status)
        self.cycle_info=ttk.Label(self.window,justify='left',padding=3)
        self.cycle_info.bind('<Configure>',lambda e:self.section_resize(),add='+')
        self.cycle_focus_bar=ttk.Frame(self.window,padding=2)
        self.cycle_focus_bar.bind('<Configure>',lambda e:self.section_resize(),add='+')
        ttk.Label(self.cycle_focus_bar,text=self.t('Odak:','Focus:')).pack(side='left',padx=2)
        self.cycle_focus_buttons=[]
        for i in range(3):
            b=ttk.Button(self.cycle_focus_bar,command=lambda i=i:self.focus_cycle_edge(i))
            b.pack(side='left',padx=2);self.cycle_focus_buttons.append(b)
        self.cycle_fit_bar=ttk.Frame(self.cycle_focus_bar,padding=2)
        self.cycle_fit_bar.bind('<Configure>',lambda e:self.section_resize(),add='+')
        ttk.Label(self.cycle_fit_bar,text=self.t('Sığdır:','Fit:')).pack(side='left',padx=3)
        self.cycle_fit_buttons={}
        for key,tr,en in (('high','HIGH','HIGH'),('low','LOW','LOW'),('full','Tam çevrim','Full cycle')):
            b=ttk.Button(self.cycle_fit_bar,text=self.t(tr,en),width=11 if key=='full' else 6,command=lambda k=key:self.fit_cycle_interval(k))
            b.pack(side='left',padx=2);self.cycle_fit_buttons[key]=b
        self.cycle_previous=None
        self.cycle_return_button=ttk.Button(self.cycle_focus_bar,text=self.t('↶ Geri','↶ Back'),command=self.restore_cycle_view)
        self.cycle_neighbor_buttons={}
        for step,tr,en in ((-1,'← Ç','← C'),(1,'Ç →','C →')):
            button=ttk.Button(self.cycle_focus_bar,text=self.t(tr,en),width=4,
                              command=lambda step=step:self.pair_report_review.open_main_neighbor(step))
            self.cycle_neighbor_buttons[step]=button
        self.cycle_neighbor_info=ttk.Label(self.window,justify='left',padding=0)
        self.cycle_neighbor_info.bind('<Configure>',lambda e:self.section_resize(),add='+')
        self.draw()

    def visible_bits(self):
        return tuple(i for i,var in enumerate(self.channel_visibility) if var.get()) if hasattr(self,'channel_visibility') else tuple(range(8))

    def change_visibility(self,bit):
        if self.closing:return
        if not self.visible_bits():self.channel_visibility[bit].set(True)
        self.draw()

    def show_all_channels(self):
        if self.closing:return
        for var in self.channel_visibility:var.set(True)
        self.draw()

    def refresh_visibility(self):
        if not hasattr(self,'visibility_buttons'):return
        bits=self.visible_bits()
        for bit,b in enumerate(self.visibility_buttons):
            b.configure(state='disabled' if self.closing or bits==(bit,) else 'normal')
        self.show_all_button.configure(state='normal' if len(bits)<8 and not self.closing else 'disabled')

    def hidden_note(self,channels):
        bits=self.visible_bits();hidden=[name for name,bit in channels if bit not in bits]
        return (' | '+self.t('Gizli: ','Hidden: ')+', '.join(hidden)) if hidden else ''

    def independent_pair(self):return hasattr(self,'pair_mode') and self.pair_mode.current()==1

    def edge_channel(self,which):return self.pair_channels[which].current() if self.independent_pair() else self.channel.get()-1

    def pair_summary(self):
        if not hasattr(self,'pair_info'):return
        if not self.independent_pair() or not self.current_view():self.pair_info.configure(text='');return
        a,b=self.cursors;ca,cb=(self.edge_channel(i) for i in (0,1))
        hidden=self.hidden_note(((f'A CH{ca+1}',ca),(f'B CH{cb+1}',cb)))
        try:r=self.edge_index.pair(a,b,ca,cb,self.edge_filter(0),self.edge_filter(1))
        except ValueError:self.pair_info.configure(text=f'A {self.channel_identity(ca)} → B {self.channel_identity(cb)} | '+self.t('A→B: iki uygun gerçek kenar ve kesintisiz gözlem gerekli.','A→B: two matching observed edges in one contiguous block required.')+hidden);return
        kinds={'after':self.t('B sonra','B after A'),'before':self.t('B önce','B before A'),'same_tick':self.t('Aynı gözlenen tick; fiziksel eşzamanlılık kanıtı değil','Same observed tick; not proof of physical simultaneity'),'same_edge':self.t('Aynı kenar','Same edge')}
        arrow=lambda p:'↑' if p else '↓'
        self.pair_info.configure(text=f"A {self.channel_identity(ca)}{arrow(r['a'])} → B {self.channel_identity(cb)}{arrow(r['b'])} | B−A={r['ticks']:+d} tick / {r['us']:+d} µs | "+kinds[r['kind']]+hidden)

    def current_view(self):
        if getattr(self,'_wave_source',None) is not self.segments:
            self._wave_source=self.segments
            self.wave_view=Viewport(self.segments) if self.segments else None
            self.edge_index=EdgeIndex(self.segments) if self.segments else None
        return getattr(self,'wave_view',None)

    def cycle_measurement_key(self):
        return (tuple(self.cursors), self.channel.get(), self.target.get(),
                self.independent_pair(), self.edge_mode.current(),
                tuple(self.edge_channel(i) for i in (0,1)),
                tuple(self.edge_filter(i) for i in (0,1)))

    def observed_cycle_spans(self, ticks, bit):
        """Two complete page-local levels, only if three actual edges bound them."""
        a, b, c = ticks
        block = self.edge_index.measurement_block(a, c)
        if tuple(e for e in self.edge_index.choices(a, bit) if a <= e[0] <= c) != ((a, 1), (b, 0), (c, 1)):
            raise ValueError('Cycle edges changed')
        spans = []
        for start, end, level in ((a, b, 1), (b, c, 0)):
            position = start
            for lo, hi, state in block:
                left, right = max(start, lo), min(end, hi)
                if left >= right:continue
                if left != position or int(bool(state & (1 << bit))) != level:
                    raise ValueError('Cycle coverage changed')
                position = right
            if position != end:raise ValueError('Cycle coverage incomplete')
            spans.append((start, end, level, (end-start)*PERIOD_US))
        return tuple(spans)

    def remember_cycle_marker(self, row, selected):
        # R36 already verified full SHA256 and the three consecutive real edges.
        spans = self.observed_cycle_spans(selected['ticks'], selected['channel']-1)
        if (spans[0][3], spans[1][3], sum(span[3] for span in spans)) != (selected['high_us'], selected['low_us'], selected['total_us']):
            raise ValueError('Cycle nominal duration changed')
        self.cycle_previous=None
        self.cycle_marker = dict(index=self.index, segments=self.segments, spans=spans,
                                 path=row['path'], sha256=row['sha256'], page=row['page'],
                                 channel=selected['channel']-1, ticks=selected['ticks'], role=selected['role'],
                                 measurement=self.cycle_measurement_key())

    def valid_cycle_marker(self):
        m=getattr(self,'cycle_marker',None)
        if m is None:
            self.cycle_previous=None
            return None
        try:
            if (self.index is not m['index'] or self.segments is not m['segments']
                    or self.page_no!=m['page'] or str(self.index.path)!=m['path']
                    or self.cycle_measurement_key()!=m['measurement']
                    or self.edge_index.at(m['ticks'][1],m['channel'])!=0):
                raise ValueError('Cycle context changed')
            live(self.index)
        except (ValueError,OSError):
            self.cycle_marker=None
            self.canvas.delete('cycle_middle')
            self.canvas.delete('cycle_span')
            return None
        return m

    def refresh_cycle_summary(self, marker, view):
        """Separate full nominal cycle metrics from the actually visible trace."""
        label=getattr(self,'cycle_info',None)
        if label is None:return
        if marker is None or view is None:
            if label['text']:label.configure(text='')
            if label.winfo_manager():
                label.pack_forget()
                self.section_resize()
            return
        high,low=marker['spans'];total=high[3]+low[3]
        hidden=marker['channel'] not in self.visible_bits()
        def shown(span):
            a,b,_,_=span
            return 0 if hidden else max(0,min(b,view.hi)-max(a,view.lo))*PERIOD_US
        vh,vl=shown(high),shown(low)
        role=self.t('Referans','Reference') if marker['role']==0 else self.t('Aday','Candidate')
        context=(f"{role} · {Path(marker['path']).name} · P{marker['page']+1} · CH{marker['channel']+1}"
                 f" · SHA256[:12] {marker['sha256'][:12]}")
        full=f"HIGH {high[3]} / LOW {low[3]} / T {total} µs · HIGH/T {100*high[3]/total:.2f}%"
        visible=f"HIGH {vh} / LOW {vl} µs"
        if hidden:visible+=' '+self.t('(kanal gizli)','(channel hidden)')
        elif vh+vl==0:visible+=' '+self.t('(ekran dışında)','(offscreen)')
        elif vh+vl<total:visible+=' '+self.t('(kırpılmış)','(clipped)')
        text=(self.t('Nominal çevrim: ','Nominal cycle: ')+context+'\n'+
              self.t('Tam: ','Full: ')+full+' | '+self.t('Görünür: ','Visible: ')+visible)
        wrap=max(100,self.window.winfo_width()-24)
        if label['text']!=text or int(label['wraplength'])!=wrap:
            label.configure(text=text,wraplength=wrap)
        if not label.winfo_manager():
            label.pack(side='bottom',fill='x',before=self.canvas)
            self.section_resize()

    def refresh_cycle_focus(self, marker, view, ready):
        bar=getattr(self,'cycle_focus_bar',None)
        if bar is None:return
        enabled=bool(ready and marker and marker['channel'] in self.visible_bits())
        for i,(button,tr,en,arrow) in enumerate(zip(self.cycle_focus_buttons,
                ('Başlangıç','Düşen','Bitiş'),('Start','Fall','End'),('↑','↓','↑'))):
            tick=f" {marker['ticks'][i]}" if marker else ''
            button.configure(text=f'{arrow} {self.t(tr,en)}{tick}',state='normal' if enabled else 'disabled')
        if marker is not None and view is not None:
            if not bar.winfo_manager():
                bar.pack(side='bottom',fill='x',before=self.canvas)
                self.section_resize()
        elif bar.winfo_manager():
            bar.pack_forget()
            self.section_resize()

    def focus_cycle_edge(self, ordinal):
        # Explicit viewport-only navigation; never revive a stale cycle or move a cursor.
        if type(ordinal) is not int or not 0<=ordinal<3 or self.worker or self.closing:
            return
        if self.window.grab_current() not in (None,self.window):return
        view=self.current_view();marker=self.valid_cycle_marker()
        if marker is None or view is None:
            self.draw();return
        if marker['channel'] not in self.visible_bits():return
        try:
            if self.observed_cycle_spans(marker['ticks'],marker['channel'])!=marker['spans']:
                raise ValueError('Cycle spans changed')
            tick=marker['ticks'][ordinal]
            # Viewport.focus validates the observed tick and clamps to page bounds.
            self.cycle_view_action(marker,view,lambda v:v.focus(tick))
        except (ValueError,OSError):
            self.cycle_marker=None
            self.draw()

    def refresh_cycle_fit(self, marker, view, ready):
        bar=getattr(self,'cycle_fit_bar',None)
        if bar is None:return
        enabled=bool(ready and marker and marker['channel'] in self.visible_bits())
        for button in self.cycle_fit_buttons.values():
            button.configure(state='normal' if enabled else 'disabled')
        if marker is not None and view is not None:
            if not bar.winfo_manager():
                bar.pack(side='left',padx=5)
                self.section_resize()
        elif bar.winfo_manager():
            bar.pack_forget()
            self.section_resize()

    def fit_cycle_interval(self, key):
        # Fit the exact observed half-open interval, not an inferred pulse or page gap.
        if key not in ('high','low','full') or self.worker or self.closing:return
        if self.window.grab_current() not in (None,self.window):return
        view=self.current_view();marker=self.valid_cycle_marker()
        if marker is None or view is None:
            self.draw();return
        if marker['channel'] not in self.visible_bits():return
        try:
            spans=self.observed_cycle_spans(marker['ticks'],marker['channel'])
            if spans!=marker['spans']:raise ValueError('Cycle spans changed')
            high,low=spans
            start,end={'high':high[:2],'low':low[:2],'full':(high[0],low[1])}[key]
            if not view.start<=start<end<=view.end:raise ValueError('Cycle interval outside page')
            self.cycle_view_action(marker,view,lambda v:v.position(start,end-start))
        except (ValueError,OSError):
            self.cycle_marker=None
            self.draw()

    def cycle_view_action(self, marker, view, action):
        # Save only a successful, changed R40/R41 viewport, never a general undo.
        def apply(v):
            if v is not view:return
            before=(v.lo,v.hi)
            action(v)
            if (v.lo,v.hi)!=before:
                self.cycle_previous=(marker,v,before)
        self.wave_action(apply)

    def previous_cycle_bounds(self, marker, view):
        slot=getattr(self,'cycle_previous',None)
        if slot is None:return None
        saved_marker,saved_view,(lo,hi)=slot
        if marker is None or marker is not saved_marker or view is not saved_view or not view.start<=lo<hi<=view.end:
            self.cycle_previous=None
            return None
        return lo,hi

    def refresh_cycle_return(self, marker, view, ready):
        button=getattr(self,'cycle_return_button',None)
        if button is None:return
        bounds=self.previous_cycle_bounds(marker,view)
        enabled=bool(ready and bounds and bounds!=(view.lo,view.hi) and marker['channel'] in self.visible_bits())
        button.configure(state='normal' if enabled else 'disabled')
        if marker is not None and view is not None:
            if not button.winfo_manager():button.pack(side='left',padx=2)
        elif button.winfo_manager():button.pack_forget()

    def restore_cycle_view(self):
        if self.worker or self.closing or self.window.grab_current() not in (None,self.window):return
        view=self.current_view();marker=self.valid_cycle_marker()
        bounds=self.previous_cycle_bounds(marker,view)
        if marker is None or view is None:
            self.draw();return
        if bounds is None or bounds==(view.lo,view.hi) or marker['channel'] not in self.visible_bits():return
        try:
            if self.observed_cycle_spans(marker['ticks'],marker['channel'])!=marker['spans']:
                raise ValueError('Cycle spans changed')
            lo,hi=bounds
            def restore(v):
                if v is not view:return
                v.position(lo,hi-lo)
                self.cycle_previous=None
            self.wave_action(restore)
        except (ValueError,OSError):
            self.cycle_marker=None
            self.cycle_previous=None
            self.draw()

    def refresh_cycle_neighbors(self, marker, ready):
        panel=getattr(self,'pair_report_review',None)
        label=getattr(self,'cycle_neighbor_info',None)
        context=panel.main_cycle_context(marker) if panel else None
        details=panel.main_neighbor_details(marker) if context else None
        hidden=marker is not None and marker['channel'] not in self.visible_bits()
        for step,button in getattr(self,'cycle_neighbor_buttons',{}).items():
            enabled=bool(ready and context and not hidden
                         and panel.main_neighbor_ordinal(marker,step) is not None)
            button.configure(state='normal' if enabled else 'disabled')
            if context is not None:
                if not button.winfo_manager():button.pack(side='left',padx=1)
            elif button.winfo_manager():button.pack_forget()
        if label is None:return
        if marker is None:
            if label['text']:label.configure(text='')
            if label.winfo_manager():label.pack_forget();self.section_resize()
            return
        if details is None:
            text=self.t('Komşu çevrim: rapor bağlamı eşleşmiyor; yeniden seçin/doğrulayın.',
                        'Adjacent cycle: report context differs; reselect/reverify.')
        else:
            ordinal,total,reasons=details
            names={'available':self.t('uygun','available'), 'first':self.t('ilk çevrim','first cycle'),
                   'last':self.t('son çevrim','last cycle'), 'gap':self.t('kayıt boşluğu / ortak kenar yok','recording gap / no shared edge')}
            text=self.t('Seçili aralıkta çevrim','Cycle in selected interval')+f' {ordinal}/{total}'
            if not ready:text+=' | '+self.t('İşlem sürüyor / kapatılıyor','Busy / closing')
            elif hidden:text+=' | '+self.t('Kanal gizli','Channel hidden')
            else:text+=f" | ← {names[reasons[0]]} | → {names[reasons[1]]}"
        wrap=max(100,self.window.winfo_width()-24)
        if label['text']!=text or int(label['wraplength'])!=wrap:label.configure(text=text,wraplength=wrap)
        if not label.winfo_manager():label.pack(side='bottom',fill='x',before=self.canvas);self.section_resize()

    def refresh_wave(self):
        if not hasattr(self,'wave_buttons'):return
        v=self.current_view();j=self.active_jump;ready=v is not None and not self.worker and not self.closing
        enabled={'in':ready and v.span>1,'out':ready and v.span<v.total,
                 'left':ready and v.lo>v.start,'right':ready and v.hi<v.end,
                 'fit':ready and v.span<v.total,'focus':ready and j is not None and j.page==self.page_no}
        for k,b in self.wave_buttons.items():b.configure(state='normal' if enabled[k] else 'disabled')
        self.refresh_edges(ready)
        m=self.valid_cycle_marker()
        self.refresh_cycle_summary(m,v)
        self.refresh_cycle_focus(m,v,ready)
        self.refresh_cycle_fit(m,v,ready)
        self.refresh_cycle_return(m,v,ready)
        self.refresh_cycle_neighbors(m,ready)
        if not v:self.wave_scroll.set(0,1);self.wave_label.configure(text='');return
        self.wave_scroll.set(*v.fractions())
        outside=j is not None and not v.lo<=j.tick<v.hi
        note=''
        if m:
            bit=m['channel'];tick=m['ticks'][1]
            note=f' | CH{bit+1} ↓{tick}'
            if bit not in self.visible_bits():note+=' '+self.t('(gizli)','(hidden)')
            elif not v.lo<=tick<v.hi:note+=' '+self.t('(dışarıda)','(offscreen)')
        self.wave_label.configure(text=f'{v.total/v.span:.2f}× | {v.lo}–{v.hi} tick'+(' | '+self.t('İşaret dışarıda','Marker offscreen') if outside else '')+note)

    def edge_filter(self,which=0):return (None,1,0)[self.pair_polarities[which].current() if self.independent_pair() else self.edge_polarity.current()]

    def refresh_edges(self,ready):
        if not hasattr(self,'edge_buttons'):return
        for w in (self.edge_mode,self.edge_polarity,self.edge_cursor):w.configure(state='readonly' if ready else 'disabled')
        which=self.edge_cursor.current();channel=self.edge_channel(which)
        if hasattr(self,'pair_mode'):
            self.pair_mode.configure(state='readonly' if ready else 'disabled')
            for w in (*self.pair_channels,*self.pair_polarities):w.configure(state='readonly' if ready and self.independent_pair() else 'disabled')
            self.edge_polarity.configure(state='readonly' if ready and not self.independent_pair() else 'disabled')
        for direction,b in self.edge_buttons.items():
            possible=ready and self.edge_index.adjacent(self.cursors[which],channel,self.edge_filter(which),direction) is not None
            b.configure(state='normal' if possible else 'disabled')
        self.edge_note.configure(text=self.channel_identity(channel)+' / '+('AB'[which]))

    def edge_step(self,direction):
        v=self.current_view()
        if not v or self.worker or self.closing:return
        which=self.edge_cursor.current();edge=self.edge_index.adjacent(self.cursors[which],self.edge_channel(which),self.edge_filter(which),direction)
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
        h=max(1,self.canvas.winfo_height()-45)
        if not 22<=event.y<=22+h:return
        left,width=self.plot_geometry()
        tick=v.snap(event.x-left,width)
        if tick is None:return
        if hasattr(self,'edge_mode') and self.edge_mode.current()==1:
            edge=self.edge_index.nearest(tick,self.edge_channel(which),self.edge_filter(which),v.lo,v.hi)
            if edge is None:return
            tick=edge[0]
        self.cursors[which]=tick;self.draw()

    def draw(self):
        c=self.canvas;c.delete('all');v=self.current_view()
        self.page_label.configure(text=f'{self.page_no+1 if v else 0}/{len(self.index.offsets) if self.index else 0}')
        self.refresh_wave();self.refresh_visibility();self.pair_summary();self.refresh_bookmarks()
        if not v:self.info.configure(text=self.t('Gözlenen aralık yok','No observed interval'));return
        left,w=self.plot_geometry();h=max(1,c.winfo_height()-45)
        bits=self.visible_bits();row=h/len(bits);row_for={bit:22+i*row for i,bit in enumerate(bits)}
        label_font=('TkDefaultFont',min(16,max(9,int(row*.30))))
        line_width=3 if row>=48 else 2
        x=lambda t:left+w*(t-v.lo)/v.span
        visible=v.visible()
        for a,b in v.gaps():
            c.create_rectangle(x(a),22,x(b),22+h,fill='#334155',outline='',stipple='gray50',tags='unobserved')
        for tick in sorted({v.lo+v.span*i//5 for i in range(6)}):
            c.create_line(x(tick),22,x(tick),22+h,fill='#344155',tags='time_grid')
            c.create_text(x(tick),12,text=time_ms(tick)+' ms',fill='white',font=('TkDefaultFont',9),tags='time_grid')
        for bit in bits:
            y=row_for[bit];tag=f'channel_{bit+1}'
            c.create_text(8,y+row/2,text=self.plot_channel_label(bit,label_font,left),anchor='w',fill=COLORS[bit],font=label_font,tags=tag)
            c.create_line(left,y+row,left+w,y+row,fill='#263448')
            previous=None
            for a,b,state in visible:
                yy=y+row*(.2 if state&(1<<bit) else .8)
                if previous and previous[0]==a and previous[1]!=yy:
                    c.create_line(x(a),previous[1],x(a),yy,fill=COLORS[bit],width=line_width,tags=tag)
                c.create_line(x(a),yy,x(b),yy,fill=COLORS[bit],width=line_width,tags=tag);previous=(b,yy)
        # Paint only the verified selected channel, clipped to the page viewport.
        # Draw before A/B and R8 so their full-height markers remain above it.
        marker=getattr(self,'cycle_marker',None)
        if marker and marker['channel'] in row_for:
            y=row_for[marker['channel']]
            for start,end,level,duration in marker['spans']:
                a,b=max(start,v.lo),min(end,v.hi)
                if a>=b:continue
                yy=y+row*(.2 if level else .8)
                c.create_line(x(a),yy,x(b),yy,fill='#4ade80' if level else '#fb923c',
                              width=line_width+2,tags=('cycle_span',f'cycle_span_{level}'))
        for which,(name,tick,col) in enumerate(zip('AB',self.cursors,('#f87171','#facc15'))):
            if v.lo<=tick<=v.hi:
                c.create_line(x(tick),22,x(tick),22+h,fill=col,dash=(4,3),tags='cursor_'+name)
                c.create_text(x(tick),22+h-2,text=name,fill=col,anchor='se',tags='cursor_'+name)
                channel=self.edge_channel(which);polarity=self.edge_index.at(tick,channel)
                if polarity is not None and channel in row_for:
                    yy=row_for[channel]+row*(.2 if polarity else .8);xx=x(tick)
                    c.create_oval(xx-4,yy-4,xx+4,yy+4,fill=col,outline='white',tags=('edge_marker','edge_'+name))
        m=getattr(self,'cycle_marker',None)  # refresh_wave already checked identity
        if m and m['channel'] in row_for and v.lo<=m['ticks'][1]<v.hi:
            tick=m['ticks'][1];xx=x(tick);y=row_for[m['channel']];yy=y+row*.5
            # Channel-local diamond avoids confusing this with full-height A/B or R8.
            size=min(5,max(2,row*.15));col='#c084fc'
            c.create_polygon(xx,yy-size,xx+size,yy,xx,yy+size,xx-size,yy,
                             fill=col,outline='white',tags=('cycle_middle','cycle_middle_diamond'))
            c.create_text(xx+8 if xx<left+w-90 else xx-8,yy,text=f'↓ {tick}',
                          anchor='w' if xx<left+w-90 else 'e',fill=col,
                          font=('TkDefaultFont',9,'bold'),tags='cycle_middle')
        j=self.active_jump
        if j and j.page==self.page_no and v.lo<=j.tick<v.hi:
            c.create_line(x(j.tick),22,x(j.tick),22+h,fill='#fb923c',width=3,tags='diagnostic_jump')
            c.create_text(x(j.tick),26,text=f'#{j.ordinal} | {j.tick}',fill='#fb923c',anchor='nw' if x(j.tick)<c.winfo_width()-140 else 'ne',tags='diagnostic_jump')
        cov=coverage(self.index) if self.index else 'unknown'
        c.create_text(left,c.winfo_height()-6,anchor='sw',fill='#cbd5e1',text=self.t('Yalnız gözlenen sayfa • ','Observed page only • ')+cov+f' | CH {len(bits)}/8',tags='coverage')
        if marker and marker['channel'] in row_for and any(a<v.hi and b>v.lo for a,b,_,_ in marker['spans']):
            # Full nominal durations (not clipped widths) in the existing footer.
            high,low=marker['spans'];right=left+w
            for label,color in ((f'LOW {low[3]} µs','#fb923c'),(f'HIGH {high[3]} µs','#4ade80'),
                                (self.t('Tam nominal:','Full nominal:'),'#cbd5e1')):
                item=c.create_text(right,c.winfo_height()-6,anchor='se',text=label,fill=color,
                                   tags=('cycle_span','cycle_duration'))
                right=c.bbox(item)[0]-8
        a,b=sorted(self.cursors)
        states=[]
        for which,(name,tick) in enumerate(zip('AB',self.cursors)):
            raw=v.sample(tick);polarity=self.edge_index.at(tick,self.edge_channel(which))
            label='' if polarity is None else (' ↑' if polarity else ' ↓')
            states.append(f'{name}={time_ms(tick)} ms ['+(f'{raw:02X}' if raw is not None else self.t('sınır/örnek yok','boundary/no sample'))+']'+label)
        source=self.channel_identity(self.channel.get()-1);target=self.channel_identity(self.target.get()-1)
        source_ch=f'CH{self.channel.get()}';target_ch=f'CH{self.target.get()}'
        prefix=' | '.join(states)+f' | {source} → {target}'+self.hidden_note(((source_ch,self.channel.get()-1),(target_ch,self.target.get()-1)))
        if self.independent_pair():prefix=self.t('Ortak kaynak ölçümü: ','Shared source measurement: ')+prefix
        if a==b:self.info.configure(text=prefix+' | A = B');return
        try:
            region=self.edge_index.measurement_block(a,b)
            m=metrics(region,self.channel.get()-1,a,b);d=first_delay(region,self.channel.get()-1,self.target.get()-1,a,b)
            detail=self.edge_index.interval(a,b,self.channel.get()-1)
        except ValueError:self.info.configure(text=prefix+' | '+self.t('Kesintisiz ölçüm aralığı yok','No contiguous measurement interval'));return
        kinds={'span':self.t('Aralık','Span'),'high':'HIGH','low':'LOW','period':self.t('Tek periyot','One period')}
        prefix+=f" | {source_ch} {kinds[detail['kind']]} {detail['ticks']} tick | "+self.t('Kenar','Edges')+f"={detail['edges']}"
        fmt=lambda n:'—' if n is None else f'{n:.3f}'
        self.info.configure(text=prefix+f" | Δt={m['delta_us']} µs | {source_ch} {fmt(m['frequency_hz'])} Hz  {fmt(m['duty_pct'])}% | HIGH/LOW µs {m['high_us'][:5]}/{m['low_us'][:5]} | {target_ch} Δrise={fmt(d)} µs")
