"""210 input network: conditional passive numerical study, NOT a vendor or full-chain model."""
import sys, json, zipfile, hashlib, csv
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
GRAPH='81379d2247ad250e5581bb10f6f2d8721533025c51fd87c407cd7cb7aae72848'
def sha(b):return hashlib.sha256(b).hexdigest()
with zipfile.ZipFile(sys.argv[1]) as z:
    assert z.testzip() is None
    raw=z.read('INTEGRATED_REVIEW_210.json')
assert sha(raw)==GRAPH
a=json.loads(raw);by={p['ref']:p for p in a['parts']}
# Verify both exact physical connection records before solving their identical nominal passive networks.
for p,n,g in [('L_MODULE/','','GND_L'),('A_MODULE/A_MODULE_','A_MODULE_','GND_A')]:
    v=n+'OV5_BETWEEN';e=n+'OV_ENERGY_IN';s=n+'OV_DAMP203'
    for r,pins in {'LE202':{'1':e,'2':v},'RE202':{'1':e,'2':v},'RD203':{'1':v,'2':s},'CD203':{'1':s,'2':g},'CI950':{'1':v,'2':g},'CI205':{'1':v,'2':g},'DT205':{'1':v,'2':g}}.items():assert by[p+r]['pins']==pins,(p,r)
    for r,mpn in {'LE202':'RFS1317-104KL','DT205':'SMBJ7.0CA','CD203':'MKS4C054706G00KSSD'}.items():assert by[p+r]['mpn_candidate']==mpn
    for r,pins in {'RT204':{'1':v,'2':n+'OV204_SENSE'},'RB204':{'1':n+'OV204_SENSE','2':g},'IN207_RT':{'1':v,'2':n+'IN207_UV'},'IN207_RB':{'1':n+'IN207_UV','2':g}}.items():assert by[p+r]['pins']==pins
    assert by[p+'US950']['pins']['5']==v and by[p+'UE906']['pins']['6']==e
L=100e-6;RL=.079;RP=10.;RS=.2;RD=1.5;C=2e-6;CS=47e-6;G=1/484000+1/15000
V0=5.145;VF=12.5;RAMP=50e-9
# Chord approximations through (Vbr,10mA) and (12V,50A); neither is a guaranteed envelope.
def tvs(v,b):
    r=(12-b)/(50-.01);k=b-.01*r
    return np.sign(v)*max(0.,(abs(v)-k)/r)
def solve(b,cut,step):
    def vals(t,y,on):
        il,v,vs=y[:3];src=V0+(VF-V0)*min(1.,t/RAMP)
        e=(src/RS+v/RP-il)/(1/RS+1/RP) if on else v-RP*il
        i= (src-e)/RS if on else 0.;ir=(e-v)/RP;isd=(v-vs)/RD;it=tvs(v,b)
        return src,e,i,ir,isd,it
    def fun(on):
        def f(t,y):
            il,v,vs=y[:3];src,e,i,ir,isd,it=vals(t,y,on)
            return [(e-v-RL*il)/L,(il+ir-isd-it-G*v)/C,isd/CS,src*i,v*it,RS*i*i+RP*ir*ir+RL*il*il+RD*isd*isd+G*v*v]
        return f
    # Pre-fault steady state, isolated downstream switch with zero load at boundary; no buffer or active silicon model.
    rpar=1/(1/RL+1/RP);v=V0/(1+G*(RS+rpar));il=v*G*rpar/RL
    y0=np.array([il,v,v,0.,0.,0.]);end=200e-6 if cut else 100e-6
    times=[0,RAMP]+([cut,end] if cut else [end]);parts=[];cur=y0
    for j,(ta,tb) in enumerate(zip(times,times[1:])):
        on=not cut or ta<cut
        def sat(t,y):return 2.6-abs(y[0])
        sat.terminal=True;sat.direction=-1
        sol=solve_ivp(fun(on),(ta,tb),cur,rtol=1e-9,atol=1e-12,max_step=step,events=sat,dense_output=True)
        assert sol.success,sol.message
        grid=np.linspace(ta,sol.t[-1],max(2,int(np.ceil((sol.t[-1]-ta)/step))+1));yy=sol.sol(grid);parts.append((grid,yy,on));cur=yy[:,-1]
        if sol.status==1:break
    E=lambda y:.5*(L*y[0]**2+C*y[1]**2+CS*y[2]**2)
    residual=cur[3]-cur[4]-cur[5]-(E(cur)-E(y0))
    vpeak=max(np.max(y[1]) for t,y,on in parts);ip=max(np.max(np.abs(y[0])) for t,y,on in parts)
    ppeak=max(max(y[1,k]*tvs(y[1,k],b) for k in range(y.shape[1])) for t,y,on in parts)
    sourcepeak=max(max(abs(vals(t[k],y[:,k],on)[2]) for k in range(len(t))) for t,y,on in parts)
    return dict(breakdown_anchor_V=b,prescribed_cut_us=cut*1e6 if cut else None,end_us=parts[-1][0][-1]*1e6,filtered_peak_V=float(vpeak),inductor_peak_A=float(ip),source_peak_A=float(sourcepeak),tvs_peak_W=float(ppeak),tvs_energy_mJ=float(cur[4]*1e3),energy_residual_J=float(residual),linear_L_limit_reached=bool(ip>=2.6-1e-7)),parts
out=Path(sys.argv[2]);out.mkdir(exist_ok=True);rows=[]
for b in (7.78,8.60):
    for cut in (1.2e-6,20e-6,None):
        x,_=solve(b,cut,50e-9);y,parts=solve(b,cut,25e-9)
        y['peak_step_difference_V']=abs(x['filtered_peak_V']-y['filtered_peak_V']);y['energy_step_difference_mJ']=abs(x['tvs_energy_mJ']-y['tvs_energy_mJ']);assert abs(y['energy_residual_J'])<1e-8 and y['peak_step_difference_V']<.01 and y['energy_step_difference_mJ']<.001
        rows.append(y)
        with (out/f'trace_{b}_{cut}.csv').open('w') as f:
            w=csv.writer(f);w.writerow(['time_s','L_A','filtered_V','snubber_V','source_energy_J','TVS_energy_J','resistive_energy_J','prescribed_source_connected'])
            for t,yy,on in parts:w.writerows([tt,*col,int(on)] for tt,col in zip(t,yy.T))
# 25C catalogue-based conditional DC thermal screen; not a temperature solution.
# At 0.5A diode current, even Vbr_min gives >=3.89 W if monotone isothermal I-V.
thermal=dict(assumed_tvs_dc_current_A=.5,min_isothermal_power_W=.5*7.78,typical_RthetaJA_K_per_W=100,catalog_Tj_max_C=150,ambient_screen_C=25,required_RthetaJA_max_K_per_W=(150-25)/(.5*7.78),max_ideal_heat_sink_W_at_TL50C=5,typical_fixture_power_budget_W=(150-25)/100,qualification='NOT_ESTABLISHED')
report=dict(status='CONDITIONAL_PASSIVE_SUBNETWORK_ONLY',graph_sha256=GRAPH,domains=['L','A'],cases=rows,thermal=thermal,physical=False,production='BLOCKED',full_native_electrical_runs=0,limitations=['No LM73100 or TPS25947 model; downstream switch assumed open at t=0, source ideal 0.2ohm path and externally prescribed disconnect, not actual eFuse timing.','Two illustrative TVS chords are not vendor model or worst-case bounds; no leakage, diode capacitance, bias-dependent ceramic C, parasitic inductance, saturation beyond 2.6A, temperature or pulse SOA.','100uH/2uF/47uF/1.5ohm/10ohm nominal; 79mohm DCR max25C used, not actual component tolerance qualification.','No protected-output, reverse-current, startup, sustained fault or physical acceptance. Typical thermal resistance is not a guaranteed board thermal model.'])
(out/'RESULT211.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
