"""New load/CTR screen from historical actual Run10 split normal raw results; no rerun."""
import hashlib,io,json,sys,zipfile,math
from pathlib import Path
RUN10='b1d74eff2a343d400b1f42ac32e8b3c5e7fe346c570d10a48d4b3c8824441d0e'

def evaluate(path):
    data=Path(path).read_bytes()
    if hashlib.sha256(data).hexdigest()!=RUN10:raise ValueError('wrong Run10 evidence')
    grids=[]
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for temp in (-20,25,85):
            name=f'spice_split/normal_{temp}_forward/sweep.tsv'
            lines=z.read(name).decode().splitlines()
            if lines[0].split()!=['v-sweep','input_v','input_ma','led_ma','rect_v','high_em_v','high_base_v','led_a_v','led_k_v','low_em_v','low_base_v']:raise ValueError('wrong columns')
            rows=[list(map(float,l.split())) for l in lines[1:] if l.strip()]
            if len(rows)!=961:raise ValueError('wrong grid count')
            for i,r in enumerate(rows):
                if len(r)!=11 or not all(map(math.isfinite,r)) or abs(r[1]-i*.03)>1e-6:raise ValueError('wrong grid')
                grids.append((temp,r))
    result=[];sink=5.25*.7/(4700*.99)*1000
    for nominal,lo,hi in [(3.3,2.97,3.63),(5,4.5,5.5),(12,10.8,13.2),(24,19.2,28.8)]:
        subset=[(t,r) for t,r in grids if lo-1e-6<=r[1]<=hi+1e-6]
        t,r=min(subset,key=lambda x:x[1][3]);i=r[3]
        result.append(dict(nominal_V=nominal,range_V=[lo,hi],grid_points=len(subset),min_LED_mA=i,min_at_V=r[1],min_at_temp_C=t,required_effective_ctr_percent=100*sink/i,max_input_mA=max(x[1][2] for x in subset),max_source_W=max(x[1][1]*x[1][2]/1000 for x in subset),max_eight_channels_source_W=8*max(x[1][1]*x[1][2]/1000 for x in subset)))
    return dict(scope='historical generic SPICE grid samples only; source power not junction temperature; no guaranteed minimum IF or CTR',raw_points=len(grids),results=result,physical_acceptance=False)
if __name__=='__main__':print(json.dumps(evaluate(sys.argv[1]),indent=2))
