# Lojik Analizör — Kalıcı proje manifestosu
Sürüm M1.5 · 2026-12-07 · Sahibi: proje sahibi Ayhan Uysal
Durum: R18 aktif idle yardımı ve G1 karar kapısı; üretim seçimi BLOCKED, R19 G2 bağımsız mühendislik. Fiziksel üretim kabulü YOK.
Bu dosya proje için tek ana kılavuzdur; AGENTS.md başlangıç protokolünü uygular. Geçmiş mühendislik belgeleri silinmez, bu özet onların yerine geçmez.

## 1. Amaç ve değişmez ürün kapsamı
Türkiye'de kolay temin edilebilir THT ağırlıklı, ekonomik, güvenilir, bakım yapılabilir sekiz bağımsız girişli lojik analizör; kullanıcı dostu TR/EN bilgisayar arayüzü, güvenilir kayıt, ölçüm, tetikleme ve protokol çözümleme; eksiksiz elektriksel/mekanik dokümantasyon. Arduino Pro Mini ATmega328P 5V 16MHz, D2–D9 CH1–8, D0/D1 UART, PC817, 4.7k pullup, SW9 kaynak seçici korunur; ancak yeni mimaride değişiklik ancak gerekçeli gerçek kanıt ve geriye uyumluluk denetimiyle değerlendirilir. PNP/NPN/kuru kontak, nominal 3.3/5/12/24V hedefleri ayrı kabul edilir; 3.3V evrensel garanti YOK. Bağımsız saha dönüşleri birleştirilmez. PORTD/PORTB ardışık okuma eşzamanlı değildir. 115200 8N1 tarihsel protokol; yeni performans iddiası gerçek ölçüm gerektirir. Şebeke, RS232, izin verilen zarf dışı giriş, canlı endüstriyel bağlantı yasak; korumalı düşük enerjili uzman tezgâhı dışında fiziksel deneme yok. Ürün güvenlik sertifikası veya üretim onayı verilmiş değildir.

## 2. Yetki ve hesap güvenliği (bağlayıcı)
- Yalnız uysalayhan23/LojikAnalizor mevcut main, yetkili hesap uysalayhan23. Kullanıcının proje kapsamındaki kaynak okuma, yerel geliştirme, test, belge ve güvenli teslim yetkileri sürer; yeni yetki varsayılmaz. Diğer depolar, projeler, otomasyonlar, kullanıcı cihazları ve izin ayarlarına dokunma. Bilgisayara kurulum, izinsiz dosya silme, force-push, yeni dal/PR ile dolanma yok.
- Actions kullanıcı toplam bütçesi 20; canlı 2026-12-07: 10 koşu, 10 attempt; 10 kalan. Önceki 10/10 tarihsel bütçe R11 belgesindeki açık yenilemeyle 20 olmuştur. Her işlem öncesi canlı run/attempt ve workflow kontrolü; belirsizlikte çalıştırma. Yalnız gerçekten gerekli kapsamlı yerel preflight sonrası toplu gerçek kabul, public standart ücretsiz ubuntu-24.04, ücretli/zamanlanmış runner, limit aşımı, proje dışı kullanım, gereksiz rerun yasak. Billing erişilemiyor; ücret garantisi verme. Mevcut workflow değiştirilmez; rutin commit [skip ci]. Actions tüketimini kaydet; silerek sayaç düşürme yok.
- Önce canlı HEAD/tree/parent ve tüm kaynak manifestini al; aynı SHA'ya sabitle. Yerel dosyalar Git blob SHA ve mode ile eşleşmeden güncel kaynak sayılmaz. Beklenen HEAD değiştiyse dur, farkı incele. Tek kontrollü commit: base tree üstüne minimal diff, parent=expected HEAD, update_ref expected_sha ve force:false; sonra canlı HEAD/tree/parent, tam tree path/mode/blob farkı ve değişen blob içeriklerini doğrula. Korunan kaynak kaybı yok. Kabul edilemeyen aday main'e zorlanmaz; belgelenmiş ayrı deney adayı, fiziksel kabul olmayan durumları açıkça taşır.
- Fiziksel kanıt yoksa üretim/Gerber release yok. Nihai mimari kararı öncesi yeni PCB yok. Eski PCB/DRC ve simülasyon başarıları yeni adaya aktarılmaz. Sahte PWR_FLAG, sahte ölçüm, test veya dosya kimliği, varsayımı ölçüm gibi sunma yasak.

## 3. Canlı teknik taban ve tarihsel kazanımlar
Manifest oluşturulmadan önce doğrulanan teknik commit: 2c70bc3f78cdc68e7752cae706c1126eb3f6ae80; tree 5e995eeb327599b86a67576b1ec49e5ea06f48e6; parent ead8138078188a5d22d162826512051ac6189933; 244 blob, recursive tree tam. R13 tabanı ead8138078188a5d22d162826512051ac6189933 / 415cfc91cfc1fd8a42d387024ce506606bd46091 / parent d370f53a9357118450d7e131d6ec1535ec883591; 236 blob. Manifest commit'i yalnız dokümantasyondur; teknik tabanı değiştirmez. Yeni teknik turun sonunda bu bölüm güncellenir; kendi commit SHA'sını kendi içeriğine yazma zorunluluğu yok, canlı HEAD başlangıçta sorgulanır.
- LA01 firmware/host protokolü; LA02 GUI; LA03 olay/uzun kayıt/tetikleme; LA04 ölçüm; LA05 yavaş protokol çözümleme; LA06 koruma/PCB; LA07 mekanik; LA08 bütünleşik kabul. [Tam doküman indeksi](docs/00_DOKUMAN_INDEKSI.md) ve [ilk gereksinimler](docs/engineering/01_TASARIM_GEREKSINIMLERI.md).
- LA08-R2/R3: sayfalar arası SPI 4 mod/2 bit sırası/2 format, I2C START/repeated START/ACK/NACK ve LOST, bozuk JSONL son satırında doğrulanmış prefix korunur, terminal geçerliliği kaldırılır. Finite sayı, 65536 bayt satır sınırı, geçersiz sayfa türü reddi, 32 sayfa/4096 aralık sınırı ve LA02 birleştirme yasağı korunur. 86 host, 10 native, 3 AVR tarihsel; Windows/COM ve gerçek donanım performansı açık. tools/regression_la08.py.
- R0/R1/R2/R3/R3TR/R2DTR/R2DTR10/11/12/13/14, R5/R6 ve tüm eski model/firmware/CAD/STL kaynakları korunur. R1 1024 threshold+48 sense+2 LED, R2 1792 DC, risk 6144, 1014 eski CAD pin, 256 tarihsel SPICE, 130 genişletilmiş güç yolu. R5/R6 gerçek DRC eski karta özgüdür: R5 board SHA256 f0ece0fe72dc6eec3dd670643f52e7bd8ea9ff36d0a44228f5b0ebe9f4f0e319; R6 cf001ae9d16a8241bbda2ca6eeef574a10b4c5ead7ff33e234d540a49548dbb5; 80 eski ref216pad884track8via, 4NPTH, gerçek DRC0/0/0; STL geometri fiziksel uyum değildir.
- R8 worst 3.3V headroom -0.65V, 192/512 negatif. R9 independent 8649 DC, 540 pullup; gerçek 4.7k pullup. R10 split 2x2.4k 1% 0.5W (32 direnç), generic SPICE 84/84, 80724 nokta, gerçek KiCad 549 ref1479/1479 pin; 30 komut OK,3 ERC FAIL,28 power_pin_not_driven ve 22 eski ERC açık. Max LED8.50321016mA, input25.247336mA, normal direnç .07866W, tek bias short .31361W, reverse abs input .897725357mA. Model fiziksel SOA/termal/CTR garantisi değil. Run10 47798313629, job146557578089, artifact16050300943, kaynak f912f90a637a829c7f8bf31e897fbe79c3eed37d; artifact kayıtlı sona erme 2026-12-21. Gerçek ikili arşiv korunmalı.
- R11 4194304 drift, wide FAIL, conditional static PASS; dört trimpot, 183ref497pin, 9/9 yerel; kalibrasyon ve short fault açık.
- R12 213ref563pin, 768 RC corner, turn-on16.579498–73.466698ms, reset .956215–3.569327ms, 100us dip768/768 timer retained, 12702 trace sample,12/12 test; 2883 Run10 raw field sample, min IF5.604212/5.839376/6.232579/6.469590mA, required effective CTR14.0932/13.5256/12.6723/12.2081%, 8 kanal source power .245263/.413681/1.365126/4.530799W (model, ısı ölçümü değil).
- R13 233ref631pin605 wired26NC168net,43 BOM,11/11 yerel. Seçilmiş E24 çift low750+15000, high1000+10000 ohm, nominal threshold4.622032/5.384892V; 394/512 nominal ±5mV, measured_pair sentetik envanter fiziksel ölçüm değil; 1048576 drift, wide FAIL, conditional static PASS. Dört tek direnç kısa devre güvensiz. HC123 8 corner hold5.8806–15.8873ms koşullu, 24948 trace sample, missed trigger FAIL, gerçek rail collapse/backfeed/retrigger açık. 15 fiziksel kapı NOT_EXECUTED.
- R14 ayrı sade optik UART manuel servis adayı: 157ref425pin399 wired26NC120net,31 BOM,11 net etiketli sayfa,10/10 yerel; 8 R10 saha bloğu aynen, 10 iletken domain modelinde ayrık. 2x6N137/74HCT14/BC547, JE101/102 TX ve JR101/102 RX varsayılan açık, 220R seri, 10k idle, 2.2k bleeder. Otomatik gerilim penceresi/rearm yok. 1152 idari politika (9 bench candidate,135 incomplete,63 disconnected,945 blocked-with-links) fiziksel inhibit değildir. 256 koşullu statik köşe, IF7.950795–12.549740mA, low≤.713186V, high≥4.676068V, sink≤5.871918mA, RC rise≤.764926us; 8 discharge corner ≤.769537s to .3V yalnız harici backfeed yokken. 13 fiziksel kapı NOT_EXECUTED. R14 yerel atlas standart bağlı şema değil. SN74HCT14N stok göstergesi tarihsel, Vishay 6N137 yerel stok kesin değil. R10–R14 yeni PCB yok. R14 nihai koruma seçimi değildir.
- Son ayrıntı: [R14 teknik devir](docs/engineering/55_LA08_R14_SERVICE_ISOLATION.md), [13 bench kapısı](hardware/R2DTR14/BENCH_R14.md), [tedarik](hardware/R2DTR14/TEDARIK_R14.csv). Bütün sayı ve hash'ler eski kaynakta saklı, bu oturum yeni fiziksel test yapmadı.

- R15 G1 kısmi: DS1233-5+ ve HCT14 spare gate ile ayrı TX base clamp/RX enable patch; 14 ek parça önerisi, tam topoloji NOT_RUN. 14/14 V8 model test, 512 statik, 96 backfeed senaryosu (64 .3V deşarj engeli). Üst gerilim, missed trigger, gate fault, rail collapse ve open enable açık; fiziksel kabul yok. Taze kanıt ZIP restore engeli PERSISTENCE_OPEN. [R15 devir](docs/engineering/56_LA08_R15_UV_GUARD.md), [model](hardware/R2DTR15/guard.mjs), [kanıt](docs/artifacts/LA08_R15_MODEL.json).

- R16 gerçek R14->R15 Node entegrasyonu tamamlandı: 157/171/227 refs, 425/457/593 pins, 120/128/154 nets, 10 domain ve 8 saha bloğu eşit. 5/5 kaynak blob exact, önceki R15 Node kanıtı byte exact, 13/13 yeni yerel test. LM4040AIZ-2.5/NOPB + LM393AP pencere 8192 koşullu köşe UV4.536383–4.713934V OV5.270966–5.479417V; 256 raw,64 enable,128 pasif backfeed,5 dinamik iz. Raw reset zincirini bypass eder, fiziksel bağımsız güvenlik değil; missed reset/both missed/rail collapse/pin7 open ve otomatik backfeed açık. R16 227ref ayrı aday, kesin LM4040 yerel stok yok. [R16 devir](docs/engineering/57_LA08_R16_WINDOW_RAW_GUARD.md), [model](hardware/R2DTR16/window_guard.py), [test](hardware/R2DTR16/test_window_guard.py). G1 OPEN; yeni PCB yok. R14 özgün ZIP PERSISTENCE_OPEN. R16 türetilebilir rapor hash ve komutla kayıtlı, gereksiz arşiv yok.

- R17 R16 gerçek kaynak ve rapor hash eşit; ayrı SN74LV125AN DIP14 tampon, BAT85 OR, 222ref601pin154net10domain, 8 saha bloğu eşit, 10/10 yeni yerel test. R16 227ref ve R13 233ref ayrı korunur. 48 RX corner (<=50pF koşullu PASS,100pF16/16 FAIL),16 TX,1024 raw,16 off budget; 25.555556uA ve .056784V koşullu, Ioff yalnız 0V katalog koşulu. OE stuck/open, missed capture, partial rail, TX idle transient, gerçek stok ve fiziksel ölçüm açık. [R17 devir](docs/engineering/58_LA08_R17_IOFF_BUFFER.md), [kaynak ve test](hardware/R2DTR17/buffer_guard.py). G1 OPEN; R18 gerçek karar kapısı, gereksiz parça artışı yok. R14 ZIP PERSISTENCE_OPEN, yeni ZIP/Library yok.

- R18 gerçek R17 topolojisinden ayrı 224ref605pin156net10domain,8 saha bloğu eşit; 2 yeni direnç,4 eski kayıt değişikliği. Spare LV125 channel3 internal TX active idle,2.2k OR pulldown;9/9 yerel test,128 RC +1024 raw corner. 100pF 13.316603->.765684us,500pF66.583014->3.828419us koşullu; OR low margin .275578V. Tek arıza ve missed capture FAIL,partial rail UNKNOWN,actual adapter/physical NOT_RUN. R18 bench karşılaştırma önceliği, üretim seçimi BLOCKED. Yeni G1 varyantı yalnız yeni somut kanıtla; G2 bağımsız saha geliştirmesi ilerleyebilir. [R18 devir](docs/engineering/59_LA08_R18_IDLE_DECISION.md), [kaynak/test](hardware/R2DTR18/idle_guard.py). R14 ZIP PERSISTENCE_OPEN, yeni Library/ZIP yok.

## 4. Kanıt arşivleri ve kalıcılık
Aşağıdakiler tarihsel doğrulanmış teslim kayıtlarıdır, bu manifesto turunda ZIP baytları yeniden edinilmedi. GitHub ikili aktarımı tamamlanmış sayılmaz. Her tur gerçek arşivi erişilebilir kaynaktan edin, SHA256/byte/CRC/manifest doğrula, nested zinciri koru; dosya kimliği veya URL uydurma. Yeni arşiv için gerçek erişilebilir konum ve restore komutu kaydet; sohbet sandbox geçicidir. Kalıcı Library veya yetkili repo ikili saklama başarıyla doğrulanmadıkça PERSISTENCE_OPEN. Kota veya aktarım engeli varsa izinsiz silme yok, durumu açık yaz.
| Arşiv | Bayt | SHA256 | CRC/manifest |
|---|---:|---|---|
| LA08-R14-TR-Evidence.zip |10760518|62fd5f6f52e4c350bbf1a3595700a3cbb34fb7c77e63a4a047b017493b9f7082|39/38|
| LA08-R13-TR-Evidence.zip |10512818|40d53d0f21d748b98fa9d01d275ba3c1e01d49cd08f546e7b5816657859bf306|30/29|
| LA08-R12-TR-Evidence.zip |10031522|45b42aa734544801891f5aa4fe9ec82edb2e716e364b40719598c52562033c45|29/28|
| LA08-R11-TR-Evidence.zip |9664822|a9ac74782bc67fc5f48fa26b2d57bc6984d22a63de1ef1c7c96e74c98339cd53|17/16|
| LA08-R10-TR-Evidence.zip |9584082|13b9136e2f527403b6f6944c143d140feb8281ae79418ff341411ce7ac1f99d3|53/52|
| LA08-Cloud-Run10.zip |5200250|b1d74eff2a343d400b1f42ac32e8b3c5e7fe346c570d10a48d4b3c8824441d0e|339/338|
R14 içinde R13, R13 içinde R12, R12 içinde R11, R11 içinde R10 ve eski zincir. R14 kaydı R13–R10 nested 129 CRC125 manifest taze PASS. R14 kaynak blob pinleri: service_isolation.py 8394e4a455eeb45f60360dd76bbb90de69fa1322; generate_cad.py 76d529be29dffc59cd1294ab95b7b543966e1b01; procurement_r14.py de923bbd0f8f2dc7570427feac38aa66b82c1174; test_r14.py c5c899f3d7c40fcd2dcc4c4728797e936809e543; readable_sheets.py 082e683997e635ae860b8e9d08655d9903d17a68. Diğer pinler 01–55 belgelerinde. R14 teknik SHA256 şema 58f1ab542aa9b8351ff60d47dda1744351d30fc67f73022f98c583a34c50f7fc; model fd58d94c19928a50aec857b63b7876b92b21e81fc38bcb761bc114e28fff932e; atlas c5a6b06ad07ebea637df4749aed82883691c61164eb22549439c6641c602b344; policy 5bb105a6a960f050a9600519e99034622b5cef4f85972afe510b72f9cf98a085.

## 4A. Kalıcı depolama ve minimum aktarım politikası (M1.1, kullanıcı talimatı)
- GitHub mevcut main proje kaynakları ve zorunlu devir bilgilerinin birincil kalıcı yeridir. Library rutin arşiv/kanıt/teslim deposu olarak kullanılmaz; yeni Library yüklemesi yapılmaz. Önceden var olan Library dosyaları yalnız gerektiğinde okunabilir; açık ayrı silme onayı olmadan silinmez.
- Yalnız gerekli, benzersiz ve yeniden üretim veya mühendislik kabulü için vazgeçilmez dosyaları main'e aktar: değişen kaynak, gerçek tasarım girdisi, test ve üretim betiği, kompakt sonuç/kanıt manifesti, güncel devir ve zorunlu belgeler. Mevcut blob aynıysa yeniden yükleme yok. Git geçmişi zaten eski kaynak sürümlerini saklar.
- Tam kaynak ZIP'leri, iç içe eski ZIP zincirleri, tekrarlı PDF/PNG/STL/CAD çıktıları, cache, build klasörü, büyük ham log ve türetilebilir çıktı rutin olarak repoya konmaz. Gerçekten yeniden üretilemeyen ve kabul için zorunlu ikili kanıt için önce mevcut kalıcı kopyayı, boyutu, SHA256, lisansı, güvenli yayın kapsamını ve erişim yöntemini doğrula; yalnız gerekli tek kopyayı aktar. Büyük/uygunsuz dosyayı parçalara veya base64 metne bölerek depoyu şişirme; ücretli depolama veya LFS kullanımı varsayılmaz. Geçici sohbet teslimi gerektiğinde oluşturulabilir fakat kalıcı kabul edilmez.
- Her tur aktarım öncesi path/blob/mode ve SHA256 dedup, değişen ve eklenen toplam bayt, gereklilik gerekçesi; aktarım sonrası uzak okuma doğrulaması. Üretilebilir dosyalar için tam kaynak, araç sürümü, komut, deterministik üretim yöntemi ve beklenen hash saklanır. Hash tek başına kayıp benzersiz kanıtın yerine geçmez. Eski benzersiz kanıt erişimi yoksa PERSISTENCE_OPEN; kayıp kanıtı varmış gibi gösterme. Geçmiş ikili arşivleri topluca main'e taşımak yasaktır; yalnız somut ihtiyaç ve erişilebilir doğrulanmış içerik ile minimal aktarım.
- Bu bölüm önceki bölüm 4'teki Library saklama alternatifinin yerini alır. Yeni sohbetler aynı depolama kuralını uygular; diğer güvenlik ve kabul sınırları aynen geçerlidir.

## 5. Ana yol haritası (kapı temelli; takvim veya garanti değil)
| Kapı | Hedef ve çıkış ölçütü | Durum |
|---|---|---|
| G0 | Kaynak, kanıt zinciri, geçmiş devir, canlı bütçe, eksik artefaktların gerçek erişimi | Kısmi; teknik tree doğrulandı, ikili kalıcılık açık |
| G1 / R15–R18 karar | R10–R14 adaylarını gerçek datasheet/MPN/stock/fit ile karşılaştır; az parçalı otomatik bağımsız fault inhibit veya denetlenen besleme mimarisi seçimine aday geliştir; missed trigger, kısa dip, startup, brownout, rail collapse, backfeed, tek arıza ve otomatik güvenli yeniden etkinleştirme negatif kontrolleri. R14 manuel servis olarak korunur | BLOCKED üretim seçimi; R18 bench karşılaştırma, yeni kanıt olmadan yeni varyant yok |
| G2 | Sekiz kanal gerçek IF/CTR/termal/SOA/reverse/surge, tolerans ve yük, 3.3V negatif headroom, kalibrasyon ölçüm bütçesi; BBM SW9, gerçek adapter pin/VIO/ground/supply izolasyon ve harici bağlar | OPEN; R19 bağımsız saha mühendisliği öncelikli |
| G3 | Seçilen mimari için standart okunabilir tam bağlantılı çok sayfalı KiCad şeması, pin/footprint ve netlist doğrulama, kesin THT BOM/tedarik, gerçek ERC hatalarının kök nedeni | OPEN |
| G4 | Mimari seçiminden sonra ayrı yeni PCB, yönlendirme, izolasyon/creepage/clearance ve güç/termal, gerçek KiCad DRC, mekanik fit/kutu/STL. Eski kart değişmez | BLOCKED G1–G3 |
| G5 | Firmware/host geriye uyumluluk, gerçek AVR ve zamanlama, buffer/LOST, kayıt bütünlüğü, tetikleme/ölçüm/decoder, TR/EN kullanılabilirlik, Windows/COM, bütün regresyon | Kısmi tarihsel; gerçek donanım açık |
| G6 | Korunmuş düşük enerjili uzman tezgâhında ölçülebilir kabul: 13 R14 ve yeni aday kapıları, gerçek lot/kalibrasyon/termal/izolasyon/EMC/adapter/fit; belirsiz olan açık kalır | NOT_EXECUTED |
| G7 | Üretim paketi, gerçek onay, tam şema/BOM/PCB/Gerber/kutu/firmware/host/kılavuz, izlenebilir final manifest ve yeniden üretilebilir kanıt | BLOCKED G1–G6 |
Her tur önce en yüksek öncelikli engeli somut geliştir; gereksiz yeni mimari/eleman çoğaltma veya yalnız rapor/test döngüsü yok. G1/G2 kritik teknik kararlar önce; G5 paralel yerel yazılım iyileştirmesi yapılabilir. G7 ancak tüm ilgili kapılar gerçek kabulden geçerse. Kullanıcı cihazına kurulum isteme; fiziksel test fiilen mümkün değilse NOT_EXECUTED, üretim BLOCKED. Bütçe veya güvenlik gevşetilmez.

## 6. Her sohbetin zorunlu açılış ve kapanış protokolü
Açılış: (1) AGENTS.md ve bu manifestoyu canlı main'den oku, (2) canlı HEAD/tree/parent, tam source inventory, Actions koşu/attempt ve workflow, (3) indeks ve 01–55+ ilgili devir zinciri, son teknik devir ve checkpoint'i oku; ilk yeni sohbet tüm ilgili zinciri doğrular, aynı sohbet aynı blob'ları gereksiz tekrarlamaz, (4) gerçek kaynak/arşiv erişimini ve hash'leri kontrol et, önceki kabulün kapsamını ayır, (5) en son biten işten devam et; eski prompt daha eski HEAD gösteriyorsa canlı daha yeni kazanımı geri alma. Çelişkide kullanıcı son açık yetkisi ve güvenlik kuralları öncelikli; kanıtlanamayan durum BLOCKED/UNKNOWN. Hiçbir eski sohbetin tamamı erişilmiş gibi davranma.
Tur: tespit→RED (uygunsa)→onar/geliştir→GREEN→regresyon→kanıt→teslim. Yerel gerçek test komutları, ortam/sürüm, giriş hash, çıktı/log, PASS/FAIL/SKIP/NOT_RUN, negatif kontroller; model/gerçek araç/fiziksel ölçüm ayrı. Yeni kod ve kaynak, değişen/eski/silinen sayıları; eski byte/mode koruma; gerçek görsel şema kontrolü. Başarısız testleri gizleme. Aynı tree için tamamlanmış testleri gereksiz tekrarlama; değişen bağımlılığın kapsamını yeniden test et. Gerçek engel varsa dürüst kısmi sonuç ve bir sonraki açık kapı.
Kapanış: yeni numaralı engineering devir belgesi, doküman indeksi, bu manifestoda güncel teknik taban/kanıt/açık kapılar/sonraki hedef/bütçe değişimi, geçmiş kaydı koruyarak güncelle. Gerekli kayıt: canlı HEAD/tree/parent, kaynak sayısı ve mode/blob diff, test kapsamı/sayıları/komutlar/loglar, gerçek ZIP adı/bayt/SHA256/CRC/manifest/konum/restore, açık riskler, alınan kararlar, yetki ve Actions, sonraki somut hedef. Sonraki tur için kullanıcıdan ne gerektiği (genellikle hiçbir şey), çalışan Devam Et butonu ve yeni sohbet devir promptu. Yazma engeli varsa yerel teslimi kalıcı main diye sunma. Manifest güncellemesi her anlamlı turda aynı güvenli commit veya takip eden kontrollü docs-only commit ile; tarihsel teknik kayıtlar silinmez.

## 7. Yeni sohbet için kısa başlangıç komutu
"Lojik Analizör projesine uysalayhan23/LojikAnalizor mevcut main üzerinden devam et. Önce AGENTS.md ve PROJECT_MANIFESTO.md dosyalarını canlı kaynaktan eksiksiz oku ve uygula. Canlı HEAD/tree/parent, kaynaklar, en güncel devir, kanıt ZIP ve Actions bütçesini doğrula. Manifestonun sıradaki açık kapısından gerçek geliştirmeye başla; önceki kazanımları ve tüm güvenlik sınırlarını koru. Geliştir, test et, kanıtla, güvenli teslim et, manifestoyu güncelle. Kullanıcıdan gereksiz dosya/kurulum/yetki isteme; Devam Et ve eksiksiz devir ver."
Bu komut, tarihsel uzun promptların yerine giriş noktasıdır; canlı kayıt okunmadan kendi başına bütün geçmişi temsil etmez.

## 8. Değişiklik kaydı
M1.5 2026-12-07: R18 aktif TX idle, daha güçlü OR pulldown, 9/9 yerel test; G1 karar BLOCKED, R19 G2 bağımsız ilerleme. Parent 56726ff4ed56e762f5e3bce71a82f32243b6f2fc; canlı commit sonraki açılışta doğrulanır. Actions/Library yok.
M1.4 2026-12-07: R17 gerçek kaynaklı Ioff tampon adayı, 10/10 yerel test, 5 parça azalma; G1 açık. Parent 8a1ccf43e753b0e180db51dc038676d6da33cd5e; canlı teknik commit sonraki açılışta doğrulanır. Library/Actions yok.
M1.3 2026-12-07: R16 gerçek 5 kaynaklı entegrasyon, 13/13 yerel test ve ayrı pencere/raw inhibit aday; G1 açık. Parent 2d2069db503c4bab95a9259ccc9e4329de9db71f; canlı teknik commit sonraki açılışta doğrulanır. Actions/Library yok.
M1.2 2026-12-07: R15 ayrı UV guard model ve negatif kontroller, gerçek kaynak/kanıt minimal teslim; G1 açık. Teknik taban bu turun parent dad0af575980fa0cc472e7eda55ae91906ed9602; canlı teknik commit sonraki açılışta doğrulanır. Library/Actions yok, fiziksel kabul yok.
M1.1 2026-12-07: Kullanıcı talimatıyla GitHub main birincil, Library yeni yükleme yok, minimal gerekli aktarım, dedup ve yeniden üretim öncelikli; eski dosyalar silinmez.
M1.0 2026-12-07: R14 teknik tabanı üzerine kök kılavuz, AGENTS, README ve doküman indeksi bağlantıları. Teknik kaynak/PCB/workflow değişikliği yok; yeni fiziksel/araç regresyonu yok. Geçmiş belgelerin tamamı blob kimlikleriyle aşağıda sabitlenmiştir; bu turda özellikle 32,45,51–55 metinleri incelendi, tüm eski metinlerin birebir okunduğu iddia edilmez. Sonraki başlangıçta eksik belgeler okunur. İkili kalıcılık açık.

## 9. Tarihsel mühendislik dosya envanteri (R14 teknik tree)
Git blob SHA-1 ve byte sayısı; tüm dosyalar orijinal yerinde, içerikleri değiştirilmez. Gelecek devirler yeni satır ekler, eski pinler tarihsel kalır.
| Belge | Git blob | Bayt |
|---|---|---:|
| [01_TASARIM_GEREKSINIMLERI.md](docs/engineering/01_TASARIM_GEREKSINIMLERI.md) | `589db86e1c2e1195eacf14df10861970041a4fd4` | 1145 |
| [02_ELEKTRIKSEL_HESAPLAR.md](docs/engineering/02_ELEKTRIKSEL_HESAPLAR.md) | `cb588baed84eaecb8d1dc74faf6203845f48f30c` | 1905 |
| [03_BAGLANTI_VE_PIN_TABLOSU.md](docs/engineering/03_BAGLANTI_VE_PIN_TABLOSU.md) | `c06374e8e25c41f9b19779b90d584214cc703b39` | 1515 |
| [04_RISK_VE_KORUMA.md](docs/engineering/04_RISK_VE_KORUMA.md) | `da21352f52d6dd1b1fb47c328be160cd034ce3f8` | 1445 |
| [05_PCB_VE_MEKANIK_TASARIM.md](docs/engineering/05_PCB_VE_MEKANIK_TASARIM.md) | `2c42dafbe4b66e0bcc667bb39f8f7637b320fc4c` | 1076 |
| [06_MONTAJ_VE_DEVREYE_ALMA.md](docs/engineering/06_MONTAJ_VE_DEVREYE_ALMA.md) | `4aba2a835ea01b9ea349ab05b1aa5db9260e2116` | 1215 |
| [07_TEST_KALIBRASYON_PLANI.md](docs/engineering/07_TEST_KALIBRASYON_PLANI.md) | `139956aef0c76408558ac05eb2ab0be07ab4fefd` | 1817 |
| [08_KABUL_KAYIT_FORMU.csv](docs/engineering/08_KABUL_KAYIT_FORMU.csv) | `7fe6011f7cede03fb0034228ffb4a2b45099b2ca` | 442 |
| [09_BAKIM_ARIZA_GIDERME.md](docs/engineering/09_BAKIM_ARIZA_GIDERME.md) | `64c1d78d7e9464e22f105435bb21b1fa88ecbe4f` | 893 |
| [10_KAYNAKLAR_VE_SURUM.md](docs/engineering/10_KAYNAKLAR_VE_SURUM.md) | `abb4c5649390828ee3ef1bd6cb91deeff4dceb1c` | 686 |
| [11_GELISTIRME_DEVIR.md](docs/engineering/11_GELISTIRME_DEVIR.md) | `480fece59bbd6f8473112eeb0f77acc92c7a02c1` | 761 |
| [12_LA03_ZAMANLAMA_VE_KORUMA.md](docs/engineering/12_LA03_ZAMANLAMA_VE_KORUMA.md) | `733ef12d40ab01bdb2d09fc22e221f0ee55bcb32` | 1450 |
| [13_LA03_TEST_KANITI.md](docs/engineering/13_LA03_TEST_KANITI.md) | `5454cfe5292fcb629cb1de8f8fff836ba5d6f327` | 917 |
| [14_LA03_DEVIR.md](docs/engineering/14_LA03_DEVIR.md) | `b5dbb70dc502b18b35cc6238d169db9f5f358f96` | 750 |
| [15_LA04_MUHENDISLIK.md](docs/engineering/15_LA04_MUHENDISLIK.md) | `5596df1885b7458774cd28c529f070cdc69f011c` | 1395 |
| [16_LA04_TEST_KANITI.md](docs/engineering/16_LA04_TEST_KANITI.md) | `2a79f2817f97303ee122fb3f94ea09410798ccbd` | 1583 |
| [17_LA04_DEVIR.md](docs/engineering/17_LA04_DEVIR.md) | `f6ba3833fed54c22de7c0c2f782b31f0dfb1a763` | 860 |
| [18_LA05_PROTOKOL_MUHENDISLIGI.md](docs/engineering/18_LA05_PROTOKOL_MUHENDISLIGI.md) | `91881128c830886d8b8929f02a63d752b63f3a8b` | 1776 |
| [19_LA05_TEST_KANITI.md](docs/engineering/19_LA05_TEST_KANITI.md) | `768a396fc779930ab99724c0f6ce06676b1be31c` | 1354 |
| [20_LA05_DEVIR.md](docs/engineering/20_LA05_DEVIR.md) | `047e9e1f9ce4d4824b2b75bca587c1081260f3e2` | 1065 |
| [21_LA06_R1_MUHENDISLIK.md](docs/engineering/21_LA06_R1_MUHENDISLIK.md) | `38acb858966cbe0df582455535021b393fa45e10` | 3238 |
| [22_LA06_TEST_PLANI.md](docs/engineering/22_LA06_TEST_PLANI.md) | `1174b5a244848fbfb1ae970b14f576c1fc8ad140` | 1820 |
| [23_LA06_PCB_YERLESIM.md](docs/engineering/23_LA06_PCB_YERLESIM.md) | `9520a23a2f083cd759feb9733f26ce9596578d30` | 882 |
| [24_LA06_DEVIR.md](docs/engineering/24_LA06_DEVIR.md) | `f3cabbcc76e636f1270ac67cf43200900776a566` | 814 |
| [25_LA07_R2_MUHENDISLIK.md](docs/engineering/25_LA07_R2_MUHENDISLIK.md) | `2287377ae152536157b8d3f089649c3993b50c51` | 2949 |
| [26_LA07_MECHANICAL_TEST.md](docs/engineering/26_LA07_MECHANICAL_TEST.md) | `68b53a50863c66f4cfd7d38f42b6bc0a082d31e3` | 2156 |
| [27_LA07_DEVIR.md](docs/engineering/27_LA07_DEVIR.md) | `220e074f352169ea8c91e93a54ac4d6c9ef8bcae` | 939 |
| [28_LA08_RISK_VE_KABUL.md](docs/engineering/28_LA08_RISK_VE_KABUL.md) | `3e2151e407b67cf150cd67145de9ca3b6260b7ea` | 1636 |
| [29_LA08_TEST_KANITI.md](docs/engineering/29_LA08_TEST_KANITI.md) | `980d0c9af2e25f3176dc408d9519daebd5eaac15` | 2098 |
| [30_LA08_DEVIR.md](docs/engineering/30_LA08_DEVIR.md) | `180220c8443b82581a29e9cc4f01cde33c91e605` | 795 |
| [31_LA08R2_TEST_DEVIR.md](docs/engineering/31_LA08R2_TEST_DEVIR.md) | `e943059b25e11e710bc73a431008ffae4353e9f4` | 1388 |
| [32_LA08R3_TEST_DEVIR.md](docs/engineering/32_LA08R3_TEST_DEVIR.md) | `04f3288917f002630d1cb282e821a29d34083d5d` | 2763 |
| [33_LA08_CLOUD_TOOLCHAIN.md](docs/engineering/33_LA08_CLOUD_TOOLCHAIN.md) | `635b134eb3afc833f52cd96dab25862d3321fa48` | 1334 |
| [34_LA08_CLOUD_RUN1.md](docs/engineering/34_LA08_CLOUD_RUN1.md) | `4596b33f7d56a1f5c689f1c88fffaadc49746b7e` | 1361 |
| [35_LA08_CLOUD_RUN2.md](docs/engineering/35_LA08_CLOUD_RUN2.md) | `0fc0d4eca750648039e14c33e3c64b2cf03befb6` | 1488 |
| [36_LA08_CLOUD_RUN3.md](docs/engineering/36_LA08_CLOUD_RUN3.md) | `b9c37998427a002266a69a42679d56d73927e70b` | 1486 |
| [37_LA08_CLOUD_RUN4.md](docs/engineering/37_LA08_CLOUD_RUN4.md) | `882d11e60298399f2dbcd9a1bcdca8ae3bece766` | 1863 |
| [38_LA08_CLOUD_RUN5.md](docs/engineering/38_LA08_CLOUD_RUN5.md) | `6aa5039c5a225b36c5a1521c37f236582619e727` | 2019 |
| [39_LA08_PHYSICAL_INTERFACES.md](docs/engineering/39_LA08_PHYSICAL_INTERFACES.md) | `e49d853b52331f13b86b72f0f0a6378bb87d3412` | 1120 |
| [40_LA08_CLOUD_RUN6.md](docs/engineering/40_LA08_CLOUD_RUN6.md) | `7619658a5a254cd1988fcc0691980e1884ef1fd8` | 2532 |
| [41_LA08_LOGIC_ROUTING.md](docs/engineering/41_LA08_LOGIC_ROUTING.md) | `9cd2836d858f9e4906bdb32b58410cff1a729e17` | 1529 |
| [42_LA08_CLOUD_RUN7.md](docs/engineering/42_LA08_CLOUD_RUN7.md) | `c381da40b0bc4478bfe7733dbeb7f785706d53b6` | 3498 |
| [43_LA08_R5_POWER_AND_PHYSICAL.md](docs/engineering/43_LA08_R5_POWER_AND_PHYSICAL.md) | `d867488a1947750bb0c624eeafd4cfff0c437d09` | 3282 |
| [44_LA08_CLOUD_RUN8.md](docs/engineering/44_LA08_CLOUD_RUN8.md) | `4ec41f39787f4d63019e7afdfc91958db95b3ee3` | 3502 |
| [45_LA08_R6_PROTECTION.md](docs/engineering/45_LA08_R6_PROTECTION.md) | `1c5d89ae883d0d4a636e20ac4db889a2ed301676` | 4803 |
| [46_LA08_R7_TR.md](docs/engineering/46_LA08_R7_TR.md) | `e5a1ce8fdf43c8a8683db941ef1ca9e7d855de65` | 4372 |
| [47_LA08_R8_TR_DUAL_LIMIT.md](docs/engineering/47_LA08_R8_TR_DUAL_LIMIT.md) | `46a5451282ae9b40df08172f83035b6b94e062db` | 3798 |
| [48_LA08_R9_SIMULATION.md](docs/engineering/48_LA08_R9_SIMULATION.md) | `0c01f2957ab02121013f3217a8f05f81370eabe2` | 2590 |
| [49_LA08_CLOUD_RUN9.md](docs/engineering/49_LA08_CLOUD_RUN9.md) | `6d68ee31bfff0e4a280dd763a6bdae693ed14c85` | 4345 |
| [50_LA08_R10_SPLIT_BIAS.md](docs/engineering/50_LA08_R10_SPLIT_BIAS.md) | `917641ff7d3b2a89d15679de8d104341c2c5531c` | 3459 |
| [51_LA08_CLOUD_RUN10.md](docs/engineering/51_LA08_CLOUD_RUN10.md) | `94bfa51be454724fe836584b49c57763d03e841f` | 4270 |
| [52_LA08_R11_CALIBRATED_WINDOW.md](docs/engineering/52_LA08_R11_CALIBRATED_WINDOW.md) | `27674e4ce0932621721b3333e8da8580ee1ca548` | 3673 |
| [53_LA08_R12_DYNAMIC_GUARD.md](docs/engineering/53_LA08_R12_DYNAMIC_GUARD.md) | `644c40b94925d5905ac6dfa335a017b2a067c033` | 6179 |
| [54_LA08_R13_FIXED_REARM.md](docs/engineering/54_LA08_R13_FIXED_REARM.md) | `fda14743ec9251adc5aa1e5a900b5783b699eb94` | 5952 |
| [55_LA08_R14_SERVICE_ISOLATION.md](docs/engineering/55_LA08_R14_SERVICE_ISOLATION.md) | `a5a2e9c5e015bc283caf2a6b5244b8f219417b7d` | 4333 |
| [56_LA08_R15_UV_GUARD.md](docs/engineering/56_LA08_R15_UV_GUARD.md) | `8d4d045ed88da25bcb5e672c969a8e105623cf88` | 4572 |
| [57_LA08_R16_WINDOW_RAW_GUARD.md](docs/engineering/57_LA08_R16_WINDOW_RAW_GUARD.md) | `ed25a7e4cd52410b1fd733bbc1423b350d96f0ad` | 7046 |
| [58_LA08_R17_IOFF_BUFFER.md](docs/engineering/58_LA08_R17_IOFF_BUFFER.md) | `f30726f9ac1fa8cf7297296771090d71d55657a6` | 7414 |
