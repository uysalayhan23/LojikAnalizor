"""Multi-record observed cycle reference; separate recording boundaries and provenance."""
import hashlib
import json
import os
import tempfile
from pathlib import Path
import cycle_reference as single
from pulse_search import fingerprint, ScanCancelled
from session_index import strict_json

SCHEMA='LA-multi-cycle-reference/1'
MAX_RECORDS=16
MAX_BYTES=4*1024*1024
CATEGORIES=single.CATEGORIES


def checked(model):
    keys={'schema','name','mask','anchor','min_samples','min_sources','records'}
    if type(model) is not dict or set(model)!=keys or model['schema']!=SCHEMA:raise ValueError('Invalid multi-record schema')
    name=model['name'];mask,anchor,n=single.parameters(model['mask'],model['anchor'],model['min_samples']);records=model['records'];minimum=model['min_sources']
    if not isinstance(name,str) or not name.isprintable() or not 1<=len(name.strip())<=80:raise ValueError('Invalid name')
    if type(records) is not list or not 2<=len(records)<=MAX_RECORDS or not single.integer(minimum,1,len(records)):raise ValueError('Invalid record count or source threshold')
    result=[];seen=set();variants=set()
    for raw in records:
        m=single.checked(raw)
        if (m['name'],m['mask'],m['anchor'],m['min_samples'])!=(name.strip(),mask,anchor,n):raise ValueError('Inconsistent record settings')
        sha=m['source_sha256']
        if sha in seen:raise ValueError('Duplicate reference recording content')
        seen.add(sha);result.append(m);variants.update(tuple(e['sequence']) for e in m['variants'])
        if len(variants)>single.MAX_VARIANTS:raise ValueError('Combined variant limit exceeded')
    return dict(model,name=name.strip(),records=sorted(result,key=lambda m:m['source_sha256']))


def aggregate(model):
    """Derived only from validated per-record stats, not serialized totals."""
    m=checked(model);out={}
    for rec in m['records']:
        for e in rec['variants']:
            key=tuple(e['sequence']);v=out.setdefault(key,dict(sequence=list(key),n=0,min=e['min'],max=e['max'],sum=0,sources=[]))
            v['n']+=e['n'];v['min']=min(v['min'],e['min']);v['max']=max(v['max'],e['max']);v['sum']+=e['sum']
            v['sources'].append(dict(source_sha256=rec['source_sha256'],n=e['n'],min=e['min'],max=e['max'],sum=e['sum']))
    return [dict(v,support=len(v['sources']),sufficient=v['n']>=m['min_samples'] and len(v['sources'])>=m['min_sources']) for _,v in sorted(out.items())]


def learn(indexes,name,mask,anchor,min_samples=2,min_sources=2,cancelled=lambda:False):
    single.parameters(mask,anchor,min_samples);indexes=tuple(indexes)
    if not 2<=len(indexes)<=MAX_RECORDS or not single.integer(min_sources,1,len(indexes)):raise ValueError('Choose 2..16 recordings and valid source threshold')
    records=[];seen=set()
    for index in indexes:
        if cancelled():raise ScanCancelled()
        rec=single.learn(index,name,mask,anchor,min_samples,cancelled);sha=rec['source_sha256']
        if sha in seen:raise ValueError('Duplicate reference recording content')
        seen.add(sha);records.append(rec)
    for index,rec in zip(indexes,records):
        if fingerprint(index,cancelled)!=rec['source_sha256']:raise ValueError('Reference changed during multi-record learning')
    return checked(dict(schema=SCHEMA,name=name,mask=mask,anchor=anchor,min_samples=min_samples,min_sources=min_sources,records=records))


def verify_sources(indexes,model,cancelled=lambda:False):
    """Recompute all reference statistics from the exact original recordings."""
    m=checked(model);indexes=tuple(indexes)
    if len(indexes)!=len(m['records']):raise ValueError('Select every original reference recording exactly once')
    rebuilt=learn(indexes,m['name'],m['mask'],m['anchor'],m['min_samples'],m['min_sources'],cancelled)
    if [r['source_sha256'] for r in rebuilt['records']]!=[r['source_sha256'] for r in m['records']]:
        raise ValueError('Original reference recording hashes differ')
    if encode(rebuilt)!=encode(m):raise ValueError('Reference statistics differ from original recordings')
    return rebuilt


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
    fd,tmp=tempfile.mkstemp(prefix='.la-multi-cycle-',suffix='.partial',dir=dest.parent)
    try:
        with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
        os.link(tmp,dest)
    finally:os.unlink(tmp)
    return hashlib.sha256(raw).hexdigest()


def diagnose(index,model,limit=single.LIMIT,cancelled=lambda:False):
    m=checked(model)
    if not single.integer(limit,1,single.LIMIT):raise ValueError('Invalid detail limit')
    ref={tuple(e['sequence']):e for e in aggregate(m)};seen=set();counts=dict.fromkeys(CATEGORIES,0);rows={k:[] for k in CATEGORIES};observed=0
    def visit(r):
        nonlocal observed
        d=r['ticks'];observed+=d;e=None
        if r['kind']!='complete':k=r['kind']
        elif r['steps']>single.MAX_STEPS:k='oversize'
        else:
            seq=tuple(r['sequence']);e=ref.get(seq)
            if e is not None:seen.add(seq)
            k='novel' if e is None else 'insufficient' if not e['sufficient'] else 'short' if d<e['min'] else 'long' if d>e['max'] else 'within'
        counts[k]+=1
        if len(rows[k])<limit:rows[k].append(dict(r,category=k,reference=dict(e) if e else None))
    sha=single.observe(index,m['mask'],m['anchor'],visit,cancelled)
    if sha in {rec['source_sha256'] for rec in m['records']}:raise ValueError('Target is a reference recording')
    return dict(model=m,model_sha256=hashlib.sha256(encode(m)).hexdigest(),source_sha256=sha,coverage=single.coverage(index),observed_ticks=observed,counts=counts,rows=rows,limit=limit,unobserved=[dict(e) for s,e in ref.items() if s not in seen])


locate=single.locate
