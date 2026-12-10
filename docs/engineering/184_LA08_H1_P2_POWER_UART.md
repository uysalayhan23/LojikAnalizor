# 184 — LA08 H1-P2: U9, UART ve ayrı izole besleme adayı

2026-12-10 · M1.119 tabanı b16cc50d08178c08378881571774992c60324cee / d5f5fc3a4a0008499935102d8d2c1b686f6cdec8. G1 BLOCKED, G2 OPEN. Üretim/PCB/kabul yok. H1-P1 SW9 ve H0/P5 değişmedi.

## Kaynak ve somut delta
R3TR 0532f759916dd3e3727e08b9bcb8e6142222b5ae, R17 6ab2c8eedec09b084db398b5b882633ff8f575f6, R18 f84aa8bead979171ffc34b44d4d622a0a923fdc, R10 a76df5b89847db1565f013bae50ac81afbef2dc3, U9 footprint 53b30e41dbc3354b1813809840507fe4e38e7b8f: altı referansın kaynak arayüzü bağımsız çıkarıldı. 1715 bayt JSON yerel/uzak Git blob 9223b6ade2fb1dbcbc6c8618ed57639f73371974 birebir. Tam R19A DESIGN.json erişilemedi; tam netlist/fit kabulü değildir.

- U9 referans SparkFun DEV-11113: 24 pad ve 2.54 mm sıra adımı; pad 16 VCC +5V_L, 4 GND_L, 13 RAW NC, 14 ikinci GND taşıyıcı NC, 5–12 SIG1–8. Üst programlama başlığı VCC/GND/UART bypass riski; başlığı normal kullanımda erişilemez tutma tasarım önerisi, fiziksel uygulanmadı.
- J9 anahtarlı JST B4B-XH-A / XHP-4 / SXH-001T-P0.6 aday; 2.50 mm, pin netleri değişmedi. FTDI TTL-232R-5V-WE: kırmızı VCC, siyah GND, turuncu TXD, sarı RXD, kahverengi CTS# ve yeşil RTS# NC. AWG, fit ve adaptör uygunluğu açık.
- UB101 pin 2 TX_TTL_A, U901 SN74AHCT1G125DCKR pin 1 OE_N ve 3 GND_A, 2 ADAPTER_TX, 4 TX_TTL_A, 5 ADAPTER_5V; C901 100 nF, kesin footprint açık. Orijinal UB101 OE ve diğer pinler korunur. Ayrı aday; aktif tasarım değişmedi.
- Ayrı PS901 TRACO TMR 3-0511: bağımsız akım sınırlı 4.5–9 V DC, PC USB/FTDI beslemesinden değil. 5 V/600 mA, nominal girişte tam yük en çok 810 mA; pin1 VIN_RET, 2 VIN_FUSED, 3 remote açık, 5/8 NC, 6 USB_5V, 7 GND_L, 4 fiziksel yok. F901 2 A gecikmeli üretici önerisine dayalı aday; gerçek kaynak, sigorta koordinasyonu, J901, footprint açık. 1600 VDC/60 s fonksiyonel izolasyon testi güvenlik sertifikası değildir. SW9/J10/J11 mevcut netleri değişmedi.

## Hesap ve sınırlar
FTDI v2.04 pp17–18: 4.25–5.25 V VCC, 75 mA yük, suspend 2.5 mA, VOH 3.2 V min ve VOL .6 V max (6 mA). Güncel revizyon/lot/USB uyumu açık. SN74LV125A 0.7VCC: üç rail köşesinde HIGH marjı -0.125/-0.300/-0.475 V. AHCT TTL VIH 2 V/VIL .8 V ile +1.2/+0.2 V. 4.4 V @4.5 V/-50uA çıkış noktasıyla koşullu HIGH marjı en az +.725 V; bütün besleme aralığı/dinamik/partial rail garantisi değil. AHCT giriş kaçak bilgisi bütün çıkış Ioff kabulü değildir.
TMR 3-0511 üretici 2026-04-15: çıkış doğruluğu 1%, line .2%, load .5%, sıcaklık .02%/K, ripple 50 mVpp tam genlik konservatif; 70C üzeri 3.3%/K derating. 36 model köşesi -40/25/70/85C, 50/100/200 mA, 50/100/200 mohm; 4.760–5.200 V, 36/36 model hedefinde. 85C yaklaşık 303 mA. LM66100 110 mohm @5 V/200 mA yalnız duyarlılık, uygulanmadı: 2/36 hedef dışı, min 4.738 V; ters akım bloklama kredisi yok. RCB aktivasyon en çok 1 A, 2 us tipik; tek arıza kabulü değil.
Doğrudan tel/kısa devre grafiği 9 senaryo: 1 normal modelde temsil edilen bypass yok, 8 BLOCKED; yarıiletken iletim veya fiziksel koruma testi değil. J10 seçilmese bile GND_L ortak dönüşü PC'ye bağlanabilir. Kablo anahtarlaması tek başına güvenlik değil.

## Üretici kaynakları
SparkFun Arduino Pro Mini 5V/16MHz DEV-11113 pinout/schematic; FTDI TTL-232R TTL to USB Serial Converter Range datasheet v2.04 pp17–18; TI SN74LV125A, SN74AHCT1G125, LM66100 datasheets; TRACO Power TMR 3 series datasheet 2026-04-15; JST XH connector product drawings. Datasheet koşulları korunur, fiziksel MPN/lot/stok kabulü değildir.

## Hedefli kabul / tekrar üretim
hardware/H1-P2/interface_candidate.py (6903 B, Git blob fe86cf63ad884e400d72797d16ecb4ff279fb942); test_interface_candidate.py (2775 B, 4dd06141274201077a2b996ef6d29c6765ae5553); inherited_interface.json (1715 B, 9223b6ade2fb1dbcbc6c8618ed57639f73371974); INTERFACE.svg (6536 B, e36f833f26d692a497864c4eca31c4089a716b76). Yerel Python 7/7 PASS 0.003s; kabul log SHA256 71e829c0cd1ab397d7dd35f2ca088d1666c707c34200941331dc21e7db4b25a5. Delta/bozuk arayüz reddi/24 pin/UART/rail/graph/çıktı. python -B -m unittest -v test_interface_candidate ; python -B interface_candidate.py inherited_interface.json NEW_OUTPUT_DIR. Dört çıktı yeniden üretilebilir. SVG işlevsel bağlantı taslağı, native KiCad değil.

G0 PARTIAL; G1 BLOCKED; G2/G3 OPEN; G4/G7 BLOCKED; G5 PARTIAL; G6 NOT_EXECUTED. Windows/COM/fiziksel NOT_RUN, Tk timeout OPEN; R10–R14/tam Run10 PERSISTENCE_OPEN, 21 Aralık 2026 süre ve R34 özgün ZIP engeli korunur. Native KiCad/ngspice yok; gerçek ölçüm, adaptör yük/suspend, kısmi rail/ters akım, bağımsız inhibit, DR-short/CTR/SOA, fit ve bütünleşik tasarım açık. H1-P3 bunlara somut ilerleme; H1-P1/P2 tekrarı ve P6 yok. WORK/Codex/Actions/Library/PCB/üretim/diğer proje/otomasyon yasak. Kullanıcıdan teknik işlem istenmez.
