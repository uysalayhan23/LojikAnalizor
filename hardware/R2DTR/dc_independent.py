"""Independent 25C Ebers-Moll DC calculation (not ngspice or a vendor model).
Uses SciPy nonlinear KCL solver; no Early effect, avalanche, self heating or transients; 1 Gohm numerical shunts.
"""
import csv,json,sys
from pathlib import Path
import numpy as np
from scipy.optimize import root,least_squares
from scipy.special import wrightomega
from spice_matrix import MODELS,FAULTS
VT=8.617333262e-5*298.15
NODES=('rect','he','hb','leda','ledk','low_em','low_base')

def diode(v,is_,n,rs):
    vt=n*VT
    if rs:return vt/rs*wrightomega(np.log(rs*is_/vt)+(v+rs*is_)/vt)-is_
    return is_*np.expm1(np.clip(v/vt,-100,40))

def bjt(c,b,e,pol):
    # Ideal transport-current Ebers-Moll, IS=1e-14, BF=100, BR=5.
    f=1e-14*np.expm1(np.clip(pol*(b-e)/VT,-100,40))
    r=1e-14*np.expm1(np.clip(pol*(b-c)/VT,-100,40))
    ic=pol*(f-1.2*r);ib=pol*(.01*f+.2*r);ie=-ic-ib
    return ic,ib,ie

def circuit(x,v,model,fault):
    isled,rb=MODELS[model];vs=dict(zip(NODES,x));vs.update({'in':v,'gnd':0.});k={n:0. for n in vs};power={}
    def branch(name,a,b,i):
        k[a]+=i;k[b]-=i;power[name]=(vs[a]-vs[b])*i
    def res(name,a,b,r):branch(name,a,b,(vs[a]-vs[b])/r)
    def tr(name,c,b,e,p):
        currents=bjt(vs[c],vs[b],vs[e],p)
        for n,i in zip((c,b,e),currents):k[n]+=i
        power[name]=sum(vs[n]*i for n,i in zip((c,b,e),currents))
    branch('Drect','in','rect',diode(v-vs['rect'],1e-6,1.1,.5))
    res('RSH','rect','he',91);res('RBH','hb','gnd',rb)
    tr('QHP','leda','hb','he',-1);tr('QHF','hb','he','rect',-1)
    led=diode(vs['leda']-vs['ledk'],float(isled),1.6,5)
    branch('LED','leda','ledk',led);branch('Dclamp','ledk','leda',diode(vs['ledk']-vs['leda'],2e-9,1.8,.5))
    tr('QLP','ledk','low_base','low_em',1);tr('QLF','low_base','low_em','gnd',1)
    res('RSL','low_em','gnd',91);res('RBL','rect','low_base',rb)
    if fault=='high_short':res('fault','he','leda',.01)
    if fault=='low_short':res('fault','ledk','low_em',.01)
    # Explicit numerical shunt to remove floating-node singularity (1 Gohm).
    for n in NODES:res('GMIN_'+n,n,'gnd',1e9)
    residual=np.array([k[n] for n in NODES]);source_w=v*k['in']
    return residual,dict(led_mA=1000*led,input_mA=1000*k['in'],source_W=source_w,component_W=power,power_balance_W=source_w-sum(power.values()))

def sweep(model,fault):
    x=np.zeros(len(NODES));prev=x.copy();rows=[]
    for i in range(961):
        v=i*.03
        guess=x+(x-prev) if i>1 else np.array([v,v,0,v/2,v/2,0,v])
        fun=lambda z:circuit(z,v,model,fault)[0]*1000
        sol=root(fun,guess,tol=1e-10)
        if max(abs(fun(sol.x)))>1e-5:sol=least_squares(fun,guess,xtol=1e-13,ftol=1e-13,gtol=1e-13,max_nfev=300)
        # independent KCL residual check, not solver status alone
        res,r=circuit(sol.x,v,model,fault)
        if not np.all(np.isfinite(sol.x)) or max(abs(res))>1e-8 or abs(r['power_balance_W'])>1e-6:
            raise RuntimeError((model,fault,v,sol.message,res))
        prev=x;x=sol.x;rows.append(dict(v=v,max_kcl_A=float(max(abs(res))),**r))
    return rows

def run(raw_dir=None):
    results=[]
    if raw_dir is not None:raw_dir=Path(raw_dir);raw_dir.mkdir(parents=True,exist_ok=True)
    for model in MODELS:
        for fault in FAULTS:
            r=sweep(model,fault)
            if raw_dir is not None:
                rows=[{k:v for k,v in x.items() if k!='component_W'}|{k+'_W':v for k,v in x['component_W'].items()} for x in r]
                with (raw_dir/f'{model}_{fault}.csv').open('w',newline='') as f:
                    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
            points={str(v):r[round(v/.03)] for v in (2.97,3.3,4.5,12,24,28.8)}
            results.append(dict(model=model,fault=fault,points=points,max_led_mA=max(x['led_mA'] for x in r),max_pass_W=max(max(x['component_W'][k] for k in ('QHP','QLP')) for x in r),max_bias_W=max(max(x['component_W'][k] for k in ('RBH','RBL')) for x in r),max_input_mA=max(x['input_mA'] for x in r),max_kcl_A=max(x['max_kcl_A'] for x in r),max_power_balance_W=max(abs(x['power_balance_W']) for x in r),rows=len(r)))
    return dict(scope='Independent generic ideal Ebers-Moll DC at 25C, not ngspice; no vendor, SOA, reverse, temperature or physical qualification',results=results,validated_points=sum(r['rows'] for r in results),production_release=False)
if __name__=='__main__':print(json.dumps(run(sys.argv[1] if len(sys.argv)>1 else None),indent=2))
