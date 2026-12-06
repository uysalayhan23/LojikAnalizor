# Tasarım gereksinimleri — LA02-HW R0
**Durum:** prototip tasarım dokümanı; PCB/ERC, AVR derleme, Windows ve fiziksel kabul yok.

| Kimlik | Gereksinim | Kabul yöntemi |
|---|---|---|
| HW01 | 8 bağımsız PC817 giriş, her biri IN+/IN− | Netlist ve izolasyon kontrolü |
| HW02 | 3.3/5/12/24 V nominal seçilebilir kademe | Her kademede akım ve eşik ölçümü |
| HW03 | Arduino 5 V /16 MHz ATmega328P, D2–D9 | Kart etiketi ve pin testi |
| HW04 | Regüle 5 V, tek kaynak seçimi | SW9 ve VCC kontrolü |
| HW05 | PNP, NPN, kuru kontak bağlantısı | Referans test devreleri |
| SW01 | LA01 C komutu; 1024 örnek; 100 µs nominal | Seri çerçeve testi |
| SW02 | LA02 TR/EN, COM, grafik, imleç, CSV, JSONL | GUI ve donanım kabulü |
| SW03 | Kayıp aralıklarını gizlememe | JSONL ve zamanlama testi |

Kapsam dışı: şebeke, RS232, 48 V, analog ölçüm, emniyet fonksiyonu, sertifikalı endüstriyel cihaz, kanıtlanmamış 4 MS/s. 24 V saha transient/ESD koruması ve gerçek giriş eşikleri henüz tasarlanmış/kalifiye değildir. PC817 seçimi sabittir. Başarılı fiziksel test olmadan saha makinesine bağlama.
