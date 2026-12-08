# Donanım revizyon dosyası — üretim adayı DEĞİL
Bu belge farklı revizyonların birbirine karıştırılmasını önleyen mühendislik teslim haritası ve güncel saha bağlantı atlasıdır. Canlı kaynak tabanı 9f75bf3ae90940530fb028f3556248d008c4345e. Seçilmiş nihai donanım yok. G1 BLOCKED, G2/G3 OPEN, G4/G7 BLOCKED.

## Revizyonların ayrımı
| Revizyon | Gerçek kaynak/kanıt | Durum |
|---|---|---|
| R0 | [Tam şema SVG](../../hardware/schematics/01_TAM_DEVRE_SEMASI.svg), [KiCad](../../hardware/kicad/LA04_HW_R0.sch), [BOM](../../hardware/05_BOM.csv), [pin tablosu](../engineering/03_BAGLANTI_VE_PIN_TABLOSU.md) | Tarihsel seçilebilir dirençli prototip; güncel koruma değil |
| R1/R2 | [R1 şema](../../hardware/R1/kicad/R1.sch), [R2 şema](../../hardware/R2/kicad/R2.sch), [R2 fiziksel harita](../../hardware/R2/physical/PHYSICAL_PAD_MAP.csv) | Tarihsel, footprint gerçek uyumu açık |
| R6 | Run10 özgün ZIP içi mount/R2-R6-mount-DRAFT.kicad_pcb, 503729 bayt, SHA256 cf001ae9d16a8241bbda2ca6eeef574a10b4c5ead7ff33e234d540a49548dbb5 (bu tur gerçek arşivden okundu) | 80 ref/216 pad/158×108 mm tarihsel kart. Eski DRC0/0/0 yeni karta uygulanamaz |
| R14 | [Manuel optik servis adayı](../../hardware/R2DTR14/service_isolation.py) | 157 ref; otomatik koruma değil |
| R18 | [Aktif idle assist](../../hardware/R2DTR18/idle_guard.py), [karar](../engineering/59_LA08_R18_IDLE_DECISION.md) | 224 ref, logic karşılaştırma adayı; G1 üretim seçimi BLOCKED |
| R19 | [1W saha bias adayı](../../hardware/R2DTR19/field_qualification.py), [hesaplar](../engineering/60_LA08_R19_FIELD_QUALIFICATION.md) | 224 ref/605 pin/156 net, 32 değer değişikliği, fiziksel kabul yok |
| R20 | [BAV21 ayrı deney](../../hardware/R2DTR20/fault_gate.py) | 4.5V worst headroom FAIL; R19 ile birleştirilmez |
| R21 | [Nicel saha modeli](../../hardware/R2DTR21/quantitative.py), [kanıt](../engineering/62_LA08_R21_QUANTITATIVE_WAVEFORM.md) | İki adayın hesabı; yeni fiziksel devre değil |

## R19 saha bölümü: her kanalın 15 parçası, 36 pini
F{n}_ ön eki her kanalın bağımsız saha alanıdır. Aşağıdaki pinler mantıksal aday pinleridir, fiziksel MPN pin/footprint ve fit yeniden doğrulanmalıdır. E/B/C sırası modelin kendi tanımıdır.
| Referans (n=1..8) | Değer | Pin 1 | Pin 2 | Pin 3 | Pin 4 |
|---|---|---|---|---|---|
| JINn | 5.08mm terminal | IN | RET | — | — |
| DRn | 1N5819 | RECT (K) | IN (A) | — | — |
| RSHn | 91R 1% .25W | RECT | HE | — | — |
| RBHn | 2.4k 1% 1W aday | HB | BIAS_H_MID | — | — |
| QHPn | 2N5401YBU | HE | HB | LED_A | — |
| QHFn | 2N3906 | RECT | HE | HB | — |
| RSLn | 91R 1% .25W | LE | RET | — | — |
| RBLn | 2.4k 1% 1W aday | RECT | BIAS_L_MID | — | — |
| QLPn | 2N5551BU | LE | LB | LED_K | — |
| QLFn | 2N3904 | RET | LE | LB | — |
| DLn | 1N4148 | LED_A (K) | LED_K (A) | — | — |
| UOn | PC817 | LED_A | LED_K | GND_L (ortak lojik) | SIGn |
| RPn | 4.7k | +5V_L | SIGn | — | — |
| RBHXn | 2.4k 1% 1W aday | BIAS_H_MID | RET | — | — |
| RBLXn | 2.4k 1% 1W aday | BIAS_L_MID | LB | — | — |

Gerçek [export_field_delivery.py](../../hardware/R2DTR19/export_field_delivery.py) Run10 sabit SHA256 arşivinin R2DTR10/PIN_MAP.csv girişini okur, 8×36 mantıksal pini yukarıdaki kaynak türetimiyle karşılaştırır, yalnız 32 bias referansını R19 değeri Yageo FMP100FRF52-2K4 ile günceller. Bu tur 120 ref/288 pin/98 farklı net adı elde edildi. Her kanal saha dönüşü ayrı; GND_L ve +5V_L lojik ortaktır. SIG1–8 netlerinin MCU uçları saha-only CSV'de bulunmaz. Bu tam R19 şeması veya tam BOM değildir.
U9 aday mantıksal pad eşlemesi: SIG1..8 -> pad5..12 / D2..D9, bit0..7; pad1 MCU_TX/D1, pad2 MCU_RX/D0, pad4 GND_L, pad16 +5V_L. UART aday bağlantısı: J9.1 ADAPTER_5V, .2 GND_A, .3 EXT_ADAPTER_TX, .4 EXT_ADAPTER_RX; JTX101/JRX101 default open upstream links; J11 USB_5V/GND_L, J10 EXT_5V/GND_L, SW9.1 USB_5V .2 +5V_L .3 EXT_5V. R0/R2 J9 5-pin veya DTR açıklaması R19 için kullanılmaz. Gerçek UART ve besleme montajı G1 kapısı nedeniyle onaylı değil.

## Hesap sınırları
R19 koşullu modelde normal direnç gücü üst .087938931 W, tek kısa .351755725 W; pass transistor üst .273198801 W ve 3/288 mühendislik %80 termal sınır aşımı. Gerçek SOA, sıcaklık, reverse leakage, CTR, BBM, 3.3V headroom açık; 0/288 gerçek saha kaydı. R21 generic nominal28.8V R19 IF7.615688mA, source18.913468mA; reverse DR short model sınır dışı. Bu sayılar fiziksel ölçüm değil; 5–24V dahi onaylı çalışma aralığı değildir. R20 ayrı aday. 3.3V FAIL korunur.

## Bir sonraki gerçek donanım teslimi
R19 adayının gerçek Python/Node tam tasarım zincirinden kalan 104 lojik/UART/besleme referansını çıkarıp 224ref/605pin/156net ile saha verisini birleştir. Kesin MPN/footprint/pin kaynakları ve eksik alanları ayrı işaretle. Düzenlenebilir standart KiCad çok sayfalı şemayı aynı kaynak modelinden hazırla, taslak olarak üretimden ayır; açık G1/G2 fiziksel kanıtları ve G3 ERC kapanışları korunur. KiCad CLI yoksa fiziksel/araç kabulü NOT_RUN, eski DRC kullanılmaz. PCB/Gerber yalnız G1–G3 açıldığında; mekanik aynı kart boyutlarına bağlanır. [Teslim standardı](00_TESLIM_KOSULLARI.md) bütün ürün için bağlayıcı.
