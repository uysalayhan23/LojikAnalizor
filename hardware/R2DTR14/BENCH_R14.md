# LA08-R14 — Kontrollü tezgâh kabul kapıları (tümü NOT_EXECUTED)

Bu aday otomatik gerilim denetimi değildir. Gerilim geçişi sırasında linklerin kapalı kalması yasak bir kullanım durumu olarak kaydedilir; donanım kendiliğinden engellemez. R13 otomatik koruma deneyi korunur. Saha enerjisi ve canlı makine bağlantısı yapılmaz. Bu belge test planıdır, kullanıcıdan uygulama talebi veya üretim talimatı değildir.

| Kapı | Kabul ölçütü / kanıt | Durum |
|---|---|---|
| B01 | Kesin Vishay 6N137 DIP8 ve TI SN74HCT14N DIP14 lot, datasheet, BC547 pinleri ve tüm saha MPN kayıtları | NOT_EXECUTED |
| B02 | Gerçek Pro Mini 5V16MHz 24 soket pin ve VCC/RAW ayrımı, D0/D1 D2–D9 | NOT_EXECUTED |
| B03 | İki 5V kaynağı 4.75–5.25V altında yük, ripple ve geçiş ölçümü; dış GND ortaklaması yok | NOT_EXECUTED |
| B04 | SW9 merkez kapalı BBM ve enerjisiz geçişte kaynaklar arası süreklilik yok | NOT_EXECUTED |
| B05 | JE101/102 ve JR101/102 açık varsayılan mekanik durum, kontak ve yanlış takma incelemesi | NOT_EXECUTED |
| B06 | Dört link açıkken UART alıcı girişleri yerel idle ve DC backfeed ölçümü | NOT_EXECUTED |
| B07 | Ayrı yerel besleme koşullarında UART 0/1 seviye, 115200 baud ve tüm protokol aktarımı | NOT_EXECUTED |
| B08 | Besleme kesilmesinden sonra yerel kondansatör artık gerilimi ölçümü; 2.2k bleeder modeliyle karşılaştırma | NOT_EXECUTED |
| B09 | Otomatik brownout ve üst gerilim koruması; R14'te yok, nihai kabul bloke | NOT_EXECUTED |
| B10 | 100us kesinti sonrası otomatik inhibit/rearm; R14'te yok, nihai kabul bloke | NOT_EXECUTED |
| B11 | PC817 gerçek IF, CTR, düşük VCE, sıcaklık ve dinamik zamanlama; 3.3V worst headroom açık | NOT_EXECUTED |
| B12 | Sekiz saha kanalı termal, SOA, ters polarite ve tek arıza mühendislik kabulü, yalnız korumalı düşük enerjili uzman tezgâh | NOT_EXECUTED |
| B13 | Gerçek yeni KiCad netlist/ERC, gerçek yeni PCB/DRC ve fiziksel izolasyon, mekanik fit | NOT_EXECUTED |

Sınırlar: önceki R5/R6 DRC başarısı yeni R14 kartı için geçerli değildir. PWR_FLAG ile harici besleme belirsizliğini gizleme. Gerber veya üretim onayı yok.
