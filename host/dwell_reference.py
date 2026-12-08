"""Observed state dwell envelopes, never physical timing tolerances."""
import hashlib
import json
import os
import tempfile
from pathlib import Path
from event_core import PERIOD_US, LOST, STOP
from pulse_search import fingerprint, ScanCancelled
from session_index import strict_json

SCHEMA = 'LA-dwell-reference/1'
MAX_BYTES = 262144
LIMIT = 1000
STATUSES = ('short','within','long','new_state','insufficient','censored','censored_above')


def integer(value, lo, hi=None):
    return type(value) is int and lo <= value and (hi is None or value <= hi)


def runs(pages, mask, independent=False, cancelled=lambda:False):
    """Yield maximal projected runs; boundary runs are lower bounds only."""
    if not integer(mask,1,255) or type(independent) is not bool:raise ValueError('Invalid mask or block policy')
    current=None;previous=None
    for page,segments in enumerate(pages):
        if cancelled():raise ScanCancelled()
        if independent:
            if current is not None:yield dict(current,right=True)
            current=previous=None
        for a,b,raw in segments:
            if cancelled():raise ScanCancelled()
            if not (integer(a,0) and integer(b,a+1) and integer(raw,0,255)):raise ValueError('Invalid observed interval')
            if previous is not None and a!=previous:raise ValueError('Gap or overlap in observed intervals')
            state=raw&mask
            if current is None or state!=current['state']:
                if current is not None:yield dict(current,right=False)
                current=dict(state=state,first=(page,a),last=(page,b-1),ticks=b-a,left=previous is None)
            else:current['last']=(page,b-1);current['ticks']+=b-a
            previous=b
    if current is not None:yield dict(current,right=True)
    if cancelled():raise ScanCancelled()


def coverage(index):
    return ('independent_blocks' if index.version=='LA02' else 'prefix' if index.error else
            'lost' if index.observed_terminal==LOST else 'stopped' if index.terminal==STOP else 'incomplete')


def checked(model):
    keys={'schema','name','mask','min_samples','period_us','source_sha256','version','coverage','observed_ticks','states'}
    if type(model) is not dict or set(model)!=keys or model['schema']!=SCHEMA:raise ValueError('Invalid model schema')
    name=model['name'];sha=model['source_sha256'];mask=model['mask'];version=model['version'];cov=model['coverage']
    if not isinstance(name,str) or not name.isprintable() or not 1<=len(name.strip())<=80:raise ValueError('Invalid name')
    if not isinstance(sha,str) or len(sha)!=64 or any(c not in '0123456789abcdef' for c in sha):raise ValueError('Invalid SHA256')
    if not integer(mask,1,255) or not integer(model['min_samples'],1,1000) or not integer(model['period_us'],PERIOD_US,PERIOD_US):raise ValueError('Invalid mask, sample threshold or period')
    if version not in ('LA02','LA03','LA04') or cov not in ('independent_blocks','prefix','lost','stopped','incomplete') or (version=='LA02')!=(cov=='independent_blocks'):raise ValueError('Invalid coverage')
    rows=model['states'];seen=set();total=0
    if not integer(model['observed_ticks'],1) or type(rows) is not list or not 1<=len(rows)<=256:raise ValueError('Invalid observations')
    for e in rows:
        if type(e) is not dict or set(e)!={'state','n','min','max','sum','censored','censored_ticks'}:raise ValueError('Invalid state row')
        s,n,lo,hi,sm,c,ct=(e[k] for k in ('state','n','min','max','sum','censored','censored_ticks'))
        if not integer(s,0,255) or s&mask!=s or s in seen or not all(integer(x,0) for x in (n,sm,c,ct)) or n+c==0 or ct<c or (c==0 and ct!=0):raise ValueError('Invalid state counts')
        if n:
            if not integer(lo,1) or not integer(hi,lo) or not (lo*n<=sm<=hi*n) or (n==1 and lo!=hi) or (n>=2 and not lo*(n-1)+hi<=sm<=hi*(n-1)+lo):raise ValueError('Invalid dwell distribution')
        elif lo is not None or hi is not None or sm:raise ValueError('Invalid empty distribution')
        total+=sm+ct;seen.add(s)
    if total!=model['observed_ticks']:raise ValueError('Inconsistent observed ticks')
    return dict(model,name=name.strip(),states=sorted((dict(e) for e in rows),key=lambda e:e['state']))


def scan_runs(index,mask,visit,cancelled):
    sha=fingerprint(index,cancelled)
    for row in runs((index.page(p) for p in range(len(index.offsets))),mask,index.version=='LA02',cancelled):visit(row)
    if fingerprint(index,cancelled)!=sha:raise ValueError('Recording changed during dwell scan')
    return sha


def build(index,name,mask=255,min_samples=2,cancelled=lambda:False):
    stats={}
    def visit(r):
        d=r['ticks'];e=stats.setdefault(r['state'],dict(state=r['state'],n=0,min=None,max=None,sum=0,censored=0,censored_ticks=0))
        if r['left'] or r['right']:e['censored']+=1;e['censored_ticks']+=d
        else:
            e['n']+=1;e['sum']+=d;e['min']=d if e['min'] is None else min(e['min'],d);e['max']=d if e['max'] is None else max(e['max'],d)
    sha=scan_runs(index,mask,visit,cancelled)
    return checked(dict(schema=SCHEMA,name=name,mask=mask,min_samples=min_samples,period_us=PERIOD_US,source_sha256=sha,version=index.version,coverage=coverage(index),observed_ticks=sum(e['sum']+e['censored_ticks'] for e in stats.values()),states=list(stats.values())))


def encode(model):
    raw=(json.dumps(checked(model),ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode('utf-8')
    if len(raw)>MAX_BYTES:raise ValueError('Model too large')
    return raw


def decode(raw):
    if type(raw) is not bytes or not 1<=len(raw)<=MAX_BYTES:raise ValueError('Invalid model size')
    try:return checked(strict_json(raw.decode('utf-8')))
    except (TypeError,KeyError,UnicodeError,RecursionError) as exc:raise ValueError('Invalid model') from exc


def load(path):
    with open(path,'rb') as f:return decode(f.read(MAX_BYTES+1))


def save(path,model):
    raw=encode(model);dest=Path(path).absolute()
    if os.path.lexists(dest):raise FileExistsError(dest)
    fd,tmp=tempfile.mkstemp(prefix='.la-dwell-',suffix='.partial',dir=dest.parent)
    try:
        with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
        os.link(tmp,dest)
    finally:os.unlink(tmp)
    return hashlib.sha256(raw).hexdigest()


def diagnose(index,model,limit=LIMIT,cancelled=lambda:False):
    m=checked(model)
    if not integer(limit,1,LIMIT):raise ValueError('Invalid detail limit')
    stats={e['state']:e for e in m['states']};counts=dict.fromkeys(STATUSES,0);rows={s:[] for s in STATUSES};observed=0
    def visit(r):
        nonlocal observed
        e=stats.get(r['state']);d=r['ticks'];observed+=d
        evidence='new_state' if e is None else 'insufficient' if e['n']<m['min_samples'] else 'reference'
        if r['left'] or r['right']:status='censored_above' if evidence=='reference' and d>e['max'] else 'censored'
        elif evidence!='reference':status=evidence
        else:status='short' if d<e['min'] else 'long' if d>e['max'] else 'within'
        counts[status]+=1
        if len(rows[status])<limit:rows[status].append(dict(r,status=status,evidence=evidence,ref_min=e['min'] if e else None,ref_max=e['max'] if e else None,ref_n=e['n'] if e else 0))
    sha=scan_runs(index,m['mask'],visit,cancelled)
    if sha==m['source_sha256']:raise ValueError('Choose a different recording')
    return dict(model=m,model_sha256=hashlib.sha256(encode(m)).hexdigest(),source_sha256=sha,coverage=coverage(index),version=index.version,observed_ticks=observed,counts=counts,rows=rows,limit=limit)


def locate(index,result,status,row,which='first',cancelled=lambda:False):
    if status not in STATUSES or not integer(row,0,len(result['rows'][status])-1) or which not in ('first','last'):raise ValueError('Invalid observed location')
    if fingerprint(index,cancelled)!=result['source_sha256']:raise ValueError('Recording differs from snapshot')
    r=result['rows'][status][row];mask=result['model']['mask'];page,tick=r[which]
    segments=index.page(page)
    if not any(a<=tick<b and raw&mask==r['state'] for a,b,raw in segments):raise ValueError('Observed state unavailable')
    if fingerprint(index,cancelled)!=result['source_sha256']:raise ValueError('Recording changed during navigation')
    return page,tick,segments
