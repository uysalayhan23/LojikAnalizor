"""Export the R19 field-only candidate from the pinned Run10 map; NOT production."""
import argparse
import csv
import hashlib
import io
import zipfile
from pathlib import Path
from collections import defaultdict

ARCHIVE_SHA = 'b1d74eff2a343d400b1f42ac32e8b3c5e7fe346c570d10a48d4b3c8824441d0e'
# R2DTR/dual_limit.py + R2DTR10/design_r10.py + R2DTR19/field_qualification.py
# Net names relative to channel; +5V_L, GND_L and SIG are logic-side exceptions.
PINS = {
    'JIN': ('IN','RET'), 'DR': ('RECT','IN'), 'RSH': ('RECT','HE'),
    'RBH': ('HB','BIAS_H_MID'), 'QHP': ('HE','HB','LED_A'),
    'QHF': ('RECT','HE','HB'), 'RSL': ('LE','RET'), 'RBL': ('RECT','BIAS_L_MID'),
    'QLP': ('LE','LB','LED_K'), 'QLF': ('RET','LE','LB'), 'DL': ('LED_A','LED_K'),
    'UO': ('LED_A','LED_K','GND_L','SIG'), 'RP': ('+5V_L','SIG'),
    'RBHX': ('BIAS_H_MID','RET'), 'RBLX': ('BIAS_L_MID','LB'),
}
BIAS = {'RBH','RBHX','RBL','RBLX'}


def write_csv(path, fields, rows):
    with path.open('x',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)


def export(archive,destination):
    archive=Path(archive);dest=Path(destination)
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=ARCHIVE_SHA:raise ValueError('Run10 archive SHA256 mismatch')
    with zipfile.ZipFile(archive) as z:
        original=list(csv.DictReader(io.StringIO(z.read('R2DTR10/PIN_MAP.csv').decode('utf-8'))))
    source={}
    refs={f'{p}{ch}' for ch in range(1,9) for p in PINS}
    for r in original:
        if r['cad_ref'] not in refs:continue
        key=(r['cad_ref'],r['cad_pin'])
        if key in source:raise ValueError('Duplicate archived pin')
        source[key]=r
    rows=[];parts={}
    for ch in range(1,9):
        for prefix,pins in PINS.items():
            ref=f'{prefix}{ch}'
            for pin,net in enumerate(pins,1):
                expected=net if net in ('+5V_L','GND_L') else f'SIG{ch}' if net=='SIG' else f'F{ch}_{net}'
                r=source.pop((ref,str(pin)))
                if r['net']!=expected:raise ValueError(f'Archived field net differs: {ref}.{pin}')
                value=r['value']
                if prefix in BIAS:
                    if value!='2.4k 1% 0.5W':raise ValueError('Unexpected archived bias value')
                    value='2.4k 1% 1W Yageo FMP100FRF52-2K4'
                part=dict(ref=ref,value=value,footprint_candidate=r['footprint'],mpn_candidate='FMP100FRF52-2K4' if prefix in BIAS else '',status='DRAFT_UNQUALIFIED')
                if ref in parts and parts[ref]!=part:raise ValueError('Inconsistent component metadata')
                parts[ref]=part
                rows.append(dict(channel=ch,ref=ref,pin=pin,net=expected,value=value,footprint_candidate=r['footprint']))
    if source or len(rows)!=288 or len(parts)!=120:raise ValueError('Unexpected field inventory')
    dest.mkdir(parents=True,exist_ok=True)
    outputs=['R19_FIELD_PIN_MAP.csv','R19_FIELD_BOM.csv','R19_FIELD_NETS.csv','README.txt']
    if any((dest/n).exists() or (dest/n).is_symlink() for n in outputs):raise FileExistsError('Choose an empty output directory')
    write_csv(dest/outputs[0],list(rows[0]),rows)
    write_csv(dest/outputs[1],list(next(iter(parts.values()))),parts.values())
    nets=defaultdict(list)
    for r in rows:nets[r['net']].append(f"{r['ref']}.{r['pin']}")
    write_csv(dest/outputs[2],['net','endpoints'],[dict(net=n,endpoints=' '.join(v)) for n,v in sorted(nets.items())])
    (dest/outputs[3]).write_text('R19 FIELD ONLY / SADECE SAHA BOLUMU — DRAFT, NO FABRICATION\n'
        '120 component references, 288 logical pins, 32 bias resistors updated to R19 1W candidate.\n'
        'Exact Run10 archive SHA256 checked; archived field pins compared with source-derived topology.\n'
        'Logic/UART/power and PCB are excluded. Footprints and exact part/lot fit not qualified.\n'
        'Do not wire or manufacture from this draft. R19 is not a selected production design.\n',encoding='utf-8')
    return len(parts),len(rows),len(nets)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('archive');parser.add_argument('destination');args=parser.parse_args();print(export(args.archive,args.destination))
