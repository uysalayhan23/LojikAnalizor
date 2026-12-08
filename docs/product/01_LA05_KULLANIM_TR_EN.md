# LA05 — Güncel kullanıcı kılavuzu / Current user guide
Sürüm kapsamı: R42-R1, ana kaynak host/gui_la05.py, 2026-12-08. Yazılım kullanımı, donanım üretim onayı değildir. Bu belge önceki kısa kılavuzları silmez.

## Türkçe
### 1. Başlangıç ve güvenlik
Öncelikle cihaz bağlamadan kayıt dosyalarıyla öğrenin. Güncel giriş host/gui_la05.py; Python/Tk ve canlı bağlantı için seri port desteği gerekir. Bu, çalışma ortamı açıklamasıdır; kullanıcı cihazına kurulum talebi değildir. Şebeke, RS232, izinsiz canlı endüstriyel bağlantı ve aday devreyi üretme yasaktır. R0, R2/R6 ve R19 adayının güç/konnektör yapıları farklıdır. Donanım için [revizyon dosyasına](02_DONANIM_REVIZYON_DOSYASI.md) bakın. Nominal 100 µs tick, gerçek ölçülmüş zaman tabanı veya minimum darbe garantisi değildir.
### 2. Kayıt ve ölçüm
- LA05 ana penceresinde LA04 Olay / Events menüsünü açın. Önceki LA02 kayıt işçisi çalışıyorsa durdurulmalıdır. Aç ile LA02/LA03/LA04 JSONL seçilir. Önceki/Sonraki ile sayfa değişir. Sol tık A, sağ tık B imlecini yerleştirir. CH kaynak ve hedef seçimi yapılabilir; delta t, frekans, duty, HIGH/LOW ve ilk yükselen kenar farkı gözlenen aralıklardan hesaplanır. Sonuç yoksa çizgi/boş gösterim bilinmeyen demektir.
- LA04 olay kaydı: yalnız uygun, fiziksel olarak kabul edilmiş tezgâh ve doğru LA04 firmware varsa COM, free/rise/fall ve CH seçilir; Olay kaydet ile yeni JSONL yolu seçilir; Durdur ile kayıt kapatılır. Var olan dosya ezilmez. Bu sürümde gerçek Windows/COM ve fiziksel kabul henüz tamamlanmadığından bu prosedür sahaya bağlanma izni değildir.
- LA02 blokları bağımsızdır; bloklar arasında sürekli sinyal varsayılmaz. LA03/04 gözlenen aralıklar üzerinden çalışır. LOST sonrası veri uydurulmaz; bozuk son satır/sequence hatasında yalnız doğrulanmış prefix kalabilir. INCOMPLETE/LOST/BLOCK GAP uyarıları silinmez.
### 3. Doğru analiz aracını seçme
| Gerçek menü adı | Kullanım amacı |
|---|---|
| Darbe ara / CSV | Kanal/seviye/süre araması; sonuç sayısı, istatistik, CSV ve gerçek gözlenen konum |
| Protokol çözümleme | 1–32 uygun bitişik sayfa; SPI mod ve bit sırası, I2C adres/ACK/NACK; LA02 ayrı |
| Kayıt geneli SPI/I2C | Uzun kayıtta işlem, uyarı, sayfalama, CSV |
| Kayıt geneli UART | Düşük hızlı nominal 8N1 arama ve rapor; 1–600 baud yazılım sınırı, gerçek donanım performansı değil |
| Kanal tepki süresi | Kaynak/hedef kenar, ilk gözlenen yanıt ve eksik/örtüşen gözlem |
| Çok adımlı sinyal sırası | Beklenen kenar sırası ve süre koşulları |
| Seviye koşulu | Seçili kanalların AND seviye koşulu ve gözlenen kalma süresi |
| Çoklu kural teşhisi | Birden fazla koşulun aynı kayıtta ayrı incelenmesi |
| Makine teşhis profilleri | Kaydedilen kural profili, farklı kayıt A/B karşılaştırması |
| Durum ve geçiş teşhisi | Seçili bit maskesindeki durumlar ve gözlenen yönlü geçişler |
| Referans geçiş teşhisi | Referans kayıttaki durum/kenar modeli, yeni çift ve yeni durum |
| Süre referansı ve sapma teşhisi | Tamamlanmış durum sürelerinden min/max/ortalama ve kısa/uzun sapmalar |
| Makine çevrim teşhisi | Elle belirlenen hex sıra, girişten girişe süre ve ilk sıra sapması |
| Referans çevrim öğrenme | Tek referans kayıttan farklı tamamlanmış çevrim sıraları ve süreleri |
| Çoklu kayıt çevrim referansı | 2–16 farklı referans kaydı, ayrı örnek ve kaynak desteği, özgün kayıttan yeniden doğrulama |

### 4. Cihaz bağlamadan gerçek uygulama örneği
Repo kökünden python host/make_training.py <boş-örnek-dizini> üç sentetik LA04 dosyasını yeniden üretir (kullanıcıdan komut çalıştırması istenmiyor; hazır örnekler ayrıca teslim edilir). Dosya başlıklarında origin=synthetic_training vardır; gerçek ölçüm değildir. Hedefi Aç ile seçin, Çoklu kayıt çevrim referansı ekranında referans_A.jsonl ve referans_B.jsonl seçin; CH1/CH2 açık, diğerleri kapalı (mask 03), başlangıç hex 00, asgari örnek 2, asgari farklı kaynak 2. Öğren, ardından Karşılaştır. Modeli Kaydet/Yükle; yeniden yüklenen modelde özgün kayıtlar doğrulanmadı uyarısı vardır. İki özgün kaydı yeniden seçip Kaynakları doğrula ile SHA ve yeniden hesaplanan model karşılaştırılır. Kaynak kanıtı sekmesinde tam SHA256, kayıt kapsamı, N ve varyantın kayıt başına katkıları bulunur.
Örnek tasarım beklentisi: referans A ve B'de 00 01 varyantı 3 tamamlanmış örnek/2 kaynak, 2–4 tick (200–400 µs); 00 03 varyantı 2 örnek/1 kaynak, destek yetersiz. Hedefte 00 01 5 tick uzun, 00 03 yetersiz kaynak desteği, 00 01 03 yeni sıra, bir başlangıcı belirsiz ve bir açık çevrim. Bu beklenen öğretici sonuçtur; bu tur uygulama GUI analizi yeniden koşulmadı. Üç dosya gerçek SessionIndex ile açılıp STOP ve gözlenen aralıklar doğrulandı. Teşhis sekmesinde kategori seçin, satırı seçin, İlk örnek/Son örnek/Kapanış ile gerçek sayfa ve imleci görüntüleyin; gözlenmemiş satıra navigasyon yoktur.
### 5. Hata giderme ve veri koruması
- Kayıt açılmıyorsa dosya türü, 65536 bayt satır sınırı, period_us ve LA04 sıra bütünlüğü kontrol edilir. Hatalı dosyayı düzeltmek için özgün kaydı ezmeyin.
- COM? uyarısı boş port alanı; gerçek COM ve donanım kabulü olmadan bağlantı denemeyin. Mevcut kayıt aracı çalışıyorsa aynı anda yeni teşhis açılmaz.
- Duplicate / aynı kayıt: farklı dosya adı aynı SHA256'yı farklı kaynak yapmaz. Eksik özgün kayıt doğrulamayı tamamlamaz. Model yükleme özgün kayıt doğrulaması değildir. Sonraki dosya değişikliği eski anlık doğrulamanın sürekli geçerli olduğu anlamına gelmez.
- Uzun/kısa süre gözlenen referans sınırına göre; fiziksel tolerans, gerçek makine arızası veya emniyet garantisi değildir. İlk/son gözlenmemiş süreyi kesin süre saymayın; nominal µs=tick×100.
- Kayıt değiştiyse sonuç anlık kayda bağlıdır; güvenli navigasyon reddedilebilir, yeniden analiz gerekir. Dosyalar üzerine yazılmaz; iptal önceki geçerli sonuçları koruyabilir. Açık işçi kapanana kadar ekran kapanışını bekler. Büyük kayıt indeksleme anında iptal sınırlıdır.

## English
Start offline with the three synthetic example recordings, not live field wiring. Launch host/gui_la05.py in an already provisioned runtime. Open LA04 Events, Open a recording, navigate Previous/Next, left/right click the waveform for A/B cursors, select source/target channels. Nominal tick = 100 µs, not calibrated timing. Record events is restricted to an appropriately qualified bench with matching LA04 firmware and COM; live Windows/COM and physical acceptance are open. Never use the historic wiring guide as a final R19 pinout. Do not fabricate or connect to mains or unqualified industrial signals.
Use Pulse search / CSV for measured intervals; Protocol decode for bounded contiguous pages, Recording-wide SPI/I2C and UART for whole-record results; Channel response timing, Multi-step signal order, Level rule, Multi-rule diagnosis and Machine diagnosis profiles for user-defined observed conditions; State and transition diagnosis and Reference transition diagnosis for state graphs; Dwell reference diagnosis for complete-state-duration envelopes; Machine cycle diagnosis for configured sequence and timing; Cycle reference learning for a single recorded reference; Multi-record cycle reference for distinct recording contributions.
For the offline example, open hedef.jsonl as the target, select referans_A.jsonl and referans_B.jsonl in Multi-record cycle reference. Enable CH1/CH2 only, anchor 00, minimum samples 2 and distinct sources 2. Learn, Compare. Expected by construction: 00 01 has 3 cycles across 2 sources, 2–4 ticks; 00 03 has 2 cycles in 1 source, insufficient source support. Target includes long, insufficient, novel, unknown-start and open-cycle categories. This round validated the actual SessionIndex format, not a new GUI analysis acceptance. Save and Load models; Verify sources selects every original recording and checks both hashes and recomputed statistics. Source evidence shows per-record contributions. Filter diagnosis and use First sample / Last sample / Closing entry to view observed waveforms. No observed coordinate for reference-only variants. Loaded models are unverified until source recomputation. Distinct hashes do not prove independent experiments. A reference envelope is not a physical tolerance or proof of a fault. LA02 blocks are discontinuous; LOST and incomplete observations never create extra samples. Never edit original evidence in place.


## R43 — Adım süreleri / Step timing
TR: Çoklu kayıt çevrim referansını açın, model öğrenin veya yükleyin. Adım süreleri düğmesinden özgün kaynakların tamamını ve farklı hedef kaydı seçin; Analiz et. Adım dağılımları sekmesinde varyant ve adım seçerek kaynak SHA256 katkısını inceleyin. Sapmalar sekmesinde Kısa/Uzun ve diğer durumları filtreleyin, satır seçip İlk örnek veya Son örnek ile kayıt dalgasına gidin. Δ mean referans ortalamasından tick farkıdır. Nominal tick 100 µs; aralık fiziksel tolerans değildir. Kaynak aralığı düğmesi eski salt okunur R42-R2 inceleyicisini açar. Özgün kayıt ve model değişmez.
EN: Open multi-record cycle reference, learn or load a model. Choose Step timing, select every original source and a different target, then Analyze. In Step distributions select a variant and step to inspect per-source SHA256 contributions. In Deviations filter Short/Long or other categories, select a row and use First/Last sample for the recorded waveform. Δ mean is the duration difference from the reference mean in ticks. Nominal tick is 100 µs; envelopes are not physical tolerances. Source envelopes opens the existing read-only R42-R2 inspector. Original recordings and models are not changed.
