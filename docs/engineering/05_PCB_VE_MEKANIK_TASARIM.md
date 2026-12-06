# PCB ve mekanik tasarım gereksinimleri
Henüz PCB üretim dosyası, KiCad ERC/DRC veya STL yok. SVG şema kaynakları vektöreldir, elektriksel CAD şeması değildir.

Kart: 8 aynı opto kanalı, saha klemensleri bir kenarda; her saha kanalında ayrı dönüş ve ayrı bakır bölge. Opto bariyerinin altında saha/lojik bakır köprüsü olmamalı. +5V_L/GND_L sadece lojik tarafta; C1 U9 VCC/GND yakınında, C2 girişte. İzolasyon aralığı uygulanan gerilim, kirlilik derecesi, malzeme ve standartlara göre hesaplanmadan üretime izin verilmez. Klemens, anahtar, direnç ve opto gerçek kılıfları ölçülmeli. 0.5W direnç çevresinde ısıl boşluk bırakılmalı.

Kutu: 8×2 kutuplu giriş, 8 adet 4 konumlu seçim, etiketler CH1–8 ve 3.3/5/12/24V, USB-TTL çıkışı, güç kaynağı seçimi ve harici 5V girişi. Enerjisiz kademe seçme etiketi; açık temas yok. STL boyutları gerçek parça ölçüleri alınmadan belirlenmez. Isı ve kablo çekme dayanımı test edilir. Durum LED'i eklenirse giriş yükü ve zamanlama etkisi ayrıca doğrulanır.
