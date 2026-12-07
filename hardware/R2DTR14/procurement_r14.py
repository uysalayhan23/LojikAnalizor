"""BOM extension: catalog evidence only, never a stock or fit approval."""
import csv
from collections import defaultdict
from service_isolation import design
from procurement import LIST,D,R,OHM
NEW={
'RX link default open':(D+'pin-header','2-pin removable shunt, physical open at shipment',D+'konnektorler','Exact shunt contact and retention not verified'),
'CD74HC123E':('https://www.direnc.net/74hc123-hcuh-series-dual-monostable-multivibrator-pdip16-en','74HCT123 DIP16 only after requalification','https://www.deltaset.com/urun/74hct123-dip-16-deltaset-elektronik','TI HC family listed; exact E suffix/stock/threshold/timing check'),
'220nF 10% film':(D+'nf-kondansator','220nF THT film 10%','https://www.fevaris.com/kategori/kondansator','Exact film dielectric, pitch, tolerance and stock open'),
'1uF 63V film':('https://www.direnc.net/1uf-63v-polyster','1uF 63V THT film 10%','https://www.fevaris.com/urun/1uf-63v-polyester-kondansator','Exact tolerance, lead spacing and stock open'),
'10k 3296W trim':(D+'10k-trimpot-3296','10k multiturn THT, same pin geometry',D+'trimpot','Exact 3296W variant, drift, stock and fit pending'),
'5k 3296W trim':(D+'5k-trimpot-3296','5k multiturn THT, same pin geometry',D+'trimpot','Exact 3296W variant, drift, stock and fit pending'),
'2.4k 1% 0.5W':('https://www.elektronikport.com/urun/2-4k-1-2w-askeri-tip-metalfilm-direnc-7284','2.4k 1% axial 0.5W or higher','https://www.sineparelektronik.com/urun/2w-direnc-24k','Local value/power listed; exact 1% grade, stock, derating and fit not verified'),
'2N5401YBU':(D+'2n5401-transistor-bjt-pnp-to-92','2N5401 exact E/B/C vendor variant',D+'2n-transistorler','Family locally listed; exact onsemi YBU stock not verified'),
'2N5551BU':(D+'2n5551-npn-general-purpose-amplifier-180v-06a-100mhz-en','2N5551 exact E/B/C vendor variant',D+'2n-transistorler','Family locally listed; exact onsemi BU stock not verified'),
'2N3906':(D+'2n3906-transistor-bjt-pnp-to-92','2N3906 exact pin-compatible variant',D+'2n-transistorler','Exact vendor pin and low-current gain open'),
'2N3904':(D+'2n3904-transistor-bjt-npn-to-92','2N3904 exact pin-compatible variant',D+'2n-transistorler','Exact vendor pin and low-current gain open'),
'1N5819':(D+'1n5819-1a-40v-schottky-rectifier-mic','1N5819 same rating and package',D+'schottky-diyotlar','Reverse leakage and surge open'),
'1N4148':(D+'genel-amacli-diyotlar','1N4148 THT DO35',D+'genel-amacli-diyotlar','Category; exact part and package open'),
'91R 1% 0.25W':(OHM,'91 ohm 1% axial 0.25W or higher',D+'14w-metal-film-direnc','Category; exact value/lead pitch and stock open'),
'4.7k 1% 0.5W':(D+'direnc','4.7k 1% axial 0.5W or higher',D+'direnc','Category; 0.25W not approved as substitute, exact dimensions and stock open')}
def write(path):
    groups=defaultdict(list)
    for b in design():
        for p in b:groups[p['value']].append(p)
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['value','quantity','references','footprint_candidate','Turkey_listing','alternative_candidate','alternative_listing','qualification_note'])
        for v,ps in sorted(groups.items()):
            entry=NEW.get(v) or LIST.get(v) or (OHM if v.endswith('R') else R,'Same value 1% axial 0.25W or higher',D+'14w-metal-film-direnc','Category; exact value and stock open')
            w.writerow([v,len(ps),' '.join(p['ref'] for p in ps),ps[0]['foot'],*entry])
if __name__=='__main__':write('BOM_TR.csv')
