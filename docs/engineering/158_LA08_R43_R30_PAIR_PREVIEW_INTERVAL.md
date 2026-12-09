# 158 — LA08-R43-R30: çift ortak nominal imleç ve gözlenen aralık
2026-12-09 — hedefli yazılım kabulü PASS; nihai/fiziksel kabul değil.

## TESPİT ET
M1.93 canlı HEAD b0f2d6f175108c2303b99741df12298c67fa85e3, tree 7e0b555bbd89adfde877a1e16dfc08125ad707ac, parent 71c60a7bda7315288bd33a041f51e0119810a43e,539 kaynak. AGENTS, ürün standardı,157 eksiksiz okundu; M1.93 98823 karakterli manifesto önceki M1.92 ile bütün satırlarda karşılaştırıldı, değişen içerik okundu, önceki okunmuş değişmeyen içerik korunur. Bütün eski bağımsız belgelerin yeniden okunduğu iddia edilmez. R29 fiziksel ZIP 196724 bayt SHA256 0981411f8ef47f13cd11cb2295436b76e27f3c736d1e1d5a1a547ea6991aec1a,75 CRC/74 manifest, gerçek mount file_00000000c9d48243b2a1b44633ec7d56, /tmp/la30 içine açıldı. 42 host Python Git blob kimlikleri pinned canlı tree ile eşleşti. R29-preview.png SHA256 e95db1c8e6c0754bfccaf3e1c9f1e1bc498fbf62b4e0c0bc7db6dff519e1fe55 korunur. Eski kaynak aktarımı yok. Actions salt okunur10 run/10 attempt,0 active,workflow active.
R29 tek imleç ile gerçek nominal örnek okuma sağlıyordu; iki konum arasındaki gözlenen süre, uçların bilinirliği ve kapsama ayrımı yoktu.

## ÜRET — GELİŞTİR
Mevcut panelde I · Pembe/Pink ve II · Mor/Violet seçimleri; mevcut tıklama/sürükleme, +/- büyük nominal period ve İmleci sil / Clear cursor yalnız seçili imlece uygulanır. Başlangıç seçimi I, iki imleç de boş. Her plotta I ve II kendi renk/deseninde eşnominal konum; aralık mor üst çizgiyle belirtilir (gözlenen veri olduğu iddiası değil). I/II için sayfa, özgün sample tick, nominal sample konumu, fiziksel A/B kanal seviyeleri ve periyot; örnek arası yeni örnek yok. İmleç II bağımsız seçilebilir, I temizlendiğinde II kalır. İki imlecin nominal farkı II−I işaretli; seçili [min(I,II),max(I,II)) aralığının her kaynak için gerçek runs ile kesişim toplamı observed_us. GAP (LOST harici gözlenmeyen/sayfa dışı), LOST (terminal LOST olan son sayfada son gözlenen sınırdan sonraki kesişim) ayrı süreler; observed+GAP+LOST=abs(II−I). Kapsama yalnız pozitif aralık, iki uçta gözlenmiş sample ve sıfır eksik süre ile kesintisiz; aynı konum ayrı, uç UNKNOWN ayrı. Örneğin 0..600 µs tüm yarı açık aralık gözlenmiş olsa da LOST sınırında 600 µs endpoint UNKNOWN olduğu için continuous false. Bu ihtiyatlı kapsam tanımı, renk ve rol seçimi teknik tasarım kararlarıdır. Kesintisiz kapsama fiziksel sinyalin her an bilinmesi veya tolerans kabulü değildir. Farklı fiziksel grupta kıyas yok; kaynak başına bağımsız aralık bilgisi. R28 ortak viewport/fit imleçleri değiştirmez, dış konum etiketi kalır; hesap doğrulanmış fit snapshot üzerinden, görünür alt pencereyle sınırlı değil. R26 aynı raporda gerçek navigasyon iki imleci ve seçili rolü korur. Yeni seçim, reverify, hata/iptal/clear temizler. Her imleç değişiminde iki kaynak ve rapor signature guard; tam hash her harekette yeniden taranmaz. R25 geçici yollar, mevcut R29 tek imleç API/işlevi, R19 bounded layout, R8/R21 ve ana dalga imleç/zoom, ham dosya/hafıza/tolerans/şemalar korunur. Yeni bağımsız ekran, otomatik arama/tolerans, fiziksel emniyet/nedensellik iddiası yok.

| Yol | Bayt | Git blob | SHA256 |
|---|---:|---|---|
| host/wave_pair_preview.py |9727|b6a8e9de7d54d2b2ddf8bd76b74ec71d5c42d965|72a4be427dec6c266e8e76595a95ad9be40e7e72727a6aed3628d31b04af7c7e|
| host/wave_pair_report_review_gui.py |20680|43b655ab9af4901f62c96993c1da09d012894db4|bb8837036a9c55ec7fe1ba2713edfcbe296d937afd8aa4c06c2d85ea1dedbb47|
| host/test_wave_pair_preview_interval.py |9581|c723d8e82cf8b5dd1cfa7207bcb545c1234c5083|d597b967ccdb1ad932964508c80cac3843d6b1ac968855b317505698554c5051|
3/3 fiziksel ve connector blob eşit. 40/42 önceki host Python birebir,2 değişen,1 yeni. Review core73f15e4cc7680eac3ff08e56f88748ab8aba2e96 ve bookmark GUI a42e9333dc203d876e40919a0c757f26d4d7f2d0 değişmedi.

## DOĞRULA
Python3.13.5, gerçek Tk/Xvfb LA05App/ProtocolWorkbench, sentetik LA04 kayıtları, gerçek SessionIndex/R23 writer/R25 doğrulama. Dosya seçici ve onay kontrollü test girdileri.
`cd host; xvfb-run -a python -B -m unittest -v test_wave_pair_preview_interval`
r30-first.log SHA256 b31e62a052b905636f27465f7e46cc7a439d9e26f2326cf95ea03013ab72e5b2
```
test_native_dual_cursor_both_languages (test_wave_pair_preview_interval.IntervalTests.test_native_dual_cursor_both_languages) ... ok
test_observed_interval_and_unknown_endpoints (test_wave_pair_preview_interval.IntervalTests.test_observed_interval_and_unknown_endpoints) ... ok

----------------------------------------------------------------------
Ran 2 tests in 1.590s

OK
```
`cd host; xvfb-run -a python -B -m unittest -v test_wave_pair_preview_cursor.PreviewCursorTests.test_native_shared_cursor_both_languages test_wave_pair_preview_zoom.PreviewZoomTests.test_native_shared_zoom_both_languages test_wave_pair_report_navigation.ReportNavigationTests.test_native_report_navigation_both_languages test_wave_pair_compare_integration.PairComparisonIntegrationTests.test_native_bounded_memory_layout_and_cancel`
r30-affected.log SHA256 d8aee6c66d6fab6d1a47b09507460577e205a4ad461e0028587e227852c7f8fc
```
test_native_shared_cursor_both_languages (test_wave_pair_preview_cursor.PreviewCursorTests.test_native_shared_cursor_both_languages) ... ok
test_native_shared_zoom_both_languages (test_wave_pair_preview_zoom.PreviewZoomTests.test_native_shared_zoom_both_languages) ... ok
test_native_report_navigation_both_languages (test_wave_pair_report_navigation.ReportNavigationTests.test_native_report_navigation_both_languages) ... ok
test_native_bounded_memory_layout_and_cancel (test_wave_pair_compare_integration.PairComparisonIntegrationTests.test_native_bounded_memory_layout_and_cancel) ... ok

----------------------------------------------------------------------
Ran 4 tests in 8.372s

OK
```
2 yeni+4 etkilenen 6/6 benzersiz metod,9.962s. Yeni gerçek LOST kayıt: -299..599 898us continuous;0..600 600us observed ama uç UNKNOWN;300..1000 300us observed+400 LOST; ters yön −700, tamamen LOST, eşit konum, invalid tip/sınır, GAP, farklı grup. Gerçek TR/EN ikinci role tıklama, ayrı +/- ve clear, eşit/ters konum, iki plot çizgisi ve aralık, pan dışına çıkma/fit, taşınmış kaynak, R26 dönüşte imleç/rol korunumu, kaynak değiştiğinde temizleme, reverify, ham dosya/ana dalga/hafıza/politika korunumu. İlk hedefli kabulden sonra ürün kodu değişmedi. Tam suite/Windows/COM/fiziksel NOT_RUN; etkilenmeyen geçmiş testler tekrar edilmedi.
R30-preview.png 55488 bayt SHA256 80f6dc6550e17fdd2a7ce378fabed14bb49860d430bc04d5f65310bb746d78e5; gerçek PairReportReviewPanel standalone harness, doğrulanmış sentetik LA04, I=-650/II=350us, nominal+1000us, ref observed650/GAP350 ve uç UNKNOWN, aday observed1000/continuous. Görsel incelendi ve `xvfb-run -a -s '-screen 0 1280x1100x24' python -B visual_r30.py R30-preview.png` ile ikinci üretim byte equal. visual_r30.py SHA256 8661bf7aebc30b54e4f2975b5e5f895501a26551ccd7e81955956ad6d9f72d17. Pillow yalnız görsel kanıt bağımlılığı.

## TESLİM ET
Fiziksel ZIP LA08-R43-R30-Native-Checkpoint.zip file_00000000c71882438dd0c6d7d511603c,256925 bayt SHA256 86eac06f9df3d39696c309d7c791283136e460d79006ed5954ae0c8382c02577,82 CRC/81 manifest, bağımsız extract ve tüm hash/bayt PASS.43 host Python, önceki C01 patch/test,19 eski+2 yeni log, eski README/visual/PNG ve tarihsel manifestler, yeni README_R30/visual_r30/PNG. Tarihsel manifestler özgün revizyonlarına ait; güncel dosyalar için MANIFEST.sha256. /tmp/la30 veya fiziksel ZIP'i kullan. Tam repo değil; main/Library'ye ZIP/PNG yükleme yok, kaynak/test/kılavuz/devir ve kanıt özetleri main'de. İlk connector blob çağrısı fazladan ref parametresi nedeniyle reddedildi; doğru şemayla aktarım ve fiziksel blob eşitliği sağlandı, main o hatalı çağrıda değişmedi.
R21–R29,145–157 bütün tarihsel PASS,ÜRÜN01–05,P03 50/50 commit,24 ZIP/22 benzersiz,1019 CRC/997 manifest,45957/47628 özgün bayt korunur. R10–R14 ve tam Run10 PERSISTENCE_OPEN,21 Aralık2026 süre engeli,G0 PARTIAL,G1 BLOCKED,G2 OPEN. TESPİT ET → ÜRET → GELİŞTİR → DOĞRULA → TESLİM ET, %70/%20/%10 planlama hedefi. WORK KULLANMA, Work moduna yönlendirme yapma. Actions/Library/PCB/üretim/diğer proje/otomasyon yasak. Yalnız main expected-HEAD force:false [skip ci]. R30 hedefli kapsam tamamlandı. Önerilen R31: çift imleç aralığında her kaynak ve gerçek fiziksel A/B kanalı için gözlenen HIGH/LOW nominal sürelerini ve UNKNOWN süresini ayrı göster, gözlenen süreyle sınırlı duty oranı ve kesintisiz/eksik kapsama açıkça ayrılır; sıfır observed sürede oran UNKNOWN, farklı fiziksel grupta kıyas yok. Aynı kanalı iki defa farklı ölçüm gibi toplama yok, yeni pencere/otomatik tolerans yok. R30 çift imleç ve bütün mevcut davranışlar korunur; yeni kapsam kullanıcı devam komutuyla. Kullanıcıdan teknik işlem isteme.
