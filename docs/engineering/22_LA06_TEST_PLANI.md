# LA06 test ve kabul
## Gerçek yapılan
Node v22.16.0: node hardware/R1/audit.mjs yerel model kaynakları ile 1024 köşe, 48 nominal sense, 2 LED assertion PASS. model.mjs blob 30dfdda0f4f3c58724481b7bae039a4a499c2e24; audit.mjs blob b7e4da5c5dc1e8574c743c5fc7cb1b9092a1a195. Yerel-uzak iki kaynak SHA eşit. GitHub adayında 570 net endpoint, 570 CAD pin eşlemesi, 0 missing, 0 extra, 570 tekil CAD pin, 224 sembol, 141 net/NC. Bu yapısal kontrol; ERC değil. R1 SVG net etiketli pin çizimi, 8 grup; KiCad gerçek açılma/render yok.
Yerel ayrı PDF: LA06-R1-Engineering.pdf, 3 A3 yatay sayfa, 11501 bayt, SHA256 e0de9e803e43bb269e85485943d31181366c369c4b9cd0908f67068cc8239a86; 3 PNG görsel inceleme. Ayrı sohbet dosyası; bu commit'e PDF binary dahil edilmedi.
## Açık fiziksel kabul
| ID | Deney | Durum |
|---|---|---|
| R1-01 | 8 saha kaynağı bağımsızlığı, güç sekansı, akım sınırı | PENDING |
| R1-02 | 8 x 4 kademe nominal ve toleranslı giriş, VIL/VIH, histerezis | PENDING |
| R1-03 | Yanlış kademe 24/28.8V, kaynak akımı ve LED akımı | PENDING |
| R1-04 | 0V, açık giriş, güç kapalıyken giriş, ters polarite | PENDING |
| R1-05 | TVS DNP ve takılı ayrı 24V transient/ESD, enerji/overshoot | PENDING |
| R1-06 | I2C/push-pull kaynak yükü, bias, kapasite, opto gecikmesi | PENDING |
| R1-07 | Isıl, 8 kanal aynı anda, bağımsız dönüş | PENDING |
| R1-08 | KiCad import, gerçek sembol ve pad eşleme, ERC, PCB DRC | PENDING |
| R1-09 | AVR compile ve fiziksel COM/Windows | PENDING |
| R1-10 | LA01–05 tam taze regresyon | PENDING |
Mevcut ortamda avr-g++, arduino-cli, kicad-cli, ngspice yok; GitHub DNS başarısız. Önceki 43 Python, 10 native model, 20 LA05 testleri tarihsel; bu tur koşulmadı. Donanım doğrulaması yapılmadı. Üretim/gerber yok.
