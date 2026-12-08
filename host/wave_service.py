"""Annotated, source-verified measurement memory and service reporting."""
import csv
import io
import json
import os
import tempfile
from pathlib import Path
from session_index import SessionIndex, strict_json
from pulse_search import fingerprint, ScanCancelled
import wave_bookmarks as base

SCHEMA = 'LA43-R13/1'
LIMIT = base.LIMIT
MAX_BYTES = base.MAX_BYTES
META = {'label','note'}
HEADER = ('schema','label','note','source_path','source_sha256','record_version','page_1based',
          'a_tick','a_channel_1based','a_edge','b_tick','b_channel_1based','b_edge',
          'signed_ticks','nominal_us','period_us','relation','scope')


def measurement(row):
    if not isinstance(row,dict) or set(row) not in (base.FIELDS,base.FIELDS|META):
        raise ValueError('Invalid service bookmark fields')
    return base.check({k:row[k] for k in base.FIELDS})


def annotate(row,label,note):
    result=measurement(row)
    for value,limit in ((label,80),(note,512)):
        if not isinstance(value,str) or len(value)>limit or any(ord(c)<32 or 127<=ord(c)<160 or 0xd800<=ord(c)<=0xdfff for c in value):
            raise ValueError('Invalid label/note')
    if label or note:result.update(label=label,note=note)
    return result


def check(row):
    return annotate(row,row.get('label',''),row.get('note','')) if isinstance(row,dict) else measurement(row)


def merge(existing,incoming):
    rows=[]
    for row in (*existing,*incoming):
        row=check(row);key=measurement(row)
        for i,old in enumerate(rows):
            if measurement(old)==key:
                fields=[]
                for name in ('label','note'):
                    a,b=old.get(name,''),row.get(name,'')
                    if a and b and a!=b:raise ValueError('Conflicting annotation; existing memory unchanged')
                    fields.append(a or b)
                rows[i]=annotate(old,*fields);break
        else:rows.append(row)
        if len(rows)>LIMIT:raise ValueError('Bookmark limit exceeded')
    return rows


def restore(row,cancelled=lambda:False):
    return base.restore(measurement(check(row)),cancelled)


def relocate(row,path,cancelled=lambda:False):
    row=check(row);candidate=dict(row,path=str(Path(path).resolve()))
    restore(candidate,cancelled)
    return candidate


def read(path,cancelled=lambda:False,replacement=None):
    with open(path,'rb') as f:raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError('Bookmark file too large')
    data=strict_json(raw)
    if not isinstance(data,dict) or set(data)!={'schema','bookmarks'} or data['schema'] not in (SCHEMA,base.SCHEMA) or not isinstance(data['bookmarks'],list) or not 1<=len(data['bookmarks'])<=LIMIT:
        raise ValueError('Invalid bookmark document')
    if data['schema']==base.SCHEMA:
        for row in data['bookmarks']:base.check(row)
    rows=merge([],data['bookmarks'])
    if replacement is not None:
        index=SessionIndex(replacement);digest=fingerprint(index,cancelled)
        if not any(r['sha256']==digest for r in rows):raise ValueError('No bookmark matches selected source SHA256')
        rows=merge([],[dict(r,path=str(Path(replacement).resolve())) if r['sha256']==digest else r for r in rows])
    for row in rows:restore(row,cancelled)
    return rows


def _publish(rows,destination,encode,cancelled):
    rows=merge([],rows)
    if not rows:raise ValueError('No bookmarks')
    dest=Path(destination).absolute()
    if os.path.lexists(dest):raise FileExistsError(dest)
    verified=[restore(row,cancelled)[0] for row in rows]
    raw=encode(rows,verified)
    if len(raw)>MAX_BYTES:raise ValueError('Report too large')
    fd,name=tempfile.mkstemp(prefix='.la-service-',suffix='.partial',dir=dest.parent)
    try:
        with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
        for row,index in zip(rows,verified):
            if fingerprint(index,cancelled)!=row['sha256']:raise ValueError('Recording changed before export')
        if cancelled():raise ScanCancelled()
        os.link(name,dest)
        return len(rows)
    finally:os.unlink(name)


def export(rows,destination,cancelled=lambda:False):
    rows=merge([],rows)
    if all(not META.intersection(r) for r in rows):return base.export(rows,destination,cancelled)
    return _publish(rows,destination,lambda rs,_:(json.dumps({'schema':SCHEMA,'bookmarks':rs},ensure_ascii=False,indent=2)+'\n').encode('utf-8'),cancelled)


def csv_text(value):
    # Spreadsheet formula mitigation for untrusted textual fields only.
    if value.lstrip().startswith(('=','+','-','@')) or value.startswith(('\t','\r','\n')):return "'"+value
    return value


def report(rows,destination,cancelled=lambda:False):
    def encode(rs,indices):
        stream=io.StringIO(newline='');writer=csv.writer(stream);writer.writerow(HEADER)
        for r,index in zip(rs,indices):
            writer.writerow((SCHEMA,csv_text(r.get('label','')),csv_text(r.get('note','')),csv_text(r['path']),r['sha256'],index.version,r['page']+1,
                             r['a'],r['ca']+1,'rising' if r['pa'] else 'falling',r['b'],r['cb']+1,'rising' if r['pb'] else 'falling',
                             r['ticks'],r['us'],r['period_us'],r['kind'],'recorded nominal; not physical simultaneity or causality'))
        return stream.getvalue().encode('utf-8-sig')
    return _publish(rows,destination,encode,cancelled)
