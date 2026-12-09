"""Shared bounded SPI/I2C/UART diagnostics using the existing recording scanners."""
from pathlib import Path
from decoder_scan import scan as bus_scan
from uart_scan import scan as serial_scan
from pulse_search import fingerprint, ScanCancelled
from diagnostic_jump import Jump
from wave_bookmarks import live

LIMIT = 1000
KINDS = ('SPI', 'I2C', 'UART')


def scan_all(index, configs, cancelled=lambda:False, progress=lambda *args:None, limit=LIMIT):
    """Publish only a complete same-source group; retain at most limit/group/protocol."""
    configs = tuple(configs)
    if not configs or len({kind for kind, *_ in configs}) != len(configs):
        raise ValueError('Select distinct protocols')
    source = fingerprint(index, cancelled)
    results = {}
    for kind, chs, mode, lsb, baud in configs:
        if cancelled():raise ScanCancelled()
        def report(done,total,count):progress(kind,done,total,count)
        opts = dict(limit=limit,cancelled=cancelled,progress=report,expected_sha256=source)
        if kind == 'UART' and len(chs)==1:
            r = serial_scan(index,chs[0],baud,**opts)
        elif kind in ('SPI','I2C'):
            r = bus_scan(index,kind,chs,mode,lsb,**opts)
        else:raise ValueError('Invalid protocol configuration')
        if r['source_sha256'] != source:raise ValueError('Protocol source mismatch')
        results[kind] = r
    if fingerprint(index,cancelled)!=source:raise ValueError('Recording changed')
    if cancelled():raise ScanCancelled()
    return dict(path=str(Path(index.path).resolve()),sha256=source,configs=configs,results=results)


def entries(snapshot):
    """Retained rows only, in page/tick order (LA02 ticks are block-local)."""
    output=[]
    for kind,result in snapshot['results'].items():
        for ordinal,row in enumerate(result['rows'],1):
            payload = (row['mosi']+(row['miso'] or []) if kind=='SPI' else
                       [v for v,ack in row['data']] if kind=='I2C' else [row['byte']])
            nack = kind=='I2C' and (not row['address_ack'] or any(not ack for _,ack in row['data']))
            end = (row['stop_page'],row['stop_tick']) if kind=='UART' else (row['end_page'],row['end_tick'])
            output.append(dict(protocol=kind,group='data',ordinal=ordinal,page=row['page'],tick=row['tick'],end=end,
                               payload=tuple(payload),address=row.get('address'),nack=nack,raw=row))
        for ordinal,(page,tick,message) in enumerate(result['issues'],1):
            output.append(dict(protocol=kind,group='warning',ordinal=ordinal,page=page,tick=tick,end=None,
                               payload=(),address=None,nack=False,raw=message))
    return sorted(output,key=lambda x:(x['page'],x['tick'],x['protocol'],x['group'],x['ordinal']))


def select(entries_, protocol='all', group='all', byte=None, address=None, warning=''):
    if protocol not in ('all',*KINDS) or group not in ('all','data','warning','nack'):
        raise ValueError('Invalid result filter')
    for n,upper in ((byte,255),(address,127)):
        if n is not None and (type(n) is not int or not 0<=n<=upper):raise ValueError('Invalid HEX filter')
    return [e for e in entries_ if (protocol=='all' or e['protocol']==protocol)
            and (group=='all' or (e['nack'] if group=='nack' else e['group']==group))
            and (byte is None or byte in e['payload']) and (address is None or address==e['address'])
            and (not warning or (e['group']=='warning' and warning.casefold() in e['raw'].casefold()))]


def location(index,snapshot,entry,end=False):
    """Stage an observed sample. Existing Jump.prepare rechecks full SHA before display."""
    live(index)
    if str(Path(index.path).resolve())!=snapshot['path']:raise ValueError('Source changed')
    if entry not in entries(snapshot):raise ValueError('Result not in snapshot')
    point=entry['end'] if end else (entry['page'],entry['tick'])
    if point is None:raise ValueError('No observed end for warning')
    page,tick=point
    if not 0<=page<len(index.offsets):raise ValueError('Page unavailable')
    state=next((s for a,b,s in index.page(page) if a<=tick<b),None)
    if state is None:raise ValueError('No observed sample at location')
    return Jump(snapshot['path'],snapshot['sha256'],page,tick,255,state,entry['ordinal'],entry['ordinal'],'last' if end else 'first')
