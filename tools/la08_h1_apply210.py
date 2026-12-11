"""210: two TVS rating corrections only; not a transient simulation or release."""
import copy, hashlib, json, sys, zipfile
from pathlib import Path
BASE='87cf17f11b7733cc8f357a497d6f14ae6446539d896de3eff40a3ea139113f99'
def sha(b): return hashlib.sha256(b).hexdigest()
def patch(raw):
    if sha(raw)!=BASE: raise ValueError('207 identity')
    a=json.loads(raw); prior=copy.deepcopy(a); by={p['ref']:p for p in a['parts']}
    if len(by)!=643 or a['physical'] or a['production']!='BLOCKED': raise ValueError('baseline status')
    changes=[]
    for r,vin,g,sw in [('L_MODULE/DT205','OV5_BETWEEN','GND_L','L_MODULE/US950'),('A_MODULE/A_MODULE_DT205','A_MODULE_OV5_BETWEEN','GND_A','A_MODULE/A_MODULE_US950')]:
        p=by[r]; s=by[sw]
        if p['mpn_candidate']!='SMBJ13CA' or p['pins']!={'1':vin,'2':g} or s['value']!='LM73100RPWR' or s['pins']['5']!=vin or s['pins']['8']!=g: raise ValueError('exact protection boundary')
        old=copy.deepcopy(p)
        p.update(value='7V bidirectional TVS; 12V max at specified 50A 10/1000us 25C pulse; continuous-fault/thermal/overshoot OPEN',mpn_candidate='SMBJ7.0CA')
        changes.append(dict(ref=r,before=old,after=copy.deepcopy(p)))
    oldby={p['ref']:p for p in prior['parts']}
    if set(oldby)!=set(by) or any(oldby[r]['pins']!=by[r]['pins'] for r in by) or {r for r in by if oldby[r]!=by[r]}!={c['ref'] for c in changes}: raise ValueError('delta scope')
    # Compare catalog points at their DIFFERENT stated pulse currents, not equal test conditions.
    # LM73100 SNOSDC0A table 6.1, -40..125 C: VIN >= max(-15,VOUT-21).
    points=[]
    for name,vr,vc,ipp in [('SMBJ13CA',13,21.5,28),('SMBJ7.0CA',7,12,50)]:
        for vout in (0,5.25):
            limit=max(-15,vout-21)
            points.append(dict(mpn=name,temperature_C=25,pulse='10/1000us',catalog_current_A=ipp,standoff_V=vr,clamp_magnitude_V=vc,assumed_VOUT_V=vout,LM73100_min_VIN_V=limit,negative_clamp_endpoint_V=-vc,negative_endpoint_margin_V=round(-vc-limit,6),rated_endpoint_screen=(-vc>=limit),nominal_standoff_margin_V=round(vr-5.145,6)))
    a['status']='TVS_RATING_CORRECTION_CANDIDATE_G1_BLOCKED_G2_OPEN'
    a['delta210']=dict(modified=changes,added=[],removed=[])
    a['checks210']=dict(refs=643,pins=sum(len(p['pins']) for p in by.values()),nets=len({n for p in by.values() for n in p['pins'].values() if n is not None}),nc=sum(n is None for p in by.values() for n in p['pins'].values()),prior_refs_preserved=643,prior_refs_unchanged=641,all_pin_connections_unchanged=True,domain_partition_unchanged=True,catalog_points=points,physical=False,electrical_transient='NOT_RUN')
    a['limits'].append('210 replaces DT205 in each domain only. Rated clamp point comparison is not a pulse or board simulation, uses different rated currents at 25C. A lower standoff TVS may conduct sustained 12.5V faults; upstream interruption, pulse SOA, leakage, tolerance, temperature, overshoot and failure mode MUST be qualified. 207 and 209 remain separate hash-bound historical evidence; 209 reader is not rebound to 210. No physical or production acceptance.')
    return a
if __name__=='__main__':
    src=Path(sys.argv[1]); out=Path(sys.argv[2]); raw=src.read_bytes()
    if src.suffix=='.zip':
        with zipfile.ZipFile(src) as z:
            if z.testzip(): raise ValueError('CRC')
            raw=z.read('INTEGRATED_REVIEW_207.json')
    a=patch(raw); out.write_text(json.dumps(a,indent=2)+'\n'); print(sha(out.read_bytes()),out.stat().st_size); print(json.dumps(a['checks210'],indent=2))
