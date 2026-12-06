# Bağlantı ve pin tablosu
Tam şema ve netlist referanstır. J numaraları tasarım isimleridir, modül başlığının fiziksel sıra numarası değildir.

| Kanal | Klemens | Opto | Arduino | Port | Veri biti |
|---|---|---|---|---|---:|
| CH1 | J1.1+/ .2− | U1 | D2 | PD2 | 0 |
| CH2 | J2.1+/ .2− | U2 | D3 | PD3 | 1 |
| CH3 | J3.1+/ .2− | U3 | D4 | PD4 | 2 |
| CH4 | J4.1+/ .2− | U4 | D5 | PD5 | 3 |
| CH5 | J5.1+/ .2− | U5 | D6 | PD6 | 4 |
| CH6 | J6.1+/ .2− | U6 | D7 | PD7 | 5 |
| CH7 | J7.1+/ .2− | U7 | D8 | PB0 | 6 |
| CH8 | J8.1+/ .2− | U8 | D9 | PB1 | 7 |

PC817 DIP-4: pin 1 anoda seçilen direnç, pin 2 IN−, pin 3 GND_L, pin 4 SIG ve 4.7k pull-up. Üstten görünüş çentik/nokta ile doğrulanır. 1N4148 bantlı katot pin 1, anot pin 2. Saha IN− Arduino GND'ye bağlanmaz, bağımsız kanalların saha uçları birbirine bağlanmaz.

J9: 1 +5V USB (SW9 seçiliyse), 2 GND_L, 3 adaptör TXD→D0, 4 adaptör RXD←D1, 5 DTR opsiyonel; Pro Mini kartının DTR/GRN başlığını doğrula. J10: 1 regüle +5V_EXT, 2 GND_L; SW9 yalnız bir pozitif kaynağı seçer. RAW boş. U9 VCC 5V_L. Harici kaynak saha devresine galvanik bağlı olmamalıdır.

PNP: kahverengi saha +24V, mavi saha 0V, çıkış IN+, IN− saha 0V. NPN: IN+ saha +24V, IN− sensör çıkışı; sensör akım çekince LED aktif. Kuru kontak: saha +24V→kontak→IN+, IN−→saha 0V. Renkler genel örnek; üretici pin dizilimini doğrula. Her bağlantıda sensörün izin verilen yükü kontrol edilir.
