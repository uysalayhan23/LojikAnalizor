"""207 waveform review: no simulator, no physical authorization, no installation dependencies."""
import csv, hashlib, json, math, sys, zipfile
from pathlib import Path
GRAPH='87cf17f11b7733cc8f357a497d6f14ae6446539d896de3eff40a3ea139113f99'
CHANNELS=('buck','filtered','raw','final','arm_a','arm_b','pg','enable','source_a','inductor_a','snub_v')

def sha(b):return hashlib.sha256(b).hexdigest()
def finite(x):
    x=float(x)
    if not math.isfinite(x):raise ValueError('nonfinite sample')
    return x

def mapping(raw,domain):
    if sha(raw)!=GRAPH:raise ValueError('207 graph identity')
    a=json.loads(raw);by={p['ref']:p['pins'] for p in a['parts']}
    if domain not in ('L','A'):raise ValueError('domain')
    p='L_MODULE/' if domain=='L' else 'A_MODULE/A_MODULE_';core='' if domain=='L' else p
    g='GND_L' if domain=='L' else 'GND_A'
    sw=by[p+'US950'];gate=by[p+'UG207'];first=by[p+'UE906'];last=by[core+'U951'];sn=by[p+'CD203'];ind=by[p+'LE202']
    if sw['8']!=g or last['8']!=g or sn['2']!=g or last['5']!=sw['6'] or sw['5']!=ind['2'] or first['6']!=ind['1'] or gate['2']!=sw['3']:raise ValueError('boundary')
    final=by['SW9']['2'] if domain=='L' else last['6']
    if domain=='L' and by['SW9']['1']!=last['6']:raise ValueError('selector')
    return dict(domain=domain,reference=g,voltage=dict(buck=first['5'],filtered=sw['5'],raw=sw['6'],final=final,arm_a=by[p+'UG206']['1'],arm_b=sw['1'],pg=sw['3'],enable=last['1'],snub_v=sn['1']),current=dict(source_a=dict(at=p+'UE906.5',positive='into eFuse'),inductor_a=dict(at=p+'LE202.1',positive='toward filtered input')))

def evaluate(raw,meta,trace):
    pins=mapping(raw,meta['domain'])
    if meta['graph_sha256']!=GRAPH or meta['trace_sha256']!=sha(trace):raise ValueError('capture identity')
    if meta['kind'] not in ('SYNTHETIC_SELFTEST','SIMULATOR','PHYSICAL_UNVERIFIED'):raise ValueError('capture kind')
    if meta['scenario'] not in ('startup','overvoltage','collapse','stuck_enable'):raise ValueError('scenario')
    if meta['reference']!=pins['reference'] or meta['mapping']!=pins:raise ValueError('channel map')
    if meta['domain']=='L' and meta['selector']!='USB':raise ValueError('L selector must be USB')
    if not isinstance(meta.get('instrument'),str) or not meta['instrument'].strip():raise ValueError('instrument identity missing')
    err={k:finite(meta['uncertainty'][k]) for k in CHANNELS}
    if any(x<0 for x in err.values()):raise ValueError('uncertainty negative')
    bw=finite(meta['bandwidth_hz']);start=finite(meta['window_start_s']);event=finite(meta['event_s']);end=finite(meta['window_end_s']);settled=finite(meta['settled_start_s'])
    if not start<event<settled<end or bw<20e6:raise ValueError('invalid window/bandwidth; 20 MHz review floor only')
    rows=csv.DictReader(trace.decode('utf-8-sig').splitlines());expected=['t_s',*CHANNELS]
    if rows.fieldnames!=expected:raise ValueError('exact CSV header required')
    points=[]
    for row in rows:
        if None in row or any(row[k] is None for k in expected):raise ValueError('ragged row')
        p={k:finite(row[k]) for k in expected}
        if points and p['t_s']<=points[-1]['t_s']:raise ValueError('time must strictly increase')
        points.append(p)
    if len(points)<3 or points[0]['t_s']>start or points[-1]['t_s']<end:raise ValueError('incomplete trace')
    used=[p for p in points if start<=p['t_s']<=end];pre=[p for p in used if p['t_s']<event];post=[p for p in used if p['t_s']>=event];steady=[p for p in used if p['t_s']>=settled]
    if min(map(len,(pre,post,steady)))<2:raise ValueError('empty interval')
    # Include boundary-crossing gaps. No interpolation claims: samples only.
    gap=max(b['t_s']-a['t_s'] for a,b in zip(points,points[1:]) if a['t_s']<=end and b['t_s']>=start)
    if gap>0.1000001e-6:raise ValueError('sample interval exceeds 0.1 us review floor')
    def bounds(k,ps):return [min(p[k] for p in ps)-err[k],max(p[k] for p in ps)+err[k]]
    stats={k:bounds(k,used) for k in CHANNELS};checks={}
    def screen(k,lo=None,hi=None,ps=used,name=None):
        v=bounds(k,ps);checks[name or k]=dict(bounds=v,lower=lo,upper=hi,pass_screen=(lo is None or v[0]>=lo) and (hi is None or v[1]<=hi))
    screen('raw',0,5.25);screen('final',0,5.25);screen('filtered',-15,23);screen('inductor_a',-2.6,2.6)
    # 2.6A is the 25C candidate saturation screen, NOT a qualified current limit.
    # 209: qualify the named sampled stimulus; a safe-looking trace with no fault is not evidence of fault response.
    # These windows describe the existing cold-start / nominal-to-12.5V / nominal-to-zero review fixtures only.
    # They do not authenticate fault injection or bound transient peaks between samples.
    if meta['scenario']=='startup':
        screen('buck',-.1,.1,pre,'cold_source_before');screen('raw',0,.1,pre,'cold_raw_before');screen('final',0,.1,pre,'cold_final_before')
        screen('enable',hi=.4,ps=pre,name='cold_enable_before')
        screen('buck',4.85,5.145,steady,'nominal_source_after');screen('enable',3.5,5.5,steady,'settled_enable_high')
        screen('source_a',hi=.5,name='startup_source_allocation');screen('final',4.75,5.25,steady,'settled_final');screen('raw',4.75,5.25,steady,'settled_raw')
    else:
        screen('raw',4.75,5.25,pre,'pre_raw');screen('final',4.75,5.25,pre,'pre_final')
        screen('buck',4.85,5.145,pre,'nominal_source_before');screen('enable',3.5,5.5,pre,'pre_enable_high')
        if meta['scenario']=='collapse':screen('buck',-.1,.1,steady,'collapse_source_after')
        else:screen('buck',12.4,12.6,steady,'overvoltage_source_after')
        if meta['scenario']=='stuck_enable':
            # Name retained for compatibility: the specific injection is B_ARM_Q held high, NOT U951.EN forced high.
            if meta.get('fault_injection')!='B_ARM_Q_HELD_HIGH':raise ValueError('stuck_enable requires explicit B_ARM_Q_HELD_HIGH injection label')
            screen('arm_b',3.5,5.5,post,'stuck_b_arm_observed');screen('arm_a',hi=.4,ps=steady,name='independent_a_arm_reset')
    if meta['scenario']=='collapse':screen('source_a',lo=-.005,ps=post,name='reverse_source_review_5mA')
    # Any potentially high enable needs all three inputs definitely high. Ambiguous levels are NOT passes.
    violating=[p['t_s'] for p in used if p['enable']+err['enable']>=1.2 and any(p[k]-err[k]<3.5 for k in ('arm_a','arm_b','pg'))]
    checks['sequence_observed']=dict(violations=len(violating),first_s=violating[0] if violating else None,pass_screen=not violating)
    if meta['scenario'] in ('overvoltage','collapse','stuck_enable'):
        checks['settled_disable']=dict(bounds=bounds('enable',steady),pass_screen=bounds('enable',steady)[1]<=.4)
    return dict(status='SAMPLE_SCREENS_ONLY',review_revision=209,kind=meta['kind'],scenario=meta['scenario'],graph_sha256=GRAPH,trace_sha256=sha(trace),domain=meta['domain'],mapping=pins,points=len(used),max_gap_s=gap,guardbanded_extrema=stats,checks=checks,all_sample_screens=all(c['pass_screen'] for c in checks.values()),physical_acceptance='NOT_ESTABLISHED',production='BLOCKED',limitations=['Samples cannot bound inter-sample peaks. Bandwidth, uncertainty, polarity and calibration are declared, not authenticated.','0.5A, 2.6A, 5mA, 20MHz and 0.1us are review screens, not universal hardware safety guarantees.','Named source plateau and enable state are sampled screens only; fault timing, injection provenance, temperature, load, SOA, isolation, calibration, fixture and full scenario coverage are not verified.'])

def graph_file(path):
    p=Path(path)
    if p.suffix=='.zip':
        with zipfile.ZipFile(p) as z:
            if z.testzip():raise ValueError('graph ZIP CRC')
            return z.read('INTEGRATED_REVIEW_207.json')
    return p.read_bytes()

if __name__=='__main__':
    raw=graph_file(sys.argv[1])
    if sys.argv[2]=='--map':print(json.dumps(mapping(raw,sys.argv[3]),indent=2));sys.exit(0)
    meta=json.loads(Path(sys.argv[2]).read_text(encoding='utf-8'));trace=Path(sys.argv[3]).read_bytes()
    result=evaluate(raw,meta,trace);Path(sys.argv[4]).write_text(json.dumps(result,indent=2)+'\n');print(result['status'],result['all_sample_screens'])
