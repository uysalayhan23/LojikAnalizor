# Bakım ve arıza giderme
| Belirti | Kontrol |
|---|---|
| Bütün kanallar sürekli 0 | Saha beslemesi, kademe, PC817 LED yönü ve SIG seviyeleri |
| Bir kanal sürekli 1 | Kolektör kısa devre, LED akımı, pull-up, firmware bit eşleme |
| Yanlış kanal | D2–D9 kablo/netlist, bit sırası |
| COM yok | USB–TTL sürücü, kablo, port sahipliği |
| Timeout | TX/RX çapraz mı, GND_L, firmware, baud, kart reset |
| Dalga şekli bozuk | PC817 gecikme/doyum, nominal 100µs çözünürlük, opto CTR ve giriş yükü |
| Uzun kayıtta boşluk | LA01 aktarım süresinde örnekleme yok; beklenen sınırlama |
| Direnç ısınması | Gücü kes; kademe ve giriş gerilimini doğrula |

Bakım yalnız enerjisiz; yanan parçayı aynı değerle değiştirmeden önce nedenini belirle. İzolasyon bariyerini iletken kirden koru; kalifiye saha testi olmadan endüstriyel kullanım yok.
