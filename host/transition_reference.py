"""Reusable observed transition reference, not an allowed-state safety specification."""
import hashlib
import json
import os
import tempfile
from pathlib import Path
from event_core import PERIOD_US, STOP, LOST
from session_index import strict_json, SessionIndex
from state_matrix import scan, locate, validate
from pulse_search import ScanCancelled

SCHEMA = 'LA-transition-reference/1'
MAX_BYTES = 4 * 1024 * 1024


def checked(model):
    keys = {'schema','name','mask','period_us','source_sha256','version','observed_ticks','blocks','coverage','states','edges'}
    if type(model) is not dict or set(model) != keys or model['schema'] != SCHEMA:
        raise ValueError('Invalid reference schema')
    name=model['name'];sha=model['source_sha256'];mask=validate(model['mask'])
    if not isinstance(name,str) or not name.isprintable() or not 1<=len(name.strip())<=80:raise ValueError('Invalid reference name')
    if not isinstance(sha,str) or len(sha)!=64 or any(c not in '0123456789abcdef' for c in sha):raise ValueError('Invalid source SHA256')
    if type(model['period_us']) is not int or model['period_us']!=PERIOD_US or model['version'] not in ('LA02','LA03','LA04'):raise ValueError('Unsupported reference timing/version')
    observed,blocks=model['observed_ticks'],model['blocks']
    if type(observed) is not int or type(blocks) is not int or not 1<=blocks<=observed:raise ValueError('Invalid observed coverage')
    coverage=model['coverage']
    if coverage not in ('stopped','lost','prefix','incomplete','independent_blocks') or (model['version']=='LA02')!=(coverage=='independent_blocks'):raise ValueError('Invalid coverage marker')
    if type(model['states']) is not list or not 1<=len(model['states'])<=256 or type(model['edges']) is not list or len(model['edges'])>65280:raise ValueError('Invalid model rows')
    states={}
    for row in model['states']:
        if type(row) is not list or len(row)!=2:raise ValueError('Invalid state row')
        s,n=row
        if type(s) is not int or s<0 or s&mask!=s or type(n) is not int or n<=0 or s in states:raise ValueError('Invalid state/count')
        states[s]=n
    edges={};incoming={s:0 for s in states};outgoing=incoming.copy()
    for row in model['edges']:
        if type(row) is not list or len(row)!=3:raise ValueError('Invalid edge row')
        a,b,n=row
        if type(a) is not int or type(b) is not int or a not in states or b not in states or a==b or type(n) is not int or n<=0 or (a,b) in edges:raise ValueError('Invalid transition/count')
        edges[a,b]=n;outgoing[a]+=n;incoming[b]+=n
    if sum(states.values())!=observed or sum(edges.values())>observed-blocks or any(max(incoming[s],outgoing[s])>n for s,n in states.items()):raise ValueError('Inconsistent observed counts')
    return dict(model,name=name.strip(),states=[[s,n] for s,n in sorted(states.items())],edges=[[a,b,n] for (a,b),n in sorted(edges.items())])


def coverage(result):
    if result['discontinuous']:return 'independent_blocks'
    if result['prefix_error']:return 'prefix'
    if result['observed_terminal']==LOST:return 'lost'
    return 'stopped' if result['terminal']==STOP else 'incomplete'


def build(index,name,mask=255,cancelled=lambda:False,progress=lambda *a:None):
    r=scan(index,mask,cancelled,progress)
    return checked(dict(schema=SCHEMA,name=name,mask=r['mask'],period_us=r['period_us'],source_sha256=r['source_sha256'],version=r['version'],observed_ticks=r['observed_ticks'],blocks=r['blocks'],coverage=coverage(r),states=[[e['state'],e['ticks']] for e in r['states']],edges=[[e['source'],e['target'],e['count']] for e in r['edges']]))


def encode(model):
    raw=(json.dumps(checked(model),ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode('utf-8')
    if len(raw)>MAX_BYTES:raise ValueError('Reference too large')
    return raw


def decode(raw):
    if type(raw) is not bytes or not 1<=len(raw)<=MAX_BYTES:raise ValueError('Invalid reference size')
    try:return checked(strict_json(raw.decode('utf-8')))
    except (UnicodeError,RecursionError,TypeError,KeyError) as exc:raise ValueError('Invalid reference') from exc


def load(path):
    with open(path,'rb') as f:return decode(f.read(MAX_BYTES+1))


def save(path,model):
    raw=encode(model);dest=Path(path).absolute()
    if os.path.lexists(dest):raise FileExistsError(dest)
    fd,tmp=tempfile.mkstemp(prefix='.la-reference-',suffix='.partial',dir=dest.parent)
    try:
        with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
        os.link(tmp,dest)
    finally:os.unlink(tmp)
    return hashlib.sha256(raw).hexdigest()


def diagnose(index,model,cancelled=lambda:False,progress=lambda *a:None):
    model=checked(model);r=scan(index,model['mask'],cancelled,progress)
    if r['source_sha256']==model['source_sha256']:raise ValueError('Choose a different recording')
    known={s for s,_ in model['states']};ref={(a,b):n for a,b,n in model['edges']};seen=set();rows=[]
    counts=dict(shared=0,novel_pair=0,new_state=0)
    for i,e in enumerate(r['edges']):
        if cancelled():raise ScanCancelled()
        pair=e['source'],e['target'];seen.add(pair)
        status='shared' if pair in ref else 'novel_pair' if all(s in known for s in pair) else 'new_state'
        counts[status]+=e['count'];rows.append(dict(edge=i,status=status,source=pair[0],target=pair[1],reference_count=ref.get(pair,0),observed_count=e['count']))
    absent=[]
    for pair,n in ref.items():
        if cancelled():raise ScanCancelled()
        if pair not in seen:absent.append(dict(source=pair[0],target=pair[1],reference_count=n))
    return dict(model=model,model_sha256=hashlib.sha256(encode(model)).hexdigest(),recording=r,coverage=coverage(r),counts=counts,rows=rows,absent=absent,new_states=[s['state'] for s in r['states'] if s['state'] not in known])


def locate_observed(index,result,row,which='first',cancelled=lambda:False):
    if type(row) is not int or not 0<=row<len(result['rows']):raise ValueError('No observed transition')
    return locate(index,result['recording'],'edges',result['rows'][row]['edge'],which,cancelled)
