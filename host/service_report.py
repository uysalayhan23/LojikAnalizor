"""Explicitly selected LA05 evidence; no diagnosis verdict or import format."""
import hashlib
import json
import os
import tempfile
from html import escape
from pathlib import Path
from session_index import SessionIndex
from pulse_search import fingerprint, ScanCancelled
from wave_bookmarks import live
from dwell_reference import coverage
from event_core import PERIOD_US
import signal_triage as triage
import protocol_center as protocol
import industrial_timing as industrial

SCHEMA = 'LA05-SERVICE/1'
LIMIT = 200
SCOPE = 'Selected observed evidence only; nominal 100 us/tick; not physical causality, safety, equivalence or fault acceptance.'


def canonical(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)


def source(index,digest):
    live(index)
    return dict(path=str(Path(index.path).resolve()),sha256=digest,version=index.version,
                coverage=coverage(index),terminal=index.terminal,prefix_error=bool(index.error),period_us=PERIOD_US)


def position(jump,role):
    return dict(role=role,page_1based=jump.page+1,tick=jump.tick,mask=jump.mask,state=jump.state)


def triage_item(index,page,args,kind,item):
    digest=fingerprint(index,lambda:False);segments=index.page(page)
    result=triage.inspect(segments,*args)
    left,right,short,mask,value,dwell=args
    settings=dict(page_1based=page+1,range_half_open=[left,right],short_ticks=short,mask=mask,value=value,dwell_ticks=dwell)
    context=dict(observed_ticks=result['observed'],unobserved_ticks=result['unobserved'])
    points=[]
    if kind=='channel' and item in result['rows']:
        evidence=item
        label=f'CH{item["channel"]} | {item["state"]}'
    elif kind=='finding' and item in result['findings']+result['patterns']:
        a,b,ch,status=item
        evidence=dict(start_tick=a,end_exclusive_tick=b,channel=ch or None,kind=status,observed_ticks=b-a,
                      nominal_us=(b-a)*PERIOD_US,end_may_be_clipped=status=='pattern')
        label=f'{status} | P{page+1}:{a}–{b}'
        for role,tick in (('start',a),('last_observed',b-1)):
            state=next(s for x,y,s in segments if x<=tick<y)
            points.append(dict(role=role,page_1based=page+1,tick=tick,mask=255,state=state))
    else:raise ValueError('Finding differs from selected triage snapshot')
    if fingerprint(index,lambda:False)!=digest:raise ValueError('Recording changed')
    return dict(tool='P1',kind=kind,label=label,source=source(index,digest),settings=settings,context=context,evidence=evidence,points=points)


def protocol_item(index,snapshot,item):
    points=[position(protocol.location(index,snapshot,item),'start_or_warning')]
    if item['end'] is not None:points.append(position(protocol.location(index,snapshot,item,True),'observed_end_or_stop_sample'))
    r=snapshot['results'][item['protocol']]
    settings=next(c for c in snapshot['configs'] if c[0]==item['protocol'])
    config=dict(protocol=settings[0],channels_1based=[ch+1 for ch in settings[1]],mode=settings[2],lsb=settings[3],baud=settings[4])
    context=dict(total_data=r['matches'],total_warnings=r['issue_count'],retained_data=len(r['rows']),retained_warnings=len(r['issues']))
    return dict(tool='P2',kind=item['group'],label=f'{item["protocol"]} | {"NACK" if item["nack"] else item["group"]} | P{item["page"]+1}:{item["tick"]}',
                source=source(index,snapshot['sha256']),settings=config,context=context,evidence=item,points=points)


def industrial_item(index,snapshot,item):
    points=[position(industrial.location(index,snapshot,item,k),k) for k in ('entry','trigger','response','point') if item.get(k) is not None]
    settings={k:snapshot[k] for k in ('mask','value','dwell','response','rising','minimum','maximum')}
    context=dict(counts=snapshot['counts'],events=snapshot['events'],stats_ticks=snapshot['stats'],retained_results=len(snapshot['rows']),retained_events=len(snapshot['timeline']))
    kind=item.get('status',item.get('kind'));p=points[0]
    evidence=dict(item,nominal_delay_us=None if item.get('delay') is None else item['delay']*PERIOD_US)
    return dict(tool='P3',kind=kind,label=f'{kind} | P{p["page_1based"]}:{p["tick"]}',source=source(index,snapshot['sha256']),settings=settings,context=context,evidence=evidence,points=points)


def add(basket,item):
    copy=json.loads(canonical(item))
    if copy in basket:return False
    if len(basket)>=LIMIT:raise ValueError('Report selection limit: 200')
    basket.append(copy);return True


def verify(items,cancelled=lambda:False):
    indexes={}
    for item in items:
        s=item['source'];key=(s['path'],s['sha256'])
        if key not in indexes:
            idx=SessionIndex(s['path'])
            if fingerprint(idx,cancelled)!=s['sha256'] or source(idx,s['sha256'])!=s:raise ValueError('Source differs from selected evidence')
            indexes[key]=idx
        idx=indexes[key]
        for p in item['points']:
            if not any(a<=p['tick']<b and raw&p['mask']==p['state'] for a,b,raw in idx.page(p['page_1based']-1)):
                raise ValueError('Observed evidence location unavailable')
    return indexes


def describe(item,tr=False):
    """Readable finding summary; retain full machine evidence separately."""
    def t(a,b):return a if tr else b
    e=item['evidence'];cfg=item['settings'];src=item['source']
    status={'within':('Aralıkta','In window'),'early':('Erken','Early'),
            'missing':('Pencerede yok','Not in window'),'unknown':('UNKNOWN','UNKNOWN'),
            'overlap':('Çakışma','Overlap'),'entry':('Desen girişi','Pattern entry'),
            'trigger':('Nitelikli tetik','Qualified trigger'),'response':('Tepki kenarı','Response edge'),
            'unmatched':('Eşleşmeyen tepki','Unmatched response'),'mixed':('Değişken','Mixed'),
            'low':('Sabit 0','Static 0'),'high':('Sabit 1','Static 1'),
            'short_high':('Kısa HIGH','Short HIGH'),'short_low':('Kısa LOW','Short LOW'),
            'pattern':('Desen girişi','Pattern entry')}
    label=lambda k:t(*status[k])
    if item['tool']=='P1':
        head=f'P{cfg["page_1based"]} | [{cfg["range_half_open"][0]}, {cfg["range_half_open"][1]}) tick'
        if item['kind']=='channel':
            def limits(k):return '—' if e[k] is None else '–'.join(str(x*PERIOD_US) for x in e[k])
            text=f'CH{e["channel"]} | {label(e["state"])} | '+t('Kenar','Edges')+f' {e["edges"]} | '+t('Çevrim','Cycles')+f' {e["cycles"]}'
            text+=f'\nHIGH {limits("high_limits")} / LOW {limits("low_limits")} / T {limits("period_limits")} µs'
            text+=f'\nHz {e["frequency"] if e["frequency"] is not None else "—"} | HIGH/T {e["duty"] if e["duty"] is not None else "—"} %'
        else:
            text=f'{label(e["kind"])} | CH{e["channel"] or "—"} | [{e["start_tick"]}, {e["end_exclusive_tick"]}) | {e["nominal_us"]} µs'
            if e['end_may_be_clipped']:text+='\n'+t('Bitiş sınırda kesilebilir.','End may be clipped.')
        text=head+'\n'+text
    elif item['tool']=='P2':
        text=e['protocol']+' | '+t('Kanallar','Channels')+' '+','.join(map(str,cfg['channels_1based']))
        text+='\n'+(str(e['raw']) if e['group']=='warning' else canonical(e['raw']))
        if e['nack']:text+='\n'+t('NACK tek başına arıza değildir.','NACK alone is not a fault.')
    else:
        text=label(item['kind'])+f' | mask {cfg["mask"]:02X}/{cfg["value"]:02X} | N={cfg["dwell"]} | CH{cfg["response"]} '+('↑' if cfg['rising'] else '↓')
        text+=f'\n'+t('Tepki penceresi','Response window')+f': [{cfg["minimum"]}, {cfg["maximum"]}] tick | '+t('Nominal gecikme','Nominal delay')+f': {e["nominal_delay_us"] if e["nominal_delay_us"] is not None else "—"} µs'
        if item['kind']=='unknown':text+='\n'+t('Pencere tamamen gözlenmedi.','Window not fully observed.')
    for p in item['points']:text+=f'\n{p["role"]}: P{p["page_1based"]}:{p["tick"]} | mask {p["mask"]:02X} state {p["state"]:02X}'
    return text+f'\n{src["version"]} | {src["coverage"]}\n{src["path"]}\nSHA256 {src["sha256"]}'


def render(data,fmt):
    if fmt=='json':return (canonical(data)+'\n').encode('utf-8')
    if fmt!='html':raise ValueError('Unsupported export format')
    title=escape(data['title']);note=escape(data['operator_note']);scope=escape(data['scope'])
    sections=[]
    for i,item in enumerate(data['findings'],1):
        sections.append(f'<section><h2>{i}. {escape(item["tool"]+" — "+item["label"])}</h2><h3>Özet / Summary</h3><pre>{escape(describe(item,True))}</pre><pre>{escape(describe(item))}</pre><h3>Kaynak kanıtı / Source evidence</h3><pre>{escape(canonical(item))}</pre></section>')
    return ('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>LA05 Service report</title><style>body{font:16px system-ui;max-width:1000px;margin:2rem auto;padding:0 1rem;color:#172033}section{border-top:1px solid #bbc4ce;padding:1rem 0}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:13px;background:#f4f6f8;padding:12px}p{overflow-wrap:anywhere}@media print{section{break-inside:avoid}}</style>'
            f'<h1>{title}</h1><p>{scope}</p><h2>Operator note / Operatör notu</h2><pre>{note}</pre><p>Selected findings / Seçili bulgular: {len(sections)}</p>'+''.join(sections)+'</html>').encode('utf-8')


def export(items,destination,fmt,title='',note='',cancelled=lambda:False):
    """R23-style staged atomic no-replace publication, fail closed if unsupported."""
    items=json.loads(canonical(items));dest=Path(destination).absolute()
    if not 1<=len(items)<=LIMIT:raise ValueError('Select findings before export')
    if len(title)>160 or len(note)>4000:raise ValueError('Title or note too long')
    if os.path.lexists(dest):raise FileExistsError(dest)
    indexes=verify(items,cancelled)
    raw=render(dict(schema=SCHEMA,scope=SCOPE,title=title or 'LA05 Service report',operator_note=note,findings=items),fmt)
    fd,name=tempfile.mkstemp(prefix='.la-service-',suffix='.partial',dir=dest.parent)
    try:
        with os.fdopen(fd,'wb') as stream:
            stream.write(raw);stream.flush();os.fsync(stream.fileno())
        for (_,digest),idx in indexes.items():
            if fingerprint(idx,cancelled)!=digest:raise ValueError('Recording changed before publication')
            live(idx)
        if cancelled():raise ScanCancelled()
        os.link(name,dest)
        return str(dest),hashlib.sha256(raw).hexdigest()
    finally:os.unlink(name)
