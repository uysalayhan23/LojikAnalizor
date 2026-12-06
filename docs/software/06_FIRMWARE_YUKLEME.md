# Firmware yükleme ve kabul
1. Kartı saha bağlantılarından ayır. Pro Mini üzerindeki ATmega328P ve 5V/16MHz işaretini doğrula.
2. Arduino IDE ve Arduino AVR Boards ile Arduino Pro or Pro Mini, ATmega328P (5V,16MHz) seç. Bootloader varyantı ve USB-TTL sürücüsü gerçek karta göre belirlenir.
3. firmware/LA01/LA01.ino dosyasını aç. Derleme raporu, flash/SRAM tüketimi ve uyarıları kaydet. Bu pakette derleme yapılmadı.
4. USB–TTL GND→GND_L, TXD→D0, RXD→D1; 5V yalnız seçilen besleme üzerinden. DTR yalnız doğrulanmış DTR başlığına, yoksa üreticinin manuel reset yöntemine göre. RAW boş.
5. COM seç ve yükle. Hata halinde kart/bootloader/port/reset kontrol et; rastgele fuse yazma. Yükleme sırasında başka seri istemci açık olmasın.
6. GUI veya capture.py ile C komutu; 1032 bayt yanıt, 1024 örnek, nominal 100 µs. Akım sınırlı test devresinde her kanalın lojik terslemesini ve zamanlamasını doğrula.

Windows EXE, AVR derleme, gerçek yükleme ve cihaz kabulü PENDING.
