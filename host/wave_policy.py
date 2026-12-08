"""Portable, explicit nominal tolerance profiles; no measurement certification."""
import json
import os
import tempfile
from pathlib import Path
from event_core import PERIOD_US
from pulse_search import ScanCancelled
from session_index import strict_json
from wave_review import limits

SCHEMA = 'LA43-R15/1'
LIMIT = 64
MAX_BYTES = 64 * 1024
FIELDS = {'label','ca','pa','cb','pb','min_us','max_us'}


def key_check(key):
    if not isinstance(key,tuple) or len(key)!=5:raise ValueError('Invalid tolerance group')
    label,ca,pa,cb,pb=key
    if not isinstance(label,str) or not label.strip() or len(label)>80 or any(ord(c)<32 or 127<=ord(c)<160 or 0xd800<=ord(c)<=0xdfff for c in label):raise ValueError('Invalid group label')
    for value,maximum in ((ca,7),(pa,1),(cb,7),(pb,1)):
        if type(value) is not int or not 0<=value<=maximum:raise ValueError('Invalid group channel or direction')
    return key


def merge(existing,incoming):
    result={}
    for policies in (existing,incoming):
        if not isinstance(policies,dict):raise ValueError('Invalid tolerance policy map')
        for key,bounds in policies.items():
            key=key_check(key)
            if not isinstance(bounds,(tuple,list)) or len(bounds)!=2:raise ValueError('Invalid tolerance bounds')
            bounds=limits(*bounds)
            if key in result and result[key]!=bounds:raise ValueError('Conflicting tolerance group; profile unchanged')
            result[key]=bounds
            if len(result)>LIMIT:raise ValueError('Tolerance group limit exceeded')
    return result


def read(path,cancelled=lambda:False):
    if cancelled():raise ScanCancelled()
    with open(path,'rb') as f:raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError('Tolerance profile too large')
    doc=strict_json(raw)
    if not isinstance(doc,dict) or set(doc)!={'schema','period_us','groups'} or doc['schema']!=SCHEMA or type(doc['period_us']) is not int or doc['period_us']!=PERIOD_US or not isinstance(doc['groups'],list) or not 1<=len(doc['groups'])<=LIMIT:raise ValueError('Invalid tolerance profile')
    result={}
    for row in doc['groups']:
        if cancelled():raise ScanCancelled()
        if not isinstance(row,dict) or set(row)!=FIELDS:raise ValueError('Invalid tolerance group fields')
        key=key_check(tuple(row[k] for k in ('label','ca','pa','cb','pb')))
        if key in result:raise ValueError('Duplicate tolerance group')
        result[key]=limits(row['min_us'],row['max_us'])
    if cancelled():raise ScanCancelled()
    return result


def export(policies,destination,cancelled=lambda:False):
    policies=merge({},policies)
    if not policies:raise ValueError('No tolerance groups')
    if cancelled():raise ScanCancelled()
    dest=Path(destination).absolute()
    if os.path.lexists(dest):raise FileExistsError(dest)
    groups=[dict(label=k[0],ca=k[1],pa=k[2],cb=k[3],pb=k[4],min_us=v[0],max_us=v[1]) for k,v in sorted(policies.items())]
    raw=(json.dumps(dict(schema=SCHEMA,period_us=PERIOD_US,groups=groups),ensure_ascii=False,indent=2)+'\n').encode('utf-8')
    if len(raw)>MAX_BYTES:raise ValueError('Tolerance profile too large')
    fd,name=tempfile.mkstemp(prefix='.la-policy-',suffix='.partial',dir=dest.parent)
    try:
        with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
        if cancelled():raise ScanCancelled()
        os.link(name,dest)
        return len(groups)
    finally:os.unlink(name)
