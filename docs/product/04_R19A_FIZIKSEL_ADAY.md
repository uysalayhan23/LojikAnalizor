# R19A — fiziksel yeterlilik adayı / ÜRÜN03 DRAFT
Üretim onayı yok. R19 (ÜRÜN02) ve R20 deneyleri ayrı ve değişmeden kalır. Yeni aday yalnız R19A. Kullanıcı THT ağırlığı hedefi korunur; iki SOIC-8 karşılaştırıcı koşullu istisna adayıdır, nihai satın alma veya PCB kararı değildir.

## Gerçek değişiklikler
- UW101/102: TI LM393AP 0..70 °C, proje -20..85 °C kapsamını karşılamıyor. LM2903BIDR -40..125 °C SOIC D, aynı 8 pin fonksiyonu. SOIC-8_3.9x4.9mm_P1.27mm footprint adayı; fiziksel land-pattern ve gerçek tedarik OPEN (TI sayfası stok yok gösteriyordu). Offset ±4mV garantisi 5..36V; 4.5V davranışı bu garantiyle kapanmaz. Kaynak https://www.ti.com/lit/ds/symlink/lm393.pdf SLCS005AH pp3,4,7; https://www.ti.com/product/LM2903B/part-details/LM2903BIDR.
- RSH/RSL 1..8: 91R→100R 1% 0.25W, Yageo MFR-25FBF52-100R aday. Aynı 288 koşullu güç köşesi, TCR 100ppm/K varsayımıyla hem eski hem yeni değer: eski0.2748646475 W/4 %80 sınır aşımı; yeni0.2517073171 W/0 aşım. Koşullu düşük LED akımı 5.4127416→4.9260236 mA. Bu değer garantili minimum değildir; açık CTR/başlangıç/dinamik/SOA/ısıl birleşim/ters kaçak. 3.3V önceki FAIL korunur. Kaynak https://www.digikey.com/en/products/detail/yageo/MFR-25FBF52-100R/12795 ve model.
- BC547B eski order code sonlandırılmış; BC547BBU aday (6 referans), C/B/E pin sırası; 2N3904BU, 2N3906G, 2N5401YBU E/B/C sırası. onsemi veri sayfaları: https://www.onsemi.com/pdf/datasheet/bc550-d.pdf pp1,4; https://www.onsemi.com/pdf/datasheet/2n3904-d.pdf pp1,6; https://www.onsemi.com/pdf/datasheet/2n3906-d.pdf pp1,3; https://www.onsemi.com/pdf/datasheet/2n5401-d.pdf p2 PDF. 2N3906BU aile pin çizimi, kesin suffix ayrıca açık. 2N5551BU aile verisi ve order listing, lot fiziksel açık. PC817X2NSZ9F exact aday dağıtıcı listesi, PC817X aile pin çizimi; CTR ve fit açık. Diğer ürün kaynakları PARTS.csv içinde.
- DS1233-5+ TO92 1GND/2RST/3VCC; reset 250/350/450ms min/typ/max, sabit 250ms hazır garantisi değil. https://www.analog.com/media/en/technical-documentation/data-sheets/DS1233.pdf pp1,5,6. Önceki soyut olay modeli fiziksel zaman kabulü değildir.
- Yeni koşullu pencere hesapları 8192 köşe, low 4.558755..4.691505V, high 5.297532..5.452782V. Offset/bias ve ref tolerans varsayımları; 5V altı ve dinamik koruma doğrulanmadı.

## Teslim
224 referans/605 pin/156 net; 18 değer/kılıf değişimi, net listesi R19 byte eşit. 108 aday MPN,116 açık. 48 BOM grubu. 40 BJT ve8 PC817 özel geleneksel net etiketli sembol, diğer IC blokları üretici pin adlarıyla; tam kablolu devre çizimi değil. 14 sayfa KiCad ve bağımsız vektör PDF, native plot/ERC NOT_RUN. Tüm fiziksel fit ve kesin stok/lot onayı açık. PCB, Gerber, kutu üretilmedi. G1 BLOCKED/G2 OPEN/G3 NOT_RUN/G4/G7 BLOCKED. Fiziksel test veya üretim onayı yok.

Yeniden üretim depo kökünden:
```sh
python hardware/R2DTR19A/product03.py yeni-dizin
python hardware/R2DTR19A/export_review.py yeni-dizin
```
Python3.13.5, Node22.16.0, ReportLab. Kaynak zinciri eski hashlerle sabit. Ürün standardı V1.0 bağlayıcı, kullanıcı cihazına kurulum yok. [117 devir](../engineering/117_LA08_URUN03_R19A.md).
