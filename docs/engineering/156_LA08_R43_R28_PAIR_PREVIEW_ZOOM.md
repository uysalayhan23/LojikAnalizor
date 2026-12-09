# 156 — LA08-R43-R28: ortak nominal mini dalga zaman penceresi
2026-12-09 — hedefli yazılım kabulü PASS; genel ürün/fiziksel kabul değil.

## TESPİT ET
M1.91 canlı HEAD eedeb97ea128b978377675a55695bf9429ae4357,tree 4de77944c616cb8141dc667d28ce0c44955f97fd,parent 3720b104e3c55273eea9acee66735e4b35c689aa,535 kaynak. AGENTS, ürün standardı ve155 eksiksiz okundu. M1.91 manifestonun 97798 karakterlik canlı içeriği önceki M1.90 ile satır bazında karşılaştırıldı, değişen satırlar okundu; değişmeyen önceki okuma korunur, eski bütün bağımsız belgelerin yeniden okunduğu iddia edilmez.
R27 fiziksel ZIP 122709 bayt SHA256 934bb07446a3ecd231f338910a4c4b7b22aef55a58a708b4513676c883ac6b24,61 CRC/60 manifest PASS. Gerçek mount file_0000000005c48210848e09339359b040, /tmp/la28 içine açıldı;40 host Python Git blob kimliği canlı tree ile eşleşti. Eski kaynak aktarımı yok. Actions salt okunur10 run/10 attempt,0 active,workflow active.
R27 iki doğrulanmış gerçek segment önizlemesi vardı; sabit fit penceresinde yakın kenarlar aynı piksele düşebiliyor, gözlenen alt aralık bağımsız incelenemiyordu.

## ÜRET — GELİŞTİR
Mevcut Hafıza rapor paneline TR/EN Yakınlaştır + / Zoom +, Uzaklaştır − / Zoom −, sol/sağ ve Sığdır / Fit kontrol şeridi. İki plot için tek ortak integer nominal µs pencere. Inward yaklaşık yarı span, outward iki kat span, merkez korunarak kırpma; sol/sağ yarım span kaydırma; orijinal R27 fit aralığına clamp. En küçük span iki ölçümün büyük nominal period_us değeridir; alt-tick ölçüm çözünürlüğü iddiası yok. Fit özgün sınırları aynen geri getirir. Bu teknik tercihler kullanıcı belirtmediği adım/pencere kurallarıdır. Yeni veri araması, yeniden örnekleme, sayfa ötesi ekstrapolasyon yok. R27 doğrulanmış RAM modelinin gerçek runs/gaps aralıkları kesişimle kırpılır; özgün model değişmez. Marker pencere içindeyse gerçek tick konumunda, dışındaysa lane yanında ‹/›, çizgi komşu plot içine taşınmaz. A=0 ve nominal zaman, ortak eşzamanlı saat değildir. LOST ve taralı gözlenmeyen aralıklar, fiziksel CH/yön ve A/B özgün tick etiketleri korunur; farklı fiziksel grupta kıyas yok. Alt satırda gerçek ortak görünür başlangıç/bitiş/span ve her iki kayıtta gözlenen toplam interval süreleri, bu sürelerin tolerans kabulü olmadığı açık.
Kontroller ancak doğrulanmış sonuç ve worker/kapanış yokken etkin; sınırda etkisiz kontrol disabled. Her kullanıcı değişiminde R24 check_live ile rapor ve iki kaynak signature kontrolü, değişiklikte eski snapshot ve mini grafik temizlenir; her zoom için SHA256 yeniden taraması yapılmaz, anlık doğrulanmış RAM snapshot, canlı izleme değildir. R25 yeni seçim/clear/reverify/hata/iptal ile fit sıfırlanır; R26 aynı doğrulanmış preview verisi ile yeniden navigasyon başarılıysa mini viewport korunur. Farklı kayıt onayı mevcut, reddinde eski durum korunur. Ana dalga zoom'u bağımsız, ham kayıt, hafıza, tolerans, eski şemalar, R8/R21/R19 korunur. Yeni bağımsız pencere, otomatik arama/tolerans/fiziksel nedensellik/emniyet iddiası yok.

| Yol | Bayt | Git blob | SHA256 |
|---|---:|---|---|
| host/wave_pair_preview.py |6629|49aca2a524e6af118f1113eca42b5b1666649144|4799cf5d25123d9b1c7ed5bd1fd494513686f3f6674731dce08eba3869af64bc|
| host/wave_pair_report_review_gui.py |13726|4f7d8577e87c5a6a2c65e8770b09368aad2d928b|63014c843dfe61c69f2291403ce8c4209db4c773ae063672b9716602ceff4d3f|
| host/test_wave_pair_preview_zoom.py |9888|26172599c4835253fa048d8ccb1a038992067c62|c917b4bd2c262e82d02c82b53fdacb3a56448a57da4c5021698ce34a73a8d180|
3/3 fiziksel/connector bağımsız blob eşit. 38/40 eski host Python birebir,2 değişen,1 yeni. R27 review core73f15e4cc7680eac3ff08e56f88748ab8aba2e96, R26 bookmark GUI a42e9333dc203d876e40919a0c757f26d4d7f2d0 değişmedi.

## DOĞRULA
Python3.13.5, gerçek Tk/Xvfb LA05App/ProtocolWorkbench, sentetik LA04 recording, gerçek R23 writer, R25 geçici yollar ve R27 model. İlk komut test_wave_pair_preview_zoom: çekirdek PASS, native FAIL (farklı fiziksel grup raporunun ikinci özgün kaydı da taşınmış aday dosyasıydı, test fixture bu rapora geçici yolu vermiyordu). r28-first.log SHA256 a9efe5ed45fe8fec89a146309eace6abfb6eb7dd4e42e70c427b1a8f4679f835. Testte açık kaynak eşlemesi eklendi; ürün kodu ilk testten sonra değişmedi.
Son komut:
`cd host; xvfb-run -a python -B -m unittest -v test_wave_pair_preview_zoom test_wave_pair_preview.PreviewTests.test_native_preview_both_languages test_wave_pair_report_navigation.ReportNavigationTests.test_native_report_navigation_both_languages test_wave_pair_compare_integration.PairComparisonIntegrationTests.test_native_bounded_memory_layout_and_cancel`
r28-final.log SHA256 443f52ff7d513115a74ad011cccc880ce6edf806a698ce516208afa0cd03d4de
```
test_native_shared_zoom_both_languages (test_wave_pair_preview_zoom.PreviewZoomTests.test_native_shared_zoom_both_languages) ... ok
test_shared_window_real_lost_and_bounds (test_wave_pair_preview_zoom.PreviewZoomTests.test_shared_window_real_lost_and_bounds) ... ok
test_native_preview_both_languages (test_wave_pair_preview.PreviewTests.test_native_preview_both_languages) ... ok
test_native_report_navigation_both_languages (test_wave_pair_report_navigation.ReportNavigationTests.test_native_report_navigation_both_languages) ... ok
test_native_bounded_memory_layout_and_cancel (test_wave_pair_compare_integration.PairComparisonIntegrationTests.test_native_bounded_memory_layout_and_cancel) ... ok

----------------------------------------------------------------------
Ran 5 tests in 7.119s

OK
```
2 yeni+3 etkilenen 5/5 benzersiz metod. İlk PASS tekrar toplamına eklenmedi. Gerçek LOST fixture 100us periyot, fit -300..1600, minimum100us, sağ sınır1500..1600 tamamen gap ve sıfır runs, sol sınır -300..-200,250..800 kırpması gerçek run250..300/300..600, gap600..800. Uzaklaştırma tam fit ve özgün model equality, yanlış bounds/action reddi. Gerçek TR/EN mini fit -1000..600, zoom -600..200, pan -200..600, marker pencere dışı, ortak koordinat, gözlenen süre, R25 taşınmış yol, R26 onay reddi/kabul ve mini zoom korunumu, R8/R21 ve ana dalga zoom'u bağımsız, stale non-target signature ile sonuç temizliği, farklı grup, clear,800x600/1024x720 ana canvas >=150 ve section<=200/1/3, dosya byte equal, hafıza/politika korunumu.
R28-preview.png 800x225,23476 bayt SHA256 6ba03e299f975666af2573a61a081d5bb870e9957a303158b61fbd8e34bbe4c6; gerçek PairReportReviewPanel'in standalone harness içinden gerçek doğrulanmış sentetik kayıtlarla toolbar/canvas/alt satır capture, Pillow yalnız kanıt bağımlılığı. visual_r28.py SHA256 11d79d39e85a9b3fcdd180660d706521ea9b8683341464844e9e1f8a4b053a99 ile aynı PNG baytları yeniden üretildi ve görsel incelendi. Tam suite/Windows/COM/fiziksel NOT_RUN. Tamamlanan etkilenmeyen testler tekrar edilmedi.

## TESLİM ET
Fiziksel çalışma ZIP LA08-R43-R28-Native-Checkpoint.zip, gerçek file_00000000a05081f4914ffc9ea465b442,154184 bayt SHA256 6a0e1cb16ba00cee00846610c7d0e86d39a7e537384d0eed14707c1d2506e086,68 CRC/67 manifest, bağımsız extract ve tüm hash/bayt PASS.41 host Python, önceki özgün C01 patch/test,15 eski ve2 yeni log, R27 README/visual/PNG, MANIFEST_R27.sha256 özgün, yeni README_R28/visual_r28/PNG. /tmp/la28 veya ZIP'i kullan; eski kaynak aktarımı yok. Tam repo değil; ZIP/PNG main/Library'ye yüklenmez, gerçek ürün kaynak/test ve kanıt özetleri/kılavuz/devir main'de.
R21–R27,145–155 bütün tarihsel PASS,ÜRÜN01–05,P03 50/50 commit,24 ZIP/22 benzersiz,1019 CRC/997 manifest,45957/47628 özgün bayt korunur. R10–R14 ve tam Run10 PERSISTENCE_OPEN,21 Aralık2026 süre engeli,G0 PARTIAL,G1 BLOCKED,G2 OPEN. TESPİT ET → ÜRET → GELİŞTİR → DOĞRULA → TESLİM ET, %70/%20/%10 planlama hedefi. WORK KULLANMA, Work moduna yönlendirme yapma. Actions/Library/PCB/üretim/diğer proje/otomasyon yasak. Yalnız main expected-HEAD force:false [skip ci]. R28 hedefli kapsam tamamlandı. Önerilen R29: mevcut iki mini dalgada kullanıcı kontrollü ortak nominal zaman imleci, gerçek gözlenen fiziksel A/B kanal seviyeleri ve kaynak başına tick/nominal konum; gözlenmeyen aralıkta UNKNOWN, sahte kenar/sahte örnek yok. Aynı A=0 bağlamı ve grup ayrımı korunur. Ana dalga imleçleri, R28 viewport, R26 navigasyon, hafıza ve şemalar değişmez; yeni bağımsız ekran yok. Yeni kapsam kullanıcı devam komutuyla. Kullanıcıdan teknik işlem isteme.
