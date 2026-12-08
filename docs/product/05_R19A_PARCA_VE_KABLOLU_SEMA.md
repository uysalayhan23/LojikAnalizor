# R19A — ÜRÜN04 parça ve kablolu şema taslağı
Üretim onayı YOK. ÜRÜN03 R19A modeli değişmedi:224ref/605pin/156net,16 adet100R sense,2 LM2903BIDR. R19/R20 ayrı. Ürün Standardı V1.0 bağlayıcı.

## Parça ve fiziksel uygunluk
114 önceki açık referansa listelenen aday MPN bağlandı;108 önceki aday aynen,2 açık (U9 Pro Mini ve SW9 external center-off BBM harness). 222/224 aday,48 BOM grubu. PARTS.csv eski kaynak kanıtı; yeni BOM_BY_REF.csv her referansın üretici/MPN/kaynak URL/pin adı/footprint adayını ve fit_review OPEN durumunu taşır. Aday kodlar stok/lot/üretim onayı değildir. Önceki108 aday bu tur yeniden yeterlilik değerlendirmesinden geçirilmedi.
Phoenix1715721 5.08mm terminal; Samtec TSW-104-07-G-S ve TSW-102-07-G-S yalnız konnektör (adaptör/shunt/besleme seçilmedi); Yageo MFR-25FBF52 serisi; Vishay Dale CMF55 hassas %0.1; KEMET C315C104K5R5TA X7R ve C315C102J5G5TA C0G 2.54mm (model 2.50mm ile fiziksel uyum açık); Panasonic EEUFR1A101 100uF10V,5x11mm pitch2mm, ESR/inrush açık; Vishay 1N5819-E3/54 DO41,1N4148-TAP DO35, BAT85S-TR DO35 adayları. Model footprint dizileri değiştirilmedi. Üretici pin/kılıf çizimleri, gerçek Pro Mini ve SW9 BBM, tüm land pattern/termal/tedarik yeterliliği açık. Kaynak URL'ler product04.py ve BOM'da.

## Kablolu şema
13 SVG ve PDF: 8 geleneksel saha şeması + POWER/UART_A/B/GUARD_A/B kablolu net-hattı inceleme çizimleri. Son beş geleneksel fonksiyonel çizim değildir. Kaynak 605 pin; üretici iç geometrik kontrolü: her pin yalnız kendi netine temas, aynı yerel net bağlantılı, farklı net kollinear çakışma ve belirsiz dot yok. Native KiCad ERC/netlist karşılaştırması değildir. Önceki 14 sayfa net etiketli native KiCad korunur, değiştirilmedi. Yeni SVG/PDF native KiCad export değildir.

## G1/G2
TLV1702AIDGKR (TI, VSSOP8, 2.2–36V, -40..125°C) ayrı uygulanmamış alternatif, iki UW referansına aynı işlevsel pin eşlemesi, ayrı DELTA. https://www.ti.com/lit/ds/symlink/tlv1702.pdf offset ±5.5mV,bias ±20nA,8192 koşullu köşe: low4.5551306686..4.6951409717V,high5.2933685949..5.4569589654V. 4.5V sink/saturation ve dinamik davranış açık; eski LM2903BIDR devrede kalır. R19A model/BOM'a TLV uygulanmaz.
PC817 koşullu sink1.016260mA (5.5V, VOL=.8V,Rmin4624.8ohm), IF4.92602356mA ile efektif CTR20.630436%; gerçek IF, CTR, doyum ve hız garanti edilmez. 1N5819 40V nominal ters gerilimde katalog 25°C 1mA,100°C 10mA üst kaçak; 28.8V için ölçüm/garanti değil, sıcak reverse açık. https://www.vishay.com/docs/88525/1n5817.pdf . BAT85S-TR aday https://www.vishay.com/docs/85513/bat85s.pdf , sıcak kaçak ve dinamik tekrar yeterlilik açık. 3.3V FAIL korunur. G1/G2 kapanmadı.

## Yeniden üretim
Önceki ÜRÜN03 çıktı dizini (DESIGN.json,PARTS.csv,NETLIST.csv SHA256 sabit) ile:
```sh
python hardware/R2DTR19A/product04.py urun03_dizin yeni_bos_dizin
```
Python3.13.5,CairoSVG2.8.2,pypdf5.9.0. Paket eski girdileri ve yeni üretim betiğini içerir. G0 PARTIAL,G1 BLOCKED,G2 OPEN,G3 native ERC NOT_RUN,G4/G7 BLOCKED. Kullanıcı cihazına kurulum yok. PCB/Gerber/fabrikasyon yok. [118 devir](../engineering/118_LA08_URUN04_R19A_KABLOLU.md).
