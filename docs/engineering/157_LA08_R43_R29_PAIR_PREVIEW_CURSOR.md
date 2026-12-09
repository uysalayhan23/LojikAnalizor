# 157 — LA08-R43-R29: ortak nominal mini dalga imleci
2026-12-09 — hedefli yazılım kabulü PASS; fiziksel/nihai kabul değil.

## TESPİT ET
M1.92 canlı HEAD 71c60a7bda7315288bd33a041f51e0119810a43e, tree b77924eecfa7a2372a4ad161c28960641c18d1a7, parent eedeb97ea128b978377675a55695bf9429ae4357,537 kaynak. AGENTS, ürün standardı,156 eksiksiz okundu. 98311 karakterli M1.92 manifesto önceki M1.91 ile satır bazında karşılaştırıldı, değişen içerik okundu; önceki okunmuş değişmeyen satırlar korunur. Eski bağımsız belgelerin yeniden okunduğu iddia edilmez.
R28 fiziksel ZIP 154184 bayt SHA256 6a0e1cb16ba00cee00846610c7d0e86d39a7e537384d0eed14707c1d2506e086,68 CRC/67 manifest PASS. Gerçek mount file_000000001ed08210b790af8e426a799e, /tmp/la29 içine çıkarıldı. 41 host Python blob kimliği pinned canlı tree ile eşleşti; eski aktarım yok. Actions salt okunur10 run/10 attempt,0 active,workflow active.
R28 ortak zaman penceresi var; iki gerçek ölçüm için aynı nominal konumda kayıtlı fiziksel kanal seviyeleri okunamıyordu.

## ÜRET — GELİŞTİR
R29 mevcut Hafıza rapor panelindeki iki grafikten birine tıklama/sürükleme ve İmleç − / Cursor −, İmleç + / Cursor +, İmleci sil / Clear cursor. Tek ortak integer nominal µs koordinatı; pembe kesikli iki eşlenik çizgi. A=0 her ölçüme bağımsız uygulanır, saat eşleme değil. Plot içi hit-test ve yarı açık [lo,hi) pencere, sağ uç hi-1; adım büyük nominal örnekleme periyodu. İmleç yokken +/- görünür sıfıra veya en yakın pencere sınırına konur; yeni seçim başlangıçta imleçsiz. Bunlar tasarım kararlarıdır. Her iki gerçek R27 runs aralığında kayıtlı state okunur: örnek tick=A+floor(u/T), örneğin nominal konumu=floor(u/T)*T, fiziksel A/B kanalları ve seviyeleri, sayfa ve periyot gösterilir. Nominal imleç örnek tick'inden ayrı; örnekler arasında yeni örnek/kenar üretilmez. Gözlenmeyen interval, sayfa dışı ve LOST son gözlenen sınırında tick/nominal/level UNKNOWN. Farklı fiziksel gruplarda kıyas yok; bağımsız kayıtlı seviyeler gösterilebilir. R28 zoom/pan/fit imlecin nominal konumunu değiştirmez; dışarıda çizgi gizlenir ve dışarıda etiketi gösterilir. Fit görünür çizgiyi geri getirir. R26 aynı raporun gerçek ölçüm navigasyonu imleci ve mini viewport'u korur. Reverify/yeni rapor/geçici yol değişimi/clear/hata/iptal sıfırlar. Her imleç kullanıcı işlemi rapor ve iki kaynağın check_live signature guard'ını kullanır; değişiklikte sonuç temizlenir; her imleçte yeniden tam hash taraması değil, doğrulanmış RAM snapshot. Ana dalga imleci/zoom, R8 marker, R21 profil, R25 fiili yollar, R19 bounded layout, hafıza, ham kayıt, tolerans ve eski şemalar değişmez. Otomatik arama/otomatik tolerans/yeni pencere/fiziksel nedensellik veya emniyet iddiası yok.

| Yol | Bayt | Git blob | SHA256 |
|---|---:|---|---|
| host/wave_pair_preview.py |8218|376a7673a4d6e877d6e3bd9d6f1cf1dda7814dc8|2695c6968db4ba84b3483f9dc7f8ce93febc6d009fc1c7b9fd2f0cf84d932ac2|
| host/wave_pair_report_review_gui.py |17417|05134ad28893183f0ee6e6e8348dd8e00874d81f|cb773a84cd92461ab46445449463b0ffb821e3b0663ed93d7e9399150c61333c|
| host/test_wave_pair_preview_cursor.py |9517|de3c75459a69dbb98688a4ad5c6115944adeb232|035ec5e012d7423af24050fb584f5b7d1c87be820f5493df77b88fabeb466882|
3/3 fiziksel/connector bağımsız blob eşit. 39/41 eski host dosyası birebir,2 değişen,1 yeni. Review core73f15e4cc7680eac3ff08e56f88748ab8aba2e96 ve R26 bookmark GUI a42e9333dc203d876e40919a0c757f26d4d7f2d0 değişmedi.

## DOĞRULA
Python3.13.5 gerçek Tk/Xvfb, LA05App/ProtocolWorkbench, gerçek R23 writer ve SessionIndex, sentetik LA04 kayıtları. Dosya seçici ve farklı kayıt onayı kontrollü test girdileri. 
`cd host; xvfb-run -a python -B -m unittest -v test_wave_pair_preview_cursor`
r29-first.log SHA256 d20877c5a73608bbcba3ef2f0c73baeef610ad6639ecec9241543f941583178b
```
test_native_shared_cursor_both_languages (test_wave_pair_preview_cursor.PreviewCursorTests.test_native_shared_cursor_both_languages) ... ok
test_recorded_tick_levels_and_unknown (test_wave_pair_preview_cursor.PreviewCursorTests.test_recorded_tick_levels_and_unknown) ... ok
Ran 2 tests in 1.931s
OK
```
`cd host; xvfb-run -a python -B -m unittest -v test_wave_pair_preview_zoom.PreviewZoomTests.test_native_shared_zoom_both_languages test_wave_pair_report_navigation.ReportNavigationTests.test_native_report_navigation_both_languages test_wave_pair_compare_integration.PairComparisonIntegrationTests.test_native_bounded_memory_layout_and_cancel test_wave_pair_preview.PreviewTests.test_native_preview_both_languages`
r29-affected.log SHA256 9ebc03bba54dad1ee01d03385bccc2202ab985fa0ff5b6c6df0634651bce350d
```
test_native_shared_zoom_both_languages (test_wave_pair_preview_zoom.PreviewZoomTests.test_native_shared_zoom_both_languages) ... ok
test_native_report_navigation_both_languages (test_wave_pair_report_navigation.ReportNavigationTests.test_native_report_navigation_both_languages) ... ok
test_native_bounded_memory_layout_and_cancel (test_wave_pair_compare_integration.PairComparisonIntegrationTests.test_native_bounded_memory_layout_and_cancel) ... ok
test_native_preview_both_languages (test_wave_pair_preview.PreviewTests.test_native_preview_both_languages) ... ok
Ran 4 tests in 7.487s
OK
```
2 yeni+4 etkilenen 6/6 benzersiz metod, toplam9.418s. İlk kabulden sonra ürün kodu değişmedi. Negatif konum -1us→tick3/-100us,0→tick4,299→tick6,300→tick7,599→tick9,600us LOST son gözlenen sınırında UNKNOWN ve1300 UNKNOWN. Geçersiz tip/sınır reddi,580/800/1024 plot eşit koordinat ve dış tıklama reddi. TR/EN gerçek LA05 Hafıza tıklama/sürükleme, UNKNOWN, örnek tick5/15, ortak çizgi, +/-100us, pan dışarıda, fit, R26 dönüşü ve taşınmış kaynak, stale non-target temizliği, farklı grup, clear ve ana dalga/R8/R21/ham dosya/politika/hafıza korunumu. Tam suite/Windows/COM/fiziksel NOT_RUN; etkilenmeyen testler tekrar edilmedi.
R29-preview.png 800x318,35258 bayt SHA256 e95db1c8e6c0754bfccaf3e1c9f1e1bc498fbf62b4e0c0bc7db6dff519e1fe55, gerçek PairReportReviewPanel standalone harness ile doğrulanmış sentetik LA04 kayıtlarından; -650us imleçte ref UNKNOWN, aday tick7/-700us CH1=1 CH8=1. Görsel incelendi. visual_r29.py SHA256 0d42dc066aceb2b93fc5fe7b8ee1284c6f734002f63783c850dc425fc8726706, `xvfb-run -a -s '-screen 0 1280x1024x24' python -B visual_r29.py R29-preview.png` ile birebir yeniden üretildi. Pillow yalnız görsel kanıt bağımlılığı.

## TESLİM ET
Fiziksel ZIP LA08-R43-R29-Native-Checkpoint.zip 196724 bayt SHA256 0981411f8ef47f13cd11cb2295436b76e27f3c736d1e1d5a1a547ea6991aec1a,75 CRC/74 manifest bağımsız extract/hash/bayt PASS.42 host Python; önceki C01 patch/test,17 eski+2 yeni log, eski README/visual/PNG ve tarihsel manifestler, yeni README_R29/visual_r29/PNG. Tarihsel manifestler özgün revizyona aittir, değişen güncel dosyalar için yeni MANIFEST kullanılır. /tmp/la29 veya fiziksel ZIP; tam repo değil, main/Library'ye ZIP/PNG yüklenmez. GitHub'a gerçek ürün/test/kılavuz/devir ve kanıt özetleri.
R21–R28,145–156 bütün tarihsel PASS,ÜRÜN01–05,P03 50/50 commit,24 ZIP/22 benzersiz,1019 CRC/997 manifest,45957/47628 özgün bayt korunur. R10–R14 ve tam Run10 PERSISTENCE_OPEN,21 Aralık2026 süre engeli,G0 PARTIAL,G1 BLOCKED,G2 OPEN. TESPİT ET → ÜRET → GELİŞTİR → DOĞRULA → TESLİM ET, %70/%20/%10 planlama hedefi. WORK KULLANMA, Work moduna yönlendirme yapma. Actions/Library/PCB/üretim/diğer proje/otomasyon yasak. Yalnız main expected-HEAD force:false [skip ci]. R29 hedefli kapsam tamamlandı. Önerilen R30: mevcut iki mini dalgada ikinci bağımsız ortak nominal imleç ile seçili iki konum arasındaki gerçek gözlenen süre ve kesintisiz örnek kapsaması; kaynak başına iki tick, işaretli nominal aralık ve UNKNOWN/gap/LOST açık ayrımı; kesintili aralıkta ölçülmüş kesintisiz süre iddiası yok, farklı fiziksel grupta kıyas yok. R29 tek imleç, R28 viewport, R26 navigasyon ve mevcut ana dalga/hafıza korunur. Yeni bağımsız ekran yok; yeni kapsam kullanıcı devam komutuyla. Kullanıcıdan teknik işlem isteme.
