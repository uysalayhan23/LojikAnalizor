## Güncel ürün teslim merkezi
[Bağlayıcı teslim koşulları](docs/product/00_TESLIM_KOSULLARI.md) · [Güncel LA05 TR/EN kullanım kılavuzu](docs/product/01_LA05_KULLANIM_TR_EN.md) · [Donanım revizyon ve saha bağlantı dosyası](docs/product/02_DONANIM_REVIZYON_DOSYASI.md). Nihai üretim onayı YOK; aşağıdaki R0/LA01 açıklaması tarihsel, güncel R19 bağlantısı değildir.

## Güncel proje başlangıcı — zorunlu
Önce [kalıcı proje manifestosu](PROJECT_MANIFESTO.md) ve [AGENTS.md](AGENTS.md) dosyalarını oku. Aşağıdaki LA01 metni tarihsel ilk prototip açıklamasıdır; güncel teknik durum ve yol haritası manifestodadır.

# Lojik Analizör V1.0 — LA01
Durum: deneysel ilk prototip; donanım ve AVR derleme kabulü henüz yapılmadı.

## Donanım
Arduino Pro Mini ATmega328P 5 V / 16 MHz varsayımı. D0/D1 USB-UART; CH1..8 D2..D9. D2..D7 PORTD, D8..D9 PORTB; ardışık port okuması tam eşzamanlı değildir.
Her kanal bağımsız IN+ ve IN-: IN+ -> seçilebilir seri direnç -> PC817 pin 1; pin 2 -> IN-. 1N4148 ters paralel LED üzerine (katot pin 1, anot pin 2). PC817 pin 3 Arduino GND, pin 4 Arduino girişi ve 4.7 kohm pull-up +5V. Saha ve Arduino GND birleştirilmez. Kanal seçimi enerjisiz yapılır.
Rin: 3.3V 270 ohm, 5V 470 ohm, 12V 1.5 kohm (0.25W), 24V 3.3 kohm (0.5W). 24V ±20%, Vf=1.2V varsayımıyla IF 5.45..8.36mA, direnç gücü en çok yaklaşık 0.231W; gerçek CTR, sıcaklık ve tolerans testleri gerekli.
PNP: IN+ çıkış, IN- saha 0V. NPN: IN+ saha +V, IN- çıkış; çıkış akım çektiğinde mantıksal 1. Ölçüm devresi yük oluşturur. Kuru kontakta ayrı saha beslemesi gerekir.
PC817 veri sayfası: https://www.rcscomponents.kiev.ua/datasheets/pc817.pdf ; tipik 4/3 us, belirtilen test koşullarında; gerçek devrede garanti değil. Şebeke, RS232, negatif veya >24V nominal giriş yasak. Endüstriyel transient/ESD/izolasyon güvenliği doğrulanmadan saha cihazı olarak kullanılmaz.
## LA01 protokol
115200 baud 8N1. 'C' tek kayıt komutu. 'LA01' dört ASCII bayt + little-endian uint16 örnek sayısı (1024) + uint16 nominal örnek aralığı (100 us) + 1024 ham örnek. Bit0 CH1, bit7 CH8; 1 LED aktif. Timer1 CTC ile nominal 10 kS/s. Tetikleme/uzun kayıt sonraki aşama. Donanımda zamanlama ve minimum darbe genişliği ölçülmeden performans garantisi verilmez.
## Aşamalar
LA01 firmware ve host protokolü; LA02 grafik arayüz; LA03 tetikleme ve zaman damgalı uzun kayıt; LA04 ölçüm; LA05 yavaş haberleşme; LA06 giriş koruması ve PCB; LA07 kutu; LA08 gerçek kabul.
