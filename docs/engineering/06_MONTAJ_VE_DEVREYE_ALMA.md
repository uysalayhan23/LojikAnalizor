# Montaj ve ilk devreye alma
1. Kart üzerinde ATmega328P 5V/16MHz sürümünü doğrula. Tüm güçler kapalı.
2. Önce CH1; R1A/B/C/D ve SW1, PC817 yönü, D1 bant yönü, R1P. Ohmmetre ile seçilen R'nin doğru olduğunu doğrula; saha/lojik arasında kısa devre olmamalı.
3. SW9 ile tek regüle 5V seç; RAW boş. 5V_L ve GND_L, C2 polaritesi, TP1/TP2 ölçülür. 5V yanlışsa dur.
4. Akım sınırlı laboratuvar kaynağıyla yalnız CH1'e doğru kademede nominal gerilim uygula. LED aktifken SIG1 düşük, pasifken yüksek olmalı. Akımı, direncin sıcaklığını ve çıkış seviyesini kaydet.
5. Her kanal için tekrarla; farklı gerilim kaynaklarıyla CH1–CH8 bağımsızlık testi yap.
6. USB–TTL TX/RX çapraz, GND ortak yalnız lojik tarafta. DTR gerçek başlık doğrulandıysa. Arduino IDE'de Pro Mini 5V16MHz ATmega328P seç; uygun bootloader seçimi karttan doğrulanmalı. LA01.ino derleme/flash fiziksel kabul gerektirir.
7. Python GUI ile COM seç, tek kayıt al; gerçek sinyal ile demo ayrımını kontrol et. Hata varsa güç kes, kablo/port/kademe kontrol et.
8. Endüstriyel saha öncesinde koruma, ısıl, izolasyon, eşik ve zamanlama kabulü şarttır. Şebekeye bağlama.
