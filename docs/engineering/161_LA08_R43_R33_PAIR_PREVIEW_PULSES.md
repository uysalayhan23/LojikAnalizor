# 161 — LA08-R43-R33: tam gözlenen nominal HIGH/LOW darbe genişlikleri
2026-12-09 — hedefli yazılım kabulü PASS; nihai/fiziksel kabul değil.

## TESPİT ET
M1.96 canlı HEAD fd9de0014c49bd4f9945437ad84e69bd4783ada4,tree 450444262b68433348fb25288a8b404aae9ef355,parent f1f5790c27e0b0e5d7c9d6f6d9bd0a551a1373c0,545 kaynak. AGENTS, ürün standardı,160 eksiksiz okundu; M1.96 manifestonun 100378 karakterlik içeriği önceki M1.95 ile satır bazında tamamı karşılaştırıldı, değişen içerik okundu, önceki okunmuş değişmeyen içerik korundu. Bütün eski bağımsız belgelerin yeniden okunduğu iddia edilmez.
R32 fiziksel ZIP 432925 bayt SHA256 6873c76e3c3451f91a98ef05e86982c13c3fa4314cb2c033758661402f9fb140,97 CRC/96 manifest PASS. Gerçek mount /mnt/data/LA08-R43-R32-Native-Checkpoint.zip, /tmp/la33 içine açıldı,45/45 host Python Git blob ve tree mode100644 eşleşti. Eski kaynak aktarımı yok. Actions salt okunur10 run/10 attempt,0 active.
R32 gerçek kenar sayımı sağlıyordu; seçili aralıktaki tam HIGH/LOW darbelerin ayrı sayısı, genişliği, min/max ve özgün tick sınırları eksikti.

## ÜRET — GELİŞTİR
inspect_pulses(model,first,second) R32 inspect_edges sonucunu korur. Yalnız doğrulanmış sayfa-local runs üzerinden bitişi başlangıca eşit komşu gözlem aralıkları kesintisiz bloklara birleştirilir. R32 özgün geçişlerinden aynı fiziksel kanalın [min(I,II),max(I,II)) içindeki birbirini izleyen zıt yönlü gerçek kenarları alınır. İki kenar aynı kesintisiz blok içinde, kapanış kenarı gözlenen aralık içinde ve pozitif süre ise tam darbe. Rising→falling HIGH, falling→rising LOW; bitiş nominal eksi başlangıç nominal, özgün tick çifti ile (start_tick,end_tick,width_us). GAP, LOST, ayrı sayfa/LA02 frame, yarım darbe veya üst sınırdaki kapanış dahil edilmez. R32 sol fit sınırında gerçek kenar korunur. Fiziksel A/B/AB kanalı tekilleştirilir. Her kanal ve seviye için count, shortest, longest, tüm kabul edilmiş pulse tuple'ları RAM'de; eşit ekstremde kronolojik ilk pulse seçilir; sıfır pulse min/max UNKNOWN. Ters imleç sırası yalnız signed_us işaretini değiştirir, genişlikler ve kronolojik kenar sırası değişmez. Bu yarı açık aralık ve eşit ekstrem kuralı teknik tasarım kararıdır. Fiziksel örnekleme arası olaylar bilinmez; tam gözlenen darbe fiziksel PWM/frekans/tolerans kesinliği değildir. Eksik kapsamda yalnız tamamlanmış gözlenen darbeler raporlanır; farklı fiziksel gruplarda kıyas yok.
Yeni TR/EN Tam gözlenen nominal darbeler alanı mevcut Hafıza panelinde; fiziksel kanal başına HIGH/LOW count/min/max ve iki özgün tick, mevcut kapsama etiketi. Tam pulse listesi RAM modelinde, UI özet gösterir; yeni bağımsız pencere yok. İki imleç olmadan veya hata/clear/reverify sonrası alan gizlenir. Zoom/pan/fit ve aynı doğrulanmış R26 navigasyon aralığı ve sonucu korur. R32 kenar sayımı, R31 süre/oran, R30 GAP/LOST, R29 tick, R28 viewport, R27 gerçek segmentler, R25 geçici yol, R19 bounded kaydırılabilir Hafıza alanı, R8/R21, ana dalga/ham kayıt/hafıza/tolerans/şemalar korunur. Otomatik arama/tolerans, fiziksel nedensellik/emniyet iddiası yok.

| Yol | Bayt | Git blob | SHA256 |
|---|---:|---|---|
| host/wave_pair_preview.py |14660|aeead66a9ecac9299da7ae279e5b734691b33001|67a4a3fca7708bf061faeb54e7846c8b457dae9c34151b2c4d78f0af16caae43|
| host/wave_pair_report_review_gui.py |25321|4bf8c155ac3f3b184edef20145e3f35bec834b46|c91dc39042a920130fb5d0082fd5aa22cd9638251ee0ea3ce0c0caa1b14cd9a2|
| host/test_wave_pair_preview_pulses.py |11578|698232a6de5776b7ba3936ff5d6abb86b5c287b6|7dc7eb49d068c23bd8ddd032d5b68791890b0be5d04eccb6c38991b4b4128655|
3/3 yerel ve connector blob eşit. 43/45 eski host Python birebir,2 değişen,1 yeni. Review core73f15e4cc7680eac3ff08e56f88748ab8aba2e96 ve bookmark GUI a42e9333dc203d876e40919a0c757f26d4d7f2d0 değişmedi.

## DOĞRULA
Python3.13.5 gerçek Tk/Xvfb LA05App/ProtocolWorkbench, sentetik LA04/LA02 kayıtları ile gerçek R23 writer/SessionIndex/R25 inspection. Dosya seçici ve onay fixture; ayrı yapay gap RAM modeli yalnız kesinti koruması testi için, özgün ölçüm gibi sunulmaz.
`cd host; xvfb-run -a python -B -m unittest -v test_wave_pair_preview_pulses`
r33-first.log SHA256 645724a3a6361ece39c6a9406f1fe280741a45b9a4ddec077a5dce20de2cc7db
```
test_complete_pulses_and_extrema (test_wave_pair_preview_pulses.PulseTests.test_complete_pulses_and_extrema) ... ok
test_gap_lost_and_page_exclusion (test_wave_pair_preview_pulses.PulseTests.test_gap_lost_and_page_exclusion) ... ok
test_native_pulse_readout_both_languages (test_wave_pair_preview_pulses.PulseTests.test_native_pulse_readout_both_languages) ... ok

----------------------------------------------------------------------
Ran 3 tests in 1.362s

OK
```
`cd host; xvfb-run -a python -B -m unittest -v test_wave_pair_preview_edges.ObservedEdgeTests.test_native_edge_readout_both_languages test_wave_pair_preview_levels.LevelTests.test_native_level_readout_both_languages test_wave_pair_preview_interval.IntervalTests.test_native_dual_cursor_both_languages test_wave_pair_report_navigation.ReportNavigationTests.test_native_report_navigation_both_languages test_wave_pair_compare_integration.PairComparisonIntegrationTests.test_native_bounded_memory_layout_and_cancel`
r33-affected.log SHA256 b45af304772e2cc76a439db9639f44b67c806123873e9b13048d6b46c8ab8417
```
test_native_edge_readout_both_languages (test_wave_pair_preview_edges.ObservedEdgeTests.test_native_edge_readout_both_languages) ... ok
test_native_level_readout_both_languages (test_wave_pair_preview_levels.LevelTests.test_native_level_readout_both_languages) ... ok
test_native_dual_cursor_both_languages (test_wave_pair_preview_interval.IntervalTests.test_native_dual_cursor_both_languages) ... ok
test_native_report_navigation_both_languages (test_wave_pair_report_navigation.ReportNavigationTests.test_native_report_navigation_both_languages) ... ok
test_native_bounded_memory_layout_and_cancel (test_wave_pair_compare_integration.PairComparisonIntegrationTests.test_native_bounded_memory_layout_and_cancel) ... ok

----------------------------------------------------------------------
Ran 5 tests in 8.859s

OK
```
3 yeni+5 etkilenen=8/8 benzersiz metod,10.221s. İlk ürün kabulünden sonra ürün/test kodu değişmedi. Örnek -650..350us ref her iki kanalda0 tam pulse; aday CH1 LOW tick10→14=400us ve CH8 LOW tick10→17=700us. Sol fit kenarı dahil, üst sınırdaki kapanış hariç, ters/sıfır aralık ve geçersiz tip/sınır. Ayrı değişken genişlik LA04: HIGH tick4→6=200,9→14=500,17→19=200us; LOW6→9=300,14→17=300us; eşit min'de ilk. HEART sahte kenar değil. Aynı fiziksel kanal AB tek satır, farklı grup. Yapay 100us iç gap iki pulse'u reddeder; gerçek sentetik LA04 LOST terminali tamamlanmamış darbeyi reddeder; bağımsız LA02 frame'leri birleştirilmez. Native TR/EN gizleme, gerçek tick sınırı, iki imleç, zoom/fit, taşınmış kaynak ve navigasyon korunumu, değişen kaynakta temizleme, ana dalga/hafıza/politika/ham dosya ve bounded layout. Tam suite/Windows/COM/fiziksel NOT_RUN; etkilenmeyen eski kabul tekrar edilmedi.
R33-preview.png 800x986,133253 bayt SHA256 30ef64bdd0890c34dfd7ecd2bb55e531b3674d887259db02d9dbeb0a7654b730, gerçek PairReportReviewPanel standalone harness, doğrulanmış sentetik LA04. İlk görüntü alt satırı kırptı; yalnız kanıt harness penceresi 810x1600 yapıldı ve son görüntü tamamen incelendi. visual_r33.py SHA256 4b9c9fcfa8ab5ba769714824d547cde60fb4bc592025919b85ef52f9475dd969; `xvfb-run -a -s '-screen 0 1280x1800x24' python -B visual_r33.py R33-preview.png` ikinci üretim byte equal. Pillow yalnız görsel kanıt bağımlılığı.

## TESLİM ET
Fiziksel ZIP LA08-R43-R33-Native-Checkpoint.zip file_000000003ee08210acdfa9e895a96ad6,556807 bayt SHA256 c08bc7d28ebdae38a9fd53564b3d45bf4fbb50ab8fb63bf0df2e50b9f6ee074d,104 CRC/103 manifest, bağımsız extract/hash/bayt PASS.46 host Python, önceki C01 patch/test,26 eski+2 yeni log, eski README/visual/PNG ve tarihsel manifestler, yeni README_R33/visual_r33/PNG, özgün MANIFEST_R32. Eski R32 ZIP girdilerinden yalnız iki ürün kaynağı ve güncel manifest değişti; eski manifest ayrı korundu. Güncel MANIFEST.sha256 doğrulanır. /tmp/la33 veya fiziksel ZIP; tam repo değil. Main/Library'ye ZIP/PNG yükleme yok; gerçek kaynak/test/TR/EN kılavuz ve bu devir main'de.
R21–R32,145–160 bütün tarihsel PASS,ÜRÜN01–05,P03 50/50 commit,24 ZIP/22 benzersiz,1019 CRC/997 manifest,45957/47628 özgün bayt korunur. R10–R14 ve tam Run10 PERSISTENCE_OPEN,21 Aralık2026 süre engeli,G0 PARTIAL,G1 BLOCKED,G2 OPEN. TESPİT ET → ÜRET → GELİŞTİR → DOĞRULA → TESLİM ET; %70/%20/%10 planlama hedefi. WORK KULLANMA, Work moduna yönlendirme yapma. Actions/Library/PCB/üretim/diğer proje/otomasyon yasak. Yalnız main expected-HEAD force:false [skip ci]. R33 hedefli kapsam tamamlandı. Önerilen R34: mevcut tam darbe analizi üzerinden iki ardışık, zıt seviyeli, aynı fiziksel kanalın tam darbelerinin ortak gerçek kenarında birleşen tam yükselen→yükselen nominal çevrimler; çevrim sayısı, periyot min/max, çevrim başına HIGH/LOW ve özgün tick sınırları, gözlenen nominal oran; gap/LOST veya yarım çevrim dışarıda, sıfır çevrim UNKNOWN, fiziksel frekans/PWM/tolerans kesinliği yok. R33 ve bütün eski özellikler korunur. Yeni kapsam kullanıcı devam komutuyla. Kullanıcıdan teknik işlem isteme.
