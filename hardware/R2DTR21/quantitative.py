"""R21 generic nonlinear DC and sampled waveform screen; never physical acceptance.
Python + NumPy + SciPy; run with --test or without arguments for report.
"""
import csv, hashlib, io, json, math, sys, unittest
from pathlib import Path
import numpy as np
from scipy.optimize import root, least_squares
from scipy.special import wrightomega
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'R2DTR20'))
import fault_gate as r20
PIN='74d1ea01b51bcbe22e0f69bacd7c3e7fdbb8baf7'
FAULTS=['normal','QHP:short','QLP:short','QHF:open','QLF:open','RSH:short','RSL:short','RBH:short','RBL:short','RBH:open','RBL:open','DR:short','DL:open']


def baseline():
    if r20.r19.r18.r17.r16.git_blob(Path(r20.__file__).read_bytes())!=PIN:raise ValueError('R20 source mismatch')
    a=r20.baseline();b=r20.design(a)
    return a,b


def field(block):
    out={}
    for p in block:
        ref=p['ref'].rstrip('0123456789')
        if ref in ('JIN','RP'):continue
        pins=tuple(p['pins'][str(i)].split('_',1)[1] for i in range(1,3 if ref=='UO' else len(p['pins'])+1))
        out[ref]=(p['value'],pins)
    return out


def solve(parts,voltage,fault):
    # Exact source connectivity, generic 25C devices. Open feedback collector
    # has an internal floating terminal (1G numerical reference). No avalanche.
    ft,mode=fault.split(':') if ':' in fault else ('','')
    nodes=sorted({n for _,pins in parts.values() for n in pins}-{'IN','RET'})
    if mode=='open' and ft.startswith('Q'):nodes.append('FLOAT_C')
    vt=.025692579
    def eq(x,v):
        z=dict(zip(nodes,x));z.update(IN=v,RET=0.);k=dict.fromkeys(z,0.);pw={};curr={};rev={}
        def stamp(ref,pins,ii):
            for n,i in zip(pins,ii):k[n]+=i
            pw[ref]=sum(z[n]*i for n,i in zip(pins,ii));curr[ref]=ii[0]
        def branch(ref,a,b,i):stamp(ref,(a,b),(i,-i))
        def res(ref,a,b,r):branch(ref,a,b,(z[a]-z[b])/r)
        def diode(ref,a,b,isat,n,rs):
            u=n*vt;d=z[a]-z[b];i=u/rs*wrightomega(math.log(rs*isat/u)+(d+rs*isat)/u)-isat
            branch(ref,a,b,i)
        for ref,(value,pins) in parts.items():
            if ref==ft and mode=='open' and not ref.startswith('Q'):continue
            if ref.startswith('R'):
                res(ref,*pins,.01 if ref==ft and mode=='short' else 91 if ref in ('RSH','RSL') else 2400)
            elif ref.startswith('Q'):
                e,b,c=pins;pol=-1 if ref.startswith('QH') else 1
                if ref==ft and mode=='open':c='FLOAT_C'
                f=1e-14*np.expm1(np.clip(pol*(z[b]-z[e])/vt,-100,40));r=1e-14*np.expm1(np.clip(pol*(z[b]-z[c])/vt,-100,40))
                ic=pol*(f-1.2*r);ib=pol*(.01*f+.2*r);stamp(ref,(c,b,e),(ic,ib,-ic-ib));rev[ref]=max(0.,pol*(z[e]-z[b]))
                if ref==ft and mode=='short':res('SHORT',e,c,.01)
            elif ref=='DR':
                if ref==ft and mode=='short':res(ref,*pins,.01)
                else:diode(ref,pins[1],pins[0],1e-6 if value=='1N5819' else 1e-10,1.1 if value=='1N5819' else 1.8,.5)
            elif ref=='DL':diode(ref,pins[1],pins[0],2e-9,1.8,.5)
            elif ref=='UO':diode(ref,*pins,1e-20,1.6,5.)
            else:raise ValueError(ref)
        for n in nodes:res('GMIN_'+n,n,'RET',1e9)
        return np.array([k[n] for n in nodes]),dict(led_mA=1000*curr['UO'],input_mA=1000*k['IN'],max_pass_W=max(pw['QHP'],pw['QLP']),max_reverse_BE_V=max(rev.values()),power_error_W=abs(v*k['IN']-sum(pw.values())))
    x=np.zeros(len(nodes));maxerr=0.
    for v in np.linspace(0,voltage,max(2,int(abs(voltage)/(.3 if fault=='normal' else 1.0))+2))[1:]:
        fun=lambda q:eq(q,v)[0]*1000
        sol=root(fun,x,tol=1e-10)
        if max(abs(fun(sol.x)))>1e-5:sol=least_squares(fun,x,xtol=1e-12,ftol=1e-12,gtol=1e-12,max_nfev=80)
        x=sol.x;res,row=eq(x,v);err=float(max(abs(res)));maxerr=max(maxerr,err)
        if not np.all(np.isfinite(x)) or err>1e-8 or row['power_error_W']>1e-6:raise RuntimeError('KCL/power failure')
    return row|{'max_kcl_A':maxerr,'junction_model_exceeded':row['max_reverse_BE_V']>=5.,'SOA':'UNKNOWN'}


def matrix():
    a,b=baseline();out=[]
    for name,blocks in [('R19',a),('R20',b)]:
        parts=field(blocks[0]);assert all(field(x)==parts for x in blocks[:8])
        for f in FAULTS:
            for v in (4.5,28.8,-28.8):
                try:out.append(dict(candidate=name,fault=f,V=v,**solve(parts,v,f)))
                except RuntimeError as e:out.append(dict(candidate=name,fault=f,V=v,error=str(e)))
    return out


def waveform(data,row):
    """CSV sample screen; no intersample guarantee. R20 hash checked by caller."""
    rd=csv.reader(io.StringIO(data.decode('utf-8')))
    if next(rd,None)!=['t_us','input_V','sig_V','vcc_V','if_mA']:raise ValueError('header')
    a=np.array([[float(x) for x in r] for r in rd]);u=row['sample_time_u_us']
    if a.ndim!=2 or a.shape[1]!=5 or len(a)<8 or not np.all(np.isfinite(a)) or not math.isfinite(u) or not 0<=u<=.25:raise ValueError('samples')
    t,iv,sig,vc,led=a.T
    if t[0]!=0 or np.any(np.diff(t)<=0) or np.max(np.diff(t))+2*u>2:raise ValueError('timebase')
    if np.any(vc-row['vcc_u_V']<4.75) or np.any(vc+row['vcc_u_V']>5.25):raise ValueError('rail')
    target=row['nominal_input_V'];iu=row['input_u_V'];su=row['sig_u_V'];vu=row['vcc_u_V'];fu=row['if_u_mA']
    low=np.abs(iv)+iu<=.02;high=np.abs(iv-target)+iu<=.01*target
    on=(sig+su<=.2*(vc-vu))&(led-fu>0);off=(sig-su>=.7*(vc+vu))&(led+fu<=.1)&(led>=0)
    pre,post,old,new=(low,high,off,on) if row['state']=='on' else (high,low,on,off)
    if not np.all((pre&old)[:3]) or not np.all((post&new)[-3:]):raise ValueError('endpoints')
    start=np.where(~pre)[0][0]-1;finish=np.where(~(post&new))[0][-1]+1
    if np.any(pre[start+1:]) or np.any(new[:start+1]):raise ValueError('extra edge')
    delay=t[finish]-t[start]+2*u
    return dict(samples=len(a),delay_upper_us=float(delay),status='SAMPLE_SCREEN_PASS' if delay<=25 else 'FAIL_DELAY',physical=False)


def bbm_waveform(data,time_u,rail_u,current_u):
    """Sampled contact monitor and rail/adapter current. No intersample proof."""
    rd=csv.reader(io.StringIO(data.decode('utf-8')))
    if next(rd,None)!=['t_us','usb_closed','ext_closed','rail_V','adapter_mA']:raise ValueError('BBM header')
    a=np.array([[float(x) for x in r] for r in rd])
    if a.ndim!=2 or a.shape[1]!=5 or len(a)<6 or not np.all(np.isfinite(a)):raise ValueError('BBM samples')
    if not all(math.isfinite(u) and u>=0 for u in (time_u,rail_u,current_u)) or time_u>.25:raise ValueError('BBM uncertainty')
    t,usb,ext,rail,adapter=a.T
    if t[0]!=0 or np.any(np.diff(t)<=0) or np.max(np.diff(t))+2*time_u>2:raise ValueError('BBM timebase')
    if not np.all(np.isin(usb,[0,1])) or not np.all(np.isin(ext,[0,1])):raise ValueError('contacts')
    st=list(zip(usb.astype(int),ext.astype(int)));runs=[st[0]]
    for x in st[1:]:
        if x!=runs[-1]:runs.append(x)
    gap=t[(usb==0)&(ext==0)];valid=runs in ([(1,0),(0,0),(0,1)],[(0,1),(0,0),(1,0)])
    lower=max(0.,float(gap[-1]-gap[0]-2*time_u)) if len(gap) else 0.
    off=rail+rail_u<=.3
    return dict(samples=len(a),sampled_overlap=bool(np.any((usb==1)&(ext==1))),gap_lower_us=lower,rail_min_V=float(min(rail)-rail_u),rail_max_V=float(max(rail)+rail_u),off_adapter_abs_upper_mA=float(max(abs(adapter[off]))+current_u) if np.any(off) else None,status='SAMPLE_SCREEN_PASS' if valid and lower>0 else 'FAIL_CONTACT_SEQUENCE',physical=False)


def evaluate(records,rootdir):
    base=r20.evaluate(records,rootdir);issues=[];rootdir=Path(rootdir).resolve()
    for r in records:
        try:
            p=(rootdir/r['waveform_file']).resolve()
            if not p.is_relative_to(rootdir) or not p.is_file() or p.stat().st_size>16*1024*1024:raise ValueError('path')
            data=p.read_bytes()
            if hashlib.sha256(data).hexdigest()!=r['waveform_sha256']:raise ValueError('digest')
            for key in ('instrument_id','calibration_id','device_id'):
                if not isinstance(r.get(key),str) or not r[key].strip():raise ValueError(key)
            if waveform(data,r)['status']!='SAMPLE_SCREEN_PASS':raise ValueError('delay')
        except (ValueError,KeyError,TypeError,OSError) as e:issues.append((r['channel'],r['state'],str(e)))
    base['sample_issues']=issues
    if issues and not base['missing']:base['status']='FAIL'
    return base


class Tests(unittest.TestCase):
    def test_actual_source(self):
        a,b=baseline();self.assertEqual(a[-1],b[-1]);self.assertTrue(all(field(x)==field(a[0]) for x in a[:8]));self.assertNotEqual(field(a[0]),field(b[0]))
    def test_dc(self):
        p=field(baseline()[0][0]);n=solve(p,24,'normal');self.assertGreater(n['led_mA'],1);self.assertLess(n['max_kcl_A'],1e-8);self.assertEqual(n['SOA'],'UNKNOWN');self.assertLess(solve(p,24,'RBH:open')['led_mA'],n['led_mA'])
    def test_waveform(self):
        row=dict(state='on',nominal_input_V=5.5,sample_time_u_us=.1,vcc_u_V=.01,input_u_V=.01,sig_u_V=.01,if_u_mA=.01)
        def trace(n):return ('t_us,input_V,sig_V,vcc_V,if_mA\n'+'\n'.join(f'{i},{0 if i<3 else 5.5},{5 if i<n else .3},5,{0 if i<n else 6}' for i in range(n+4))).encode()
        self.assertEqual(waveform(trace(5),row)['status'],'SAMPLE_SCREEN_PASS');self.assertEqual(waveform(trace(30),row)['status'],'FAIL_DELAY')
        with self.assertRaises(ValueError):waveform(trace(5).replace(b'5.5',b'nan'),row)
    def test_bbm(self):
        good=b't_us,usb_closed,ext_closed,rail_V,adapter_mA\n0,1,0,5,0\n1,1,0,5,0\n2,0,0,4.9,0\n3,0,0,4.8,0\n4,0,1,5,0\n5,0,1,5,0'
        self.assertEqual(bbm_waveform(good,.1,.01,.001)['status'],'SAMPLE_SCREEN_PASS')
        self.assertEqual(bbm_waveform(good.replace(b'2,0,0',b'2,1,1'),.1,.01,.001)['status'],'FAIL_CONTACT_SEQUENCE')
        with self.assertRaises(ValueError):bbm_waveform(good.replace(b'3,0,0',b'30,0,0'),.1,.01,.001)
    def test_empty(self):self.assertEqual(evaluate([],'.')['status'],'INCOMPLETE')

if __name__=='__main__':
    if '--test' in sys.argv:unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif '--bbm' in sys.argv:print(json.dumps(bbm_waveform(Path(sys.argv[2]).read_bytes(),*map(float,sys.argv[3:6])),indent=2))
    elif '--records' in sys.argv:print(json.dumps(evaluate(json.loads(Path(sys.argv[2]).read_text()),sys.argv[3]),indent=2))
    else:print(json.dumps(matrix(),indent=2,default=float))
