# Doğrulama / kalibrasyon planı
Her fiziksel test PENDING; gerçek ölçüm değerleri aşağıdaki forma yazılır. Önce akım sınırlı laboratuvar ortamı, makineye bağlı değil.

| ID | Deney | Kabul ölçütü |
|---|---|---|
| T01 | BOM, pin yönü, netlist | Tüm referanslar eşleşir |
| T02 | Enerjisiz süreklilik | Saha-lojik ve kanallar arasında istenmeyen bağlantı yok |
| T03 | Güç | Kartın 5V toleransı içinde; kaynaklar geri beslenmez |
| T04 | 32 kademe/kanal kombinasyonu | Ölçülen IF ve P hesapla uyumlu, parça sınırında değil |
| T05 | 24V 19.2/24/28.8 V | Akım, çıkış seviyesi, ısınma ve eşikler kaydedilir |
| T06 | 8 kanal aynı anda karışık gerilim | Doğru bit eşleşmesi, bağımsız dönüş |
| T07 | PNP/NPN/kuru kontak | Aktif LED → yazılım 1 |
| T08 | 10 Hz,100 Hz,500 Hz,1 kHz PWM | Referans osiloskopla periyot/duty farkını ve kaybı kaydet; tolerans test öncesi belirlenir |
| T09 | Darbe genişliği süpürme | Algılanan en kısa darbe ve gecikme dağılımı ölçülür; garantiye dönüştürülmez |
| T10 | UART | C→1032 bayt, doğru başlık; timeout/kablo kopması güvenli hata |
| T11 | LA02 GUI | TR/EN, 8 grafik, zoom/pan, A/B, CSV ve JSONL |
| T12 | Uzun kayıt | sequence, host timestamp, continuous=false ve gap uyarısı |
| T13 | Isıl test | Tüm kanallar nominal ve üst tolerans; sıcaklık/derating uygun |
| T14 | Koruma/EMC/izolasyon | Yetkili uzman ve uygun ekipman; tasarım henüz kalifiye değil |

Kalibrasyon: referans kare dalga frekansını ölç, aynı blokta ≥2 yükselen kenar seç, ölçülen periyotla referansı kıyasla. Nominal 100µs yazılım zaman tabanı; düzeltme katsayısı ancak ölçülen saat sapması ve tekrarlanabilirlik ile belirlenir. Firmware kalibrasyon parametresi henüz yok.
