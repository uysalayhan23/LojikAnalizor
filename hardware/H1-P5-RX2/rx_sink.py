"""H1-P5-RX2 review-only target-powered open-drain RX stage, not for manufacture."""
import copy, csv, importlib.util, json, math, sys
from itertools import product
from pathlib import Path

PIN='0cc4303d58ff14c7a649310da27a2efbc911911d'


def load_base(path):
    import hashlib
    path=Path(path).resolve(); raw=path.read_bytes()
    if hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=PIN:
        raise ValueError('P5 source identity mismatch')
    spec=importlib.util.spec_from_file_location('p5_original',path)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod


def design(mod,full=None):
    """Refine only the separate RX candidate. Preserve P5 source and all other circuits."""
    d=copy.deepcopy(mod.rx_delta(mod.rx_extract()) if full is None else mod.verify_full(full))
    by={p['ref']:p for p in d['add']}
    if len(by)!=len(d['add']) or len(d['edits'])!=2:raise ValueError('unexpected RX candidate')
    for n,t,v,g,rx,vio,r in [(101,'A','ADAPTER_5V','GND_A','ADAPTER_RX','RX_VIO_A',4700),(102,'B','+5V_L','GND_L','MCU_RX','+5V_L',2200)]:
        src=f'RX_INHIBIT5_{t}';sink=f'RX_SINK5_{t}'
        old={'ref':f'RISO{n}','pin':'1','old_net':f'RX_BUF_{t}','new_net':src}
        if old not in d['edits'] or by[f'U99{n}']['pins']!={'1':v,'2':g,'3':f'RX_BUF_{t}','4':src,'5':v,'6':f'RX_OK5_{t}'}:raise ValueError('unexpected P5 gate')
        d['edits'][d['edits'].index(old)]=dict(old,new_net=sink)
        add=[mod.part(f'U97{n}','SN74LVC1G07DBVR',{1:None,2:src,3:g,4:sink,5:vio}),mod.pair(f'RP97{n}',f'{r}R 1% candidate',vio,rx),mod.pair(f'CP97{n}','100nF ceramic',vio,g)]
        if any(p['ref'] in by for p in add):raise ValueError('duplicate candidate')
        d['add']+=add
    # Separate target-supplied port; NOT connected to J9 supply or a new power source.
    d['add'].append(mod.pair('J906','2-pin receiver VIO/GND; adapter-specific keyed harness OPEN','RX_VIO_A','GND_A'))
    d['truth']=[dict(ready=r,data=a,open_drain='Z' if (not r or a) else 'LOW') for r,a in product((0,1),repeat=2)]
    d['faults'].update({'destination_off':'Ioff test point only; no intentional driven HIGH or local-rail pull-up on A','destination_partial_rail':'UNKNOWN','A VIO missing':'BLOCKED','receiver internal independent supply':'BLOCKED until VIO tracks receiver','output short low':'BLOCKED','pullup short':'BLOCKED','pullup open':'UNKNOWN','A VIO miswire':'BLOCKED'})
    d['physical']=False
    return d


def screen():
    """Lumped conditional R/C screen. 0.55 V VOL at 4.5V/32mA used as assumed envelope at smaller loads; 100uA leakage not guaranteed."""
    rows=[]
    for t,r,rails in [('A',4700,(3.0,3.6,4.75,5.25)),('B',2200,(4.75,5.25))]:
        # B retains existing RIMCU=10k 1%; evaluate its independent tolerance.
        for v,rp,rs,c,il,existing in product(rails,(r*.99,r*1.01),(217.8,222.2),(50e-12,500e-12),(0,100e-6),(9900,10100) if t=='B' else (None,)):
            re=rp if existing is None else 1/(1/rp+1/existing)
            low=.55+(v-.55)*rs/(re+rs)+il*rs
            high=v-il*(re+rs) # deliberately conservative leakage drop
            vih=2.0 if t=='A' else .7*v;vil=.8 if t=='A' else .3*v
            rise=-re*c*math.log((high-vih)/(high-low))*1e6 if high>vih>low else None
            sink=(v/re+il)*1000
            rows.append(dict(domain=t,VIO=v,R_pull_effective_ohm=re,RISO_ohm=rs,C_pF=c*1e12,leak_uA=il*1e6,low_V=low,high_V=high,VIL_assumed=vil,VIH_assumed=vih,rise_us=rise,sink_mA=sink,conditional=(low<=vil and high>=vih and rise is not None and rise<.5*1e6/115200)))
    return dict(rows=rows,bit_us=1e6/115200,physical=False,scope='Not measured. A thresholds .8/2.0 V and B .3/.7 VIO are allocations. A receiver VIO must be accessible and track its input rail. R/C excludes all upstream propagation and receiver sampling. Powered leakage and partial VCC not specified by Ioff.',ioff_catalog_uA=10,ioff_condition='VCC=0, VI or VO=5.5V only')


def generate(base,out,full=None):
    m=load_base(base);out=Path(out);out.mkdir()
    model=None if full is None else json.loads(Path(full).read_text())
    d=design(m,model);s=screen()
    (out/'RX_DELTA.json').write_text(json.dumps(d,indent=2)+'\n')
    (out/'RX_CALCULATIONS.json').write_text(json.dumps(s,indent=2)+'\n')
    with (out/'RX_PIN_MAP.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['ref','value','pin','net']);w.writerows((p['ref'],p['value'],k,v) for p in d['add'] for k,v in p['pins'].items())
    return d,s

if __name__=='__main__':generate(*sys.argv[1:])
