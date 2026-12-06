# Elektriksel hesaplar — R0
Vf=1.2 V varsayımı, direnç nominal. I=(Vin−Vf)/R; P=(Vin−Vf)^2/R. Vf akıma/sıcaklığa göre değişir; veri sayfasındaki 1.2 V tipik değer farklı test akımındadır.

| Kademe | R | I nominal | P nominal | Güç |
|---|---:|---:|---:|---:|
| 3.3 V | 270 Ω | 7.78 mA | 0.016 W | 0.25 W |
| 5 V | 470 Ω | 8.09 mA | 0.031 W | 0.25 W |
| 12 V | 1500 Ω | 7.20 mA | 0.078 W | 0.25 W |
| 24 V | 3300 Ω | 6.91 mA | 0.158 W | 0.5 W |

24 V ±20% (19.2–28.8 V), Vf=1.2 V: 5.45–8.36 mA, max 0.231 W. 1% düşük R ve Vf=1.0 V örneğinde max 8.51 mA ve 0.237 W; 0.5 W direnç için ortam sıcaklığı/derating kontrol edilir. Sekiz 24 V kanal nominal toplam saha yükü 55.3 mA; ayrı kaynaklar varsa yük ayrı hesaplanır.

4.7 kΩ pull-up: 5 V / 4.7 kΩ ≈1.06 mA; 8 kanal yaklaşık 8.5 mA, Arduino ve USB-TTL tüketimi ayrıca ölçülür. Sharp PC817 CTR 50–600% IF=5 mA,VCE=5 V koşulunda; 50% × 5 mA=2.5 mA yalnız bu test koşulunda, doyum/ısıl davranış garantisi değil. Doyum VCE ve gecikme gerçek parça ile doğrulanmalıdır. Pull-up değiştirilirse akım ve zamanlama tekrar test edilir.

PC817 tipik tr/tf 4/3 µs (VCE=2 V, IC=2 mA, RL=100Ω), max 18 µs bu koşulda. 4.7 kΩ ve doyumla gerçek gecikme farklıdır. 100 µs nominal örnek aralığı minimum darbe genişliği garantisi değildir. 10 kS/s ile teorik Nyquist sınırı 5 kHz; dijital darbe/duty ölçümü için daha fazla örnek gerekir. Timer1=16MHz/8/(199+1)=10kHz; portlar ardışık okunur. 1024 örnek, ilk-son farkı 102.3ms; pencere 102.4ms. 1032 bayt ×10/115200=89.583ms nominal transfer; protokol kesintilidir.

Yanlış kademe örneği: 24V/270Ω, Vf=1.2 V →84.4mA, 1.93W; opto ve direnç zarar görebilir. Kademe enerjisiz seçilir; yanlış gerilime dayanım yok. Ters polaritede D korur ancak R üzerinden akım devam eder; transient koruması değildir.
