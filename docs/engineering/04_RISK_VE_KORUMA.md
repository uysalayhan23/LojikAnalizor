# Risk ve koruma — R0
| Tehlike | Etki | Önlem / kabul |
|---|---|---|
| Yanlış kademe | LED/direnç aşırı akımı | Enerjiyi kes, kademe etiketi, akım sınırlı test; yanlış kademe koruması yok |
| Ters polarite | LED ters gerilimi | 1N4148 ters paralel; sınırlı ters akım, sürekli ters kullanım yok |
| 24V transient/ESD | Arıza ve hatalı veri | Prototipte kalifiye değil; saha öncesi TVS/seri koruma ve EMC tasarımı |
| Saha GND'nin USB GND'ye bağlanması | İzolasyon kaybı | Ayrı klemens/dönüş, görsel ve süreklilik kontrolü |
| İki 5V kaynak | Geri besleme | SW9 BBM; yalnız bir kaynak, güç kapalıyken değiştir |
| Pro Mini 3.3V varyantı | 5V hasarı | Kart etiketi/çalışma gerilimi kontrolü; 5V varsayımı |
| Yavaş PC817/doyum | Darbe kaybı | Bilinen PWM ile ölçüm; performans garantisi yok |
| UART aktarımı | Blok arası kayıp | JSONL continuous=false; LA03 ayrı geliştirme |
| Açık prob | Yanlış yorum | Pull-up ile pasif 0; kablo kopukluğu aktif teşhis edilemez |
| Şebeke veya tehlikeli gerilim | Yaralanma | Bağlanmaz; sertifikalı ölçüm ekipmanı gerekir |

PC817 bileşen izolasyon değeri cihazın güvenlik kategorisi değildir. PCB malzemesi, creepage/clearance, kirlilik, muhafaza ve sistem izolasyonu ayrı doğrulanır. Analizör emniyet rölesi/PLC'sinin güvenlik fonksiyonunu gerçekleştirmez ve makine çalışırken prototiple bağlantı yapılmaz.
