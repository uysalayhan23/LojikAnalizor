"""Source-verified edge-pair bookmarks; portable JSON without overwriting files."""
import json
import os
import re
import tempfile
from pathlib import Path
from event_core import MAX_TICK, PERIOD_US
from session_index import SessionIndex, strict_json
from pulse_search import fingerprint, ScanCancelled
from wave_edges import EdgeIndex

SCHEMA = 'LA43-R12/1'
LIMIT = 64
MAX_BYTES = 256 * 1024
FIELDS = {'path','sha256','page','a','b','ca','cb','pa','pb','ticks','us','kind','period_us'}


def check(row):
    if not isinstance(row,dict) or set(row)!=FIELDS:raise ValueError('Invalid bookmark fields')
    if not isinstance(row['path'],str) or len(row['path'])>4096 or not Path(row['path']).is_absolute():raise ValueError('Absolute recording path required')
    if not isinstance(row['sha256'],str) or not re.fullmatch(r'[0-9a-f]{64}',row['sha256']):raise ValueError('Invalid source SHA256')
    for key,lo,hi in (('page',0,MAX_TICK),('a',0,MAX_TICK),('b',0,MAX_TICK),('ca',0,7),('cb',0,7),('pa',0,1),('pb',0,1),('ticks',-MAX_TICK,MAX_TICK),('us',-MAX_TICK*PERIOD_US,MAX_TICK*PERIOD_US),('period_us',PERIOD_US,PERIOD_US)):
        if type(row[key]) is not int or not lo<=row[key]<=hi:raise ValueError('Invalid bookmark '+key)
    delta=row['b']-row['a']
    kind=('same_edge' if row['ca']==row['cb'] else 'same_tick') if delta==0 else ('after' if delta>0 else 'before')
    if row['ticks']!=delta or row['us']!=delta*PERIOD_US or row['kind']!=kind:raise ValueError('Inconsistent signed measurement')
    return dict(row)


def live(index):
    with open(index.path,'rb') as f:
        if index._signature(f)!=index.signature:raise ValueError('Recording changed')


def capture(index,page,segments,a,b,ca,cb,pa,pb,cancelled=lambda:False):
    digest=fingerprint(index,cancelled)
    fresh=index.page(page)
    if tuple(fresh)!=tuple(segments):raise ValueError('Displayed page differs from source')
    pair=EdgeIndex(fresh).pair(a,b,ca,cb,pa,pb)
    if fingerprint(index,cancelled)!=digest:raise ValueError('Recording changed')
    if cancelled():raise ScanCancelled()
    return check(dict(path=str(Path(index.path).resolve()),sha256=digest,page=page,a=a,b=b,ca=ca,cb=cb,pa=pair['a'],pb=pair['b'],ticks=pair['ticks'],us=pair['us'],kind=pair['kind'],period_us=PERIOD_US))


def restore(row,cancelled=lambda:False):
    row=check(row)
    if cancelled():raise ScanCancelled()
    index=SessionIndex(row['path'])
    if fingerprint(index,cancelled)!=row['sha256']:raise ValueError('Recording differs from bookmark')
    if row['page']>=len(index.offsets):raise ValueError('Bookmark page unavailable')
    segments=index.page(row['page'])
    pair=EdgeIndex(segments).pair(row['a'],row['b'],row['ca'],row['cb'],row['pa'],row['pb'])
    if (pair['ticks'],pair['us'],pair['kind'])!=(row['ticks'],row['us'],row['kind']):raise ValueError('Bookmark measurement differs')
    if fingerprint(index,cancelled)!=row['sha256']:raise ValueError('Recording changed')
    if cancelled():raise ScanCancelled()
    return index,segments


def merge(existing,incoming):
    rows=[]
    for row in (*existing,*incoming):
        row=check(row)
        if row not in rows:rows.append(row)
        if len(rows)>LIMIT:raise ValueError('Bookmark limit exceeded')
    return rows


def read(path,cancelled=lambda:False):
    with open(path,'rb') as f:raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError('Bookmark file too large')
    data=strict_json(raw)
    if not isinstance(data,dict) or set(data)!={'schema','bookmarks'} or data['schema']!=SCHEMA or not isinstance(data['bookmarks'],list) or not 1<=len(data['bookmarks'])<=LIMIT:raise ValueError('Invalid bookmark document')
    rows=merge([],data['bookmarks'])
    for row in rows:restore(row,cancelled)
    return rows


def export(rows,destination,cancelled=lambda:False):
    rows=merge([],rows)
    if not rows:raise ValueError('No bookmarks')
    dest=Path(destination).absolute()
    if os.path.lexists(dest):raise FileExistsError(dest)
    verified=[restore(row,cancelled)[0] for row in rows]
    raw=(json.dumps({'schema':SCHEMA,'bookmarks':rows},ensure_ascii=False,indent=2)+'\n').encode('utf-8')
    if len(raw)>MAX_BYTES:raise ValueError('Bookmark file too large')
    fd,name=tempfile.mkstemp(prefix='.la-bookmarks-',suffix='.partial',dir=dest.parent)
    try:
        with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
        for row,index in zip(rows,verified):
            if fingerprint(index,cancelled)!=row['sha256']:raise ValueError('Recording changed before export')
        if cancelled():raise ScanCancelled()
        os.link(name,dest)
        return len(rows)
    finally:os.unlink(name)
