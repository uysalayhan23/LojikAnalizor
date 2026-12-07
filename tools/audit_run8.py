"""Independently verify the downloaded cloud R5 board against its original and the local candidate."""
import sys,json,collections,hashlib
from pathlib import Path
from power_optimize import parse,fields,field,xy,key,POWER

def tracks(root):
    nets={n[1]:n[2] for n in fields(root,'net')}
    result={}
    for t in fields(root,'segment'):
        k=key(nets[field(t,'net')[1]],field(t,'layer')[1],xy(t,'start'),xy(t,'end'))
        assert k not in result
        result[k]=float(field(t,'width')[1])
    return result

def audit(before,after,local):
    a,b,c=map(lambda p:parse(Path(p).read_text()),(before,after,local))
    ta,tb,tc=map(tracks,(a,b,c))
    assert len(ta)==len(tb)==len(tc)==884 and ta.keys()==tb.keys()
    assert tb==tc
    changes=[k for k in ta if ta[k]!=tb[k]]
    assert len(changes)==130 and all(k[0] in POWER and ta[k]==.25 and tb[k] in (.5,.75,1.) for k in changes)
    for x,y in zip(fields(a,'segment'),fields(b,'segment')):field(y,'width')[1]=field(x,'width')[1]
    assert a==b
    assert len(fields(a,'footprint'))==80 and sum(len(fields(x,'pad')) for x in fields(a,'footprint'))==216 and len(fields(a,'via'))==8
    return {'cloud_local_track_geometry_width_exact':884,'changed_power_widths':130,'unchanged_widths':754,'width_histogram':dict(collections.Counter(str(tb[k]) for k in changes)), 'cloud_other_parsed_objects_exact':True,'footprints':80,'pads':216,'vias':8,'cloud_board_sha256':hashlib.sha256(Path(after).read_bytes()).hexdigest(),'production_release':False}
if __name__=='__main__':print(json.dumps(audit(*sys.argv[1:4]),indent=2))
