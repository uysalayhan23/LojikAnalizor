"""R5 width-only candidate, conservative geometry screen; not KiCad DRC.
Requires Python 3 and Shapely. Source is the actual run-7 board or its regenerated equivalent.
"""
import argparse, collections, hashlib, json, math, re
from pathlib import Path
from shapely.geometry import Point, LineString, box

POWER={'USB_5V','EXT_5V','+5V_L','GND_L'}
WIDTHS=(1.0,.75,.5,.25)
def parse(s):
    stack=[];root=None
    for t in re.findall(r'"(?:\\.|[^"\\])*"|[^\s()"]+|[()]',s):
        if t=='(':
            o=[]
            if stack:stack[-1].append(o)
            elif root is None:root=o
            else:raise ValueError('multiple roots')
            stack.append(o)
        elif t==')':stack.pop()
        else:stack[-1].append(json.loads(t) if t.startswith('"') else t)
    if stack or not root or root[0]!='kicad_pcb':raise ValueError('bad board')
    return root
def fields(o,k):return [x for x in o if isinstance(x,list) and x and x[0]==k]
def field(o,k):return fields(o,k)[0]
def xy(o,k):return tuple(map(float,field(o,k)[1:3]))
def key(net,layer,a,b):return (net,layer,*sorted((a,b)))
def screen(src):
    root=parse(src);nets={n[1]:n[2] for n in fields(root,'net')};obs=[];tracks=[]
    for f in fields(root,'footprint'):
        x,y,*angle=map(float,field(f,'at')[1:]);a=math.radians(angle[0] if angle else 0);c,s=math.cos(a),math.sin(a)
        for p in fields(f,'pad'):
            dx,dy,*pa=map(float,field(p,'at')[1:]);px,py=x+c*dx+s*dy,y-s*dx+c*dy
            w,h=xy(p,'size');ang=math.radians(pa[0] if pa else 0);ww=abs(w*math.cos(ang))+abs(h*math.sin(ang));hh=abs(w*math.sin(ang))+abs(h*math.cos(ang))
            n=fields(p,'net');n=n[0][2] if n else ''
            assert p[2]=='thru_hole'
            obs.append((n,3,box(px-ww/2,py-hh/2,px+ww/2,py+hh/2)))
    for v in fields(root,'via'):
        n=nets[field(v,'net')[1]];assert field(v,'layers')[1:]==['F.Cu','B.Cu'];obs.append((n,3,Point(xy(v,'at')).buffer(float(field(v,'size')[1])/2,32)))
    for t in fields(root,'segment'):
        n=nets[field(t,'net')[1]];l=field(t,'layer')[1];a,b=xy(t,'start'),xy(t,'end');w=float(field(t,'width')[1]);assert w==.25
        g=LineString([a,b]);idx=len(obs);obs.append((n,1 if l=='F.Cu' else 2,g.buffer(w/2,32)))
        tracks.append((key(n,l,a,b),field(t,'uuid')[1],idx,g))
    assert len(fields(root,'footprint'))==80 and len(tracks)==884 and len(obs)==1108 and len(fields(root,'via'))==8
    assert len({k for k,*_ in tracks})==884
    # Longer conductors first, stable regardless of KiCad serialization order.
    plan={};mins={'logic':100.,'field':100.};report={}
    for k,uid,i,g in sorted(tracks,key=lambda t:(-t[3].length,t[0])):
        n,l=k[:2]
        if n not in POWER:continue
        _,mask,old=obs[i]
        for w in WIDTHS:
            if w==.25:break
            candidate=g.buffer(w/2,32)
            if not box(.5,-3.5,157.5,103.5).covers(candidate):continue
            if any(candidate.distance(gg)<(2.01 if re.match(r'F[1-8]_',nn) else .31) for j,(nn,ll,gg) in enumerate(obs) if i!=j and nn!=n and mask&ll):continue
            obs[i]=(n,mask,candidate);plan[uid]=w;break
        stat=report.setdefault(n,{'segments':0,'widened':0,'length_mm':0.,'old_ohm_85C':0.,'new_ohm_85C':0.})
        r=.01724*(1+.00393*65)*g.length/1000/.035
        stat['segments']+=1;stat['widened']+=uid in plan;stat['length_mm']+=g.length;stat['old_ohm_85C']+=r/.25;stat['new_ohm_85C']+=r/plan.get(uid,.25)
    for k,uid,i,g in tracks:
        if uid not in plan:continue
        n,mask,c=obs[i]
        for j,(nn,ll,gg) in enumerate(obs):
            if j==i or nn==n or not mask&ll:continue
            group='field' if re.match(r'F[1-8]_',nn) else 'logic';d=c.distance(gg);mins[group]=min(mins[group],d)
            assert d>=(2 if group=='field' else .3), (k,nn,d)
    return root,plan,report,mins

def optimize(src):
    root,plan,report,mins=screen(src)
    # Only replace width within top-level segment blocks; verify every other parsed object.
    seen=set()
    def change(m):
        s=m[0];u=re.search(r'\(uuid "?([a-f0-9-]+)"?\)',s).group(1)
        if u not in plan:return s
        assert u not in seen;seen.add(u)
        s,n=re.subn(r'\(width 0\.25\)',f'(width {plan[u]})',s);assert n==1
        return s
    dst=re.sub(r'(?ms)^\t\(segment\s*\n.*?^\t\)',change,src)
    assert seen==set(plan)
    after=parse(dst)
    for a,b in zip(fields(root,'segment'),fields(after,'segment')):
        uid=field(a,'uuid')[1];assert float(field(b,'width')[1])==plan.get(uid,.25)
        field(b,'width')[1]=field(a,'width')[1]
    assert after==root
    def bound(which,suffix):return sum(report[n][suffix] for n in (which,'+5V_L','GND_L'))*.1
    return dst,{'scope':'width-only local geometry model; no production release','widened_segments':len(plan),'width_counts':dict(collections.Counter(str(x) for x in plan.values())),'min_screen_clearance_mm':mins,'net_results':report,'drop_100mA_85C_V':{n:{'old':bound(n,'old_ohm_85C'),'new':bound(n,'new_ohm_85C')} for n in ('USB_5V','EXT_5V')},'copper_um':35,'excluded':'contacts, vias, harness, physical source, transients; sums all track resistances per net as conservative simple-path bound'}
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('source',type=Path);ap.add_argument('out',type=Path);a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    src=a.source.read_text();dst,report=optimize(src);target=a.out/'R2-power-width-DRAFT.kicad_pcb';target.write_text(dst)
    report['source_sha256']=hashlib.sha256(a.source.read_bytes()).hexdigest();report['candidate_sha256']=hashlib.sha256(target.read_bytes()).hexdigest()
    (a.out/'power-width-audit.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
