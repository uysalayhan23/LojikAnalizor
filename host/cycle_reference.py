"""Learn observed complete cycle variants; never infer a healthy machine specification."""
import hashlib
import json
import os
import tempfile
from pathlib import Path
from dwell_reference import runs, integer, coverage
from event_core import PERIOD_US
from pulse_search import fingerprint, ScanCancelled
from session_index import strict_json

SCHEMA = 'LA-cycle-reference/1'
MAX_STEPS = 64
MAX_VARIANTS = 256
MAX_BYTES = 262144
LIMIT = 1000
CATEGORIES = ('within','short','long','insufficient','novel','oversize','prefix','open')


def parameters(mask,anchor,min_samples=2):
    if not integer(mask,1,255) or not integer(anchor,0,255) or anchor&mask!=anchor or not integer(min_samples,1,1000):
        raise ValueError('Invalid cycle reference settings')
    return mask,anchor,min_samples


def cycles(pages,mask,anchor,independent=False,cancelled=lambda:False):
    """One bounded row per anchor-entry cycle or censored fragment."""
    parameters(mask,anchor);part=None
    for r in runs(pages,mask,independent,cancelled):
        entry=r['state']==anchor and not r['left']
        if entry and part is not None:
            yield dict(part,closing=r['first'],kind='complete' if part['known'] else 'prefix')
            part=None
        if part is None:
            part=dict(known=entry,first=r['first'],first_state=r['state'],ticks=0,steps=0,sequence=[])
        part['ticks']+=r['ticks'];part['steps']+=1
        part['last']=r['last'];part['last_state']=r['state']
        if len(part['sequence'])<MAX_STEPS:part['sequence'].append(r['state'])
        if r['right']:
            yield dict(part,closing=None,kind='open' if part['known'] else 'prefix')
            part=None
    if cancelled():raise ScanCancelled()


def observe(index,mask,anchor,visitor,cancelled):
    sha=fingerprint(index,cancelled)
    for row in cycles((index.page(p) for p in range(len(index.offsets))),mask,anchor,index.version=='LA02',cancelled):visitor(row)
    if fingerprint(index,cancelled)!=sha:raise ValueError('Recording changed during cycle reference scan')
    return sha


def checked(m):
    keys={'schema','name','mask','anchor','min_samples','period_us','version','coverage','source_sha256','observed_ticks','excluded','variants'}
    if type(m) is not dict or set(m)!=keys or m['schema']!=SCHEMA:raise ValueError('Invalid cycle model schema')
    mask,anchor,minimum=parameters(m['mask'],m['anchor'],m['min_samples']);name=m['name'];sha=m['source_sha256']
    if not isinstance(name,str) or not name.isprintable() or not 1<=len(name.strip())<=80:raise ValueError('Invalid model name')
    if not isinstance(sha,str) or len(sha)!=64 or any(c not in '0123456789abcdef' for c in sha):raise ValueError('Invalid source SHA256')
    if not integer(m['period_us'],PERIOD_US,PERIOD_US) or m['version'] not in ('LA02','LA03','LA04') or m['coverage'] not in ('stopped','lost','prefix','incomplete','independent_blocks') or (m['version']=='LA02')!=(m['coverage']=='independent_blocks'):raise ValueError('Invalid coverage')
    if not integer(m['observed_ticks'],1):raise ValueError('Invalid observed ticks')
    excluded=m['excluded']
    if type(excluded) is not dict or set(excluded)!={'prefix','open','oversize'}:raise ValueError('Invalid excluded categories')
    total=0
    for v in excluded.values():
        if type(v) is not list or len(v)!=2 or not all(integer(x,0) for x in v) or v[1]<v[0] or (v[0]==0)!=(v[1]==0):raise ValueError('Invalid excluded counts')
        total+=v[1]
    variants=m['variants'];seen=set();normalized=[]
    if type(variants) is not list or not 1<=len(variants)<=MAX_VARIANTS:raise ValueError('No bounded complete reference variants or variant limit exceeded')
    for e in variants:
        if type(e) is not dict or set(e)!={'sequence','n','min','max','sum'}:raise ValueError('Invalid variant row')
        seq=e['sequence'];n,lo,hi,sm=(e[k] for k in ('n','min','max','sum'))
        if type(seq) is not list or not 2<=len(seq)<=MAX_STEPS or seq[0]!=anchor or anchor in seq[1:] or any(not integer(s,0,255) or s&mask!=s for s in seq) or any(a==b for a,b in zip(seq,seq[1:])):raise ValueError('Invalid variant sequence')
        key=tuple(seq)
        if key in seen or not integer(n,1) or not integer(lo,len(seq)) or not integer(hi,lo) or not integer(sm,lo*n,hi*n) or (n==1 and lo!=hi) or (n>=2 and not lo*(n-1)+hi<=sm<=hi*(n-1)+lo):raise ValueError('Invalid variant distribution')
        seen.add(key);total+=sm;normalized.append(dict(e,sequence=list(seq)))
    if total!=m['observed_ticks']:raise ValueError('Inconsistent observed ticks')
    return dict(m,name=name.strip(),variants=sorted(normalized,key=lambda e:e['sequence']),excluded={k:list(v) for k,v in excluded.items()})


def learn(index,name,mask,anchor,min_samples=2,cancelled=lambda:False):
    parameters(mask,anchor,min_samples);stats={};excluded={k:[0,0] for k in ('prefix','open','oversize')};observed=0
    def visit(r):
        nonlocal observed
        d=r['ticks'];observed+=d;k=r['kind'] if r['kind']!='complete' else 'oversize' if r['steps']>MAX_STEPS else None
        if k:excluded[k][0]+=1;excluded[k][1]+=d;return
        seq=tuple(r['sequence'])
        if seq not in stats and len(stats)>=MAX_VARIANTS:raise ValueError('Reference variant limit exceeded; select fewer channels')
        e=stats.setdefault(seq,dict(sequence=list(seq),n=0,min=d,max=d,sum=0));e['n']+=1;e['min']=min(e['min'],d);e['max']=max(e['max'],d);e['sum']+=d
    sha=observe(index,mask,anchor,visit,cancelled)
    return checked(dict(schema=SCHEMA,name=name,mask=mask,anchor=anchor,min_samples=min_samples,period_us=PERIOD_US,version=index.version,coverage=coverage(index),source_sha256=sha,observed_ticks=observed,excluded=excluded,variants=list(stats.values())))


def encode(model):
    raw=(json.dumps(checked(model),ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode('utf-8')
    if len(raw)>MAX_BYTES:raise ValueError('Model too large')
    return raw


def decode(raw):
    if type(raw) is not bytes or not 1<=len(raw)<=MAX_BYTES:raise ValueError('Invalid model size')
    try:return checked(strict_json(raw.decode('utf-8')))
    except (UnicodeError,TypeError,KeyError,RecursionError) as exc:raise ValueError('Invalid model') from exc


def load(path):
    with open(path,'rb') as f:return decode(f.read(MAX_BYTES+1))


def save(path,model):
    raw=encode(model);dest=Path(path).absolute()
    if os.path.lexists(dest):raise FileExistsError(dest)
    fd,tmp=tempfile.mkstemp(prefix='.la-cycle-',suffix='.partial',dir=dest.parent)
    try:
        with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
        os.link(tmp,dest)
    finally:os.unlink(tmp)
    return hashlib.sha256(raw).hexdigest()


def diagnose(index,model,limit=LIMIT,cancelled=lambda:False):
    m=checked(model)
    if not integer(limit,1,LIMIT):raise ValueError('Invalid detail limit')
    ref={tuple(e['sequence']):e for e in m['variants']};seen=set();counts=dict.fromkeys(CATEGORIES,0);rows={k:[] for k in CATEGORIES};observed=0
    def visit(r):
        nonlocal observed
        d=r['ticks'];observed+=d;e=None
        if r['kind']!='complete':k=r['kind']
        elif r['steps']>MAX_STEPS:k='oversize'
        else:
            seq=tuple(r['sequence']);e=ref.get(seq);seen.add(seq) if e else None
            k='novel' if e is None else 'insufficient' if e['n']<m['min_samples'] else 'short' if d<e['min'] else 'long' if d>e['max'] else 'within'
        counts[k]+=1
        if len(rows[k])<limit:rows[k].append(dict(r,category=k,reference=dict(e) if e else None))
    sha=observe(index,m['mask'],m['anchor'],visit,cancelled)
    if sha==m['source_sha256']:raise ValueError('Choose a different recording')
    return dict(model=m,model_sha256=hashlib.sha256(encode(m)).hexdigest(),source_sha256=sha,coverage=coverage(index),observed_ticks=observed,counts=counts,rows=rows,limit=limit,unobserved=[dict(e) for s,e in ref.items() if s not in seen])


def locate(index,result,category,row,which='first',cancelled=lambda:False):
    if category not in CATEGORIES or not integer(row,0,len(result['rows'][category])-1) or which not in ('first','last','closing'):raise ValueError('Invalid observed location')
    r=result['rows'][category][row];p=r[which];m=result['model']
    if p is None:raise ValueError('Location not observed')
    if fingerprint(index,cancelled)!=result['source_sha256']:raise ValueError('Recording differs from cycle snapshot')
    page,tick=p;expected=m['anchor'] if which=='closing' else r[which+'_state'];segments=index.page(page)
    if not any(a<=tick<b and raw&m['mask']==expected for a,b,raw in segments):raise ValueError('Observed state unavailable')
    if fingerprint(index,cancelled)!=result['source_sha256']:raise ValueError('Recording changed during navigation')
    return page,tick,segments
