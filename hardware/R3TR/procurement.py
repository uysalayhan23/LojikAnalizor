"""BOM with sourced Turkish listings. Catalogue links are not verified stock."""
import csv
from collections import defaultdict
from local_design import design
from pathlib import Path
D='https://www.direnc.net/'
R=D+'1-4w-metal-film-direnc-kohm-serisi'
OHM=D+'1-4w-metal-film-direnc-ohm-serisi'
LIST={
 'LM393P':(D+'lm393p-komparator-entegresi-pdip-8','LM2903P',D+'lm2903p-komparator-entegresi-pdip-8','Exact variant/date and electrical limits recheck'),
 'UTC TL431G-T92-B':(D+'tl431g-t92-b-to92-voltaj-referans-entegresi','UTC TL431K-T92-B','https://www.urazelektronik.com/categories/gerilim-referansi','UTC REF/A/K; verify lot grade'),
 'BAT85':(D+'bat85-schottky-diodes-rectifiers-schottky-30v-200ma','BAT85 from another manufacturer',D+'schottky-diyotlar','Leakage and forward clamp must be qualified; no automatic substitute'),
 'onsemi 2N3906':(D+'2n3906-transistor-bjt-pnp-to-92','BC327 after pin remap',D+'bc-transistorler','Exact vendor E/B/C and saturation verify'),
 'BC547':(D+'bc-transistorler','BC337 after pin check',D+'bc-transistorler','Category listing; C/B/E, base drive verify'),
 'PC817':(D+'pc817-device-specification-for-photocoupler','PC817 same manufacturer/CTR bin',D+'optocoupler-entegreleri','Mandatory PC817; verify CTR, speed and exact bin'),
 '6N137':(D+'6n137-high-speed-10-mbits-logic-gate-optocouplers','6N137 from another manufacturer',D+'optocoupler-entegreleri','Require DIP8, 4.5–5.5V supply, 5–15mA LED; timing verify'),
 '74HCT14N':('https://arkotekelektronik.com/74hct14-74hct14n-dip-14','74HCT14N another supplier','https://www.ulutaselektronik.com/urun/74hct14n-pdip-14-logic-ic','Do not substitute HC thresholds without requalification'),
 'Pro Mini 5V 16MHz':(D+'arduino-pro-mini-5v-1','Another 5V/16MHz ATmega328P Pro Mini',D+'arduino-ana-board','Measure row spacing and pin mapping; module footprint candidate only'),
 '5.08mm terminal':(D+'2-li-2-no-klemens','5.08mm PCB 2-pin',D+'pcb-terminal','Verify mounting/pad geometry against Phoenix candidate'),
 '100nF':(D+'nf-kondansator','100nF 50V THT','https://www.ulutaselektronik.com/urun/100nf-seramik-kondansator','Select 2.5mm lead pitch or revise footprint'),
 '100uF 10V':(D+'100uf-16v-kondansator-5x11','100uF 16V THT',D+'100-uf','Select 5mm diameter/2mm pitch; polarity verify'),
 'LED green':(D+'arama?q=3mm%20yesil%20led','Green 3mm LED',D+'arama?q=led','Search link; exact stock and Vf not verified'),
 'Enable jumper default open':(D+'jumper','2.54mm shorting link',D+'konnektor','Category; default open'),
 'UART adapter regulated 5V / 5V-tolerant RX':(D+'konnektor','4-pin 2.54mm header',D+'konnektor','PCB connector only; actual 5V-tolerant adapter NOT verified'),
 'USB regulated isolated 5V':(D+'pcb-terminal','2-pin 5.08mm PCB terminal',D+'pcb-klemens','Connector only; isolated supply NOT selected'),
 'External regulated 5V':(D+'pcb-terminal','2-pin 5.08mm PCB terminal',D+'pcb-klemens','Connector only; external source NOT selected'),
 'External centre-off BBM harness':('https://www.robotistan.com/mini-toggle-anahtar-mts-103-onoffon-3p','MTS-103L','https://www.robotistan.com/mini-toggle-anahtar-mts-103l-uzun-kol-onoffon','Off centre is not proof of BBM; separate 3-pin harness and continuity test required')}
def write(path):
    groups=defaultdict(list)
    for block in design():
        for p in block:groups[p['value']].append(p)
    with Path(path).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(['value','quantity','references','footprint_candidate','Turkey_listing','alternative_candidate','alternative_listing','qualification_note'])
        for v,ps in sorted(groups.items()):
            if v in LIST:entry=LIST[v]
            else:
                assert v.endswith(('k','R','M')),v
                url=OHM if v.endswith('R') else R if v.endswith('k') else D+'14w-metal-film-direnc'
                entry=(url,'Same value 1% 0.25W axial',D+'14w-metal-film-direnc','Category only; select exact E24 value and verify pitch and stock')
            w.writerow([v,len(ps),' '.join(p['ref'] for p in ps),ps[0]['foot'],*entry])
if __name__=='__main__':write('BOM_TR.csv')
