# 159 — LA08-R43-R31: gözlenen nominal kanal HIGH/LOW süreleri
2026-12-09 — hedefli yazılım kabulü PASS; nihai/fiziksel kabul değil.

## TESPİT ET
M1.94 canlı HEAD a0d0921b5dc93233a744702966509af529694854,tree 68b03c60c44664daba76f9b95aff363fa788a010,parent b0f2d6f175108c2303b99741df12298c67fa85e3,541 kaynak. AGENTS, ürün standardı,158 tam okundu; M1.94 manifestonun 99319 karakterlik içeriği önceki M1.93 ile tüm satırlarda karşılaştırıldı, değişen satırlar okundu, önceki okunmuş değişmeyen içerik korunur. Eski bütün bağımsız belgelerin yeniden okunduğu iddia edilmez.
R30 fiziksel ZIP 256925 bayt SHA256 86eac06f9df3d39696c309d7c791283136e460d79006ed5954ae0c8382c02577,82 CRC/81 manifest PASS. /tmp/la31 içine restore;43/43 host Python Git blob/mode 100644 canlı tree eşit. Önceki kaynak aktarımı yok. R30 görsel SHA256 80f6dc6550e17fdd2a7ce378fabed14bb49860d430bc04d5f65310bb746d78e5 korunur. Actions salt okunur10 run/10 attempt,0 active.
R30 aralık kapsamı vardı; fiziksel kanal başına gözlenen HIGH/LOW süre ve gözlenen süreye oran yoktu.

## ÜRET — GELİŞTİR
Yeni inspect_levels(model,first,second) R30 inspect_interval sonucunu korur; sıralanmış iki nominal koordinatın yarı açık aralığı ile doğrulanmış gerçek runs kesişimleri alınır. Her kaynağın A/B fiziksel kanalları ilk rol sırasıyla tekilleştirilir; aynı kanal iki roldeyse AB etiketi ve tek satır. Bit state üzerinden HIGH süreleri integer µs toplamı; LOW=observed−HIGH, UNKNOWN=missing=GAP+LOST. HIGH+LOW+UNKNOWN=span, HIGH+LOW=observed; her kanal için HIGH oranı exact (HIGH,observed) tamsayı çifti veya observed=0 ise None. UI yüzdeye iki ondalıkla dönüştürür, sıfır paydada UNKNOWN. Bu gösterim seçimi teknik tasarım kararıdır. Gözlenmeyen aralık LOW sayılmaz, uç UNKNOWN ve eksik/aynı konum/kesintisiz kapsama durumu R30'dan korunur; örneğin tüm yarı açık aralık gözlenmiş olsa bile bilinmeyen bitiş örneğinde tam kapsama yok. GAP/LOST ayrı süreleri mevcut R30 satırında gösterilir. İki imleç olmadan yeni alan gizlidir; clear/hata/yeniden doğrulama ile temizlenir. Mevcut TR/EN nominal kanal süreleri başlığı ve kaynak başına fiziksel CH, A/B/AB, HIGH/LOW/UNKNOWN süre, HIGH/observed oran ve kapsam etiketi. Ayrı pencere veya grafik barı eklenmedi; gerçek UI okunabilir metinsel satır. Farklı fiziksel grupta kıyas yok; her kaynak bağımsız okunur. Viewport değişse de seçili tam nominal aralık hesaplanır; R26 aynı raporda navigasyon iki imleci ve sonuçları korur. R25 geçici yol, gerçek doğrulanmış RAM snapshot ve mevcut signature guard, R19 bounded layout, R8/R21 ve ana dalga imleçleri/zoom, ham veri/hafıza/tolerans/şemalar korunur. Fiziksel görev çevrimi kesinliği, interpolasyon, otomatik arama/tolerans, nedensellik/emniyet iddiası yok.

| Yol | Bayt | Git blob | SHA256 |
|---|---:|---|---|
| host/wave_pair_preview.py |11008|9d92acbf59c769fc1a9056c7c29579c5ed3a5394|8b09f6ceed800b3211554b343ba352f226788673cbbe9ce557cdc04fd18aed30|
| host/wave_pair_report_review_gui.py |22066|3f617923686c9a67f110e6661792fd8dc7e79d2f|589909b681568a9fb1eae4cbe70396d213078079bb74b2bd2d56203083c9a528|
| host/test_wave_pair_preview_levels.py |10071|4955ca2aa6896a114949f8cbb7598eb4629bd8b5|60d5ad1e2a6e629d59df10b2652ed21fbe1dae07563072528e9ec430e1ea61fe|
3/3 fiziksel ve connector blob eşit. 41/43 eski host Python birebir,2 değişen,1 yeni. Review core73f15e4cc7680eac3ff08e56f88748ab8aba2e96 ve bookmark GUI a42e9333dc203d876e40919a0c757f26d4d7f2d0 değişmedi.

## DOĞRULA
Python3.13.5 gerçek Tk/Xvfb LA05App/ProtocolWorkbench; sentetik LA04 gerçek SessionIndex/R23 writer/R25 inspection, dosya seçici ve onay kontrollü fixture.
`cd host; xvfb-run -a python -B -m unittest -v test_wave_pair_preview_levels`
r31-first.log SHA256 5460be2f9e1eb0378cf482abc301d9512ea107460d6dc820b403aa64ba573008
```
test_native_level_readout_both_languages (test_wave_pair_preview_levels.LevelTests.test_native_level_readout_both_languages) ... ok
test_nominal_levels_and_missing_coverage (test_wave_pair_preview_levels.LevelTests.test_nominal_levels_and_missing_coverage) ... ok

----------------------------------------------------------------------
Ran 2 tests in 1.780s

OK
```
`cd host; xvfb-run -a python -B -m unittest -v test_wave_pair_preview_interval.IntervalTests.test_native_dual_cursor_both_languages test_wave_pair_preview_cursor.PreviewCursorTests.test_native_shared_cursor_both_languages test_wave_pair_preview_zoom.PreviewZoomTests.test_native_shared_zoom_both_languages test_wave_pair_report_navigation.ReportNavigationTests.test_native_report_navigation_both_languages test_wave_pair_compare_integration.PairComparisonIntegrationTests.test_native_bounded_memory_layout_and_cancel`
r31-affected.log SHA256 20ae9bddebc911ec06c6f0a23ceb32ffc2ec254c0729bf3a4e5ea98997d42f30
```
test_native_dual_cursor_both_languages (test_wave_pair_preview_interval.IntervalTests.test_native_dual_cursor_both_languages) ... ok
test_native_shared_cursor_both_languages (test_wave_pair_preview_cursor.PreviewCursorTests.test_native_shared_cursor_both_languages) ... ok
test_native_shared_zoom_both_languages (test_wave_pair_preview_zoom.PreviewZoomTests.test_native_shared_zoom_both_languages) ... ok
test_native_report_navigation_both_languages (test_wave_pair_report_navigation.ReportNavigationTests.test_native_report_navigation_both_languages) ... ok
test_native_bounded_memory_layout_and_cancel (test_wave_pair_compare_integration.PairComparisonIntegrationTests.test_native_bounded_memory_layout_and_cancel) ... ok

----------------------------------------------------------------------
Ran 5 tests in 9.711s

OK
```
2 yeni+5 etkilenen 7/7 benzersiz metod,11.491s. İlk kabulden sonra ürün kodu değişmedi. Örnek -650..350us: ref CH1 H350/L300/U350, CH8 H50/L600/U350; aday CH1 H600/L400/U0, CH8 H300/L700/U0. Exact ratios350/650,50/650,600/1000,300/1000. Ters yön eşit süreler; aynı kanal AB tek satır, farklı grup; gerçek LOST fixture 0..600 gözlenen fakat uç UNKNOWN,300..1000 H300/LOST400; tamamen LOST/zero ratio None, aralık/type sınırı; toplam süre korunumu ve model değişmezliği. TR/EN native gizleme, iki imleç, dört yüzde, eksik/tam kapsam, zoom/pan/fit, R26 taşınmış kaynak navigasyonu, clear, kaynak değişikliği ile temizleme, R19, dosya byte equal. Tam suite/Windows/COM/fiziksel NOT_RUN; etkilenmeyen geçmiş kabul tekrar edilmedi.
R31-preview.png 800x542,77686 bayt SHA256 bcfd134c68e173583fd99bfef31b3c281e6259df468434ac494d9c9ece1a1439, gerçek PairReportReviewPanel standalone harness ve doğrulanmış sentetik LA04, görsel incelendi. visual_r31.py SHA256 ca56616f2bfde9e1886527be5649a5af2dfd83de153d5bd7f4c1f6203152f335; `xvfb-run -a -s '-screen 0 1280x1200x24' python -B visual_r31.py R31-preview.png` ikinci üretim byte equal. Pillow yalnız kanıt bağımlılığı.

## TESLİM ET
Fiziksel ZIP LA08-R43-R31-Native-Checkpoint.zip file_00000000f72c8243b61a6a305f20970a,334586 bayt SHA256 4671c3cfc2397d9a595a66980cf2ba06f12d1cc43df28f1418a420caae0eef79,89 CRC/88 manifest bağımsız extract/hash/bayt PASS.44 host Python, önceki C01 patch/test,21 eski+2 yeni log, önceki README/visual/PNG ve tarihsel manifestler, yeni README_R31/visual_r31/PNG; MANIFEST_R30 özgün eski manifest. Güncel MANIFEST.sha256 doğrulanır, tarihsel manifest eski revizyona aittir. /tmp/la31 veya ZIP kullan, tam repo değil. Main/Library'ye ZIP/PNG yüklemesi yok; gerçek kaynak, test, TR/EN kılavuz ve bu devir main'de.
R21–R30,145–158 bütün tarihsel PASS,ÜRÜN01–05,P03 50/50 commit,24 ZIP/22 benzersiz,1019 CRC/997 manifest,45957/47628 özgün bayt korunur. R10–R14 ve tam Run10 PERSISTENCE_OPEN,21 Aralık2026 süre engeli,G0 PARTIAL,G1 BLOCKED,G2 OPEN. TESPİT ET → ÜRET → GELİŞTİR → DOĞRULA → TESLİM ET, %70/%20/%10 planlama hedefi. WORK KULLANMA, Work moduna yönlendirme yapma. Actions/Library/PCB/üretim/diğer proje/otomasyon yasak. Yalnız main expected-HEAD force:false [skip ci]. R31 hedefli kapsam tamamlandı. Önerilen R32: mevcut çift imleçli gerçek segmentlerin seçili aralık içindeki gözlenen yükselen/düşen kenar sayıları, ilk/son gerçek kenar tick ve nominal zamanı, gap/LOST sınırından sahte geçiş üretmeden. Aynı fiziksel kanal tekilleştirilir; kenar sayısı eksik kapsamada alt sınır niteliğinde, frekans/PWM kesinliği veya otomatik tolerans yok. R31 süre/oran, R30 aralık ve bütün önceki ürün özellikleri korunur. Yeni kapsam kullanıcı devam komutuyla. Kullanıcıdan teknik işlem isteme.
