# 155 — LA08-R43-R27: ortak nominal zaman ölçekli gerçek dalga önizlemesi
2026-12-09 — hedefli yazılım kabulü PASS; genel ürün/fiziksel kabul değil.

## TESPİT ET
M1.90 canlı HEAD 3720b104e3c55273eea9acee66735e4b35c689aa, tree ecfaa9b7faa8ce9d4565f1858a6fb00899607f24, parent 7295410b31cd9c32e0a0da9ba79cad6e561f5a03,532 kaynak. AGENTS, ürün standardı ve154 tam okundu. M1.90 manifestonun 97276 karakterli canlı içeriği önceki M1.89 ile satır bazında karşılaştırıldı, değişen içerik okundu; önceki okunmuş değişmeyen satırlar korunur. Bağımsız bütün eski belgelerin yeniden okunduğu iddia edilmez.
R26 gerçek checkpoint 98779 bayt SHA256 e78eb4d275168b221e47c2da178071ccfcfb284dd27d6b2d1da4619f19ffc01f,53 CRC/52 manifest PASS. Gerçek mount file_000000005734824387bfdd543b950e81, /tmp/la27 içine geri açıldı. 38 özgün Python dosyası pinned canlı tree blob/mode 100644 eşit; ayrıca eski /tmp/la26 ile bütün kaynak baytları aynı. Yeniden kaynak aktarımı yok. Actions salt okunur10 run/10 attempt,0 active,workflow active.
R26 gerçek kenar navigasyonu vardı; iki ölçümün mevcut rapor panelinde eşzamanlı görsel incelemesi yoktu.

## ÜRET — GELİŞTİR
Yeni wave_pair_preview.build: R24/R25/R26 tarafından doğrulanmış iki index üzerinden gerçek sayfalar, Viewport interval doğrulaması ve EdgeIndex gerçek A/B kenar kontrolü; her iki ölçümde ayrı A=0, us=(tick-A)*period_us, ortak [min(0,ref_us,cand_us)-3*max(period), max(0,ref_us,cand_us)+3*max(period)] nominal pencere. Bu ortak koordinat cihaz saat eşlemesi/fiziksel eşdeğerlik değildir. Sayfa-local gerçek segmentlerin pencereye kırpılması; gözlenmeyen kısımlar gaps. LOST terminalinde son sayfanın son gözlenen sınırı çizilir; LOST olayına kadar uydurma segment uzatılmaz. Gerçek gap/baseline veya sayfa sınırı geçilmez. Gerçek A/B marker, fiziksel CH/yön, P1-based, A/B özgün tick, signed nominal süre; farklı grupta açık kıyas yok. R25 etkin yolları ile aynı doğrulanmış index kullanılır. Rapor worker içinde preview hazırlanır, iki kaynak signature ve rapor raw/signature son kontrolü korunur; UI kurulumu mevcut inspection.check_live ile. İptal/clear/hata/seçim değişiminde sonuç ve önizleme temizlenir; snapshot, canlı izleme değildir.
Yeni Tk Canvas mevcut Hafıza rapor panelinde; 166px yüksek, iki eşit plot genişliği, koyu zemin, turkuaz A, amber B, taralı unobserved/outside page, kırmızı LOST. İlk dikey 275px tasarımda iki grafiğin birlikte görülmesi için kaydırma gerekeceğinden yan yana sıkıştırıldı; doğrulanmış rapor yoksa gizlenir. Canvas Configure ile yalnız RAM snapshot yeniden çizilir; yeni bağımsız ekran, kayda yazma, import, otomatik tolerans, otomatik arama yok. Büyük nominal aralıklarda yakın tickler aynı piksele düşebilir; kesin tick ve nominal değer etiketlerinden okunur, ana dalga ekranında R26 ile ayrıntı açılır. R19 bounded section/ana dalga alanı ve R8/R21/R26 korunur. R12–R25 dosya şemaları ve writer değişmedi.

| Yol | Bayt | Git blob | SHA256 |
|---|---:|---|---|
| host/wave_pair_report_review.py |7860|73f15e4cc7680eac3ff08e56f88748ab8aba2e96|197f582ea73ab0641ed3e055657b143e340a6519e328c488f4ed0bc431a2e1c3|
| host/wave_pair_report_review_gui.py |11211|03eb345e41d09e4490ff6611ae9ca06a6d7cd97b|bea7aa04ab264d2fd77b2ce9a8a9efb7748b9af939b7d41d71bdc20d338faaf8|
| host/wave_pair_preview.py |4909|a0952736cf4b1a5276c2a2a9bed692aa7d1b630f|c9b26b78954b140ac8098f4653d40e8110679387dd30e2a1ab616685618f63d4|
| host/test_wave_pair_preview.py |7259|c8dbc341b00117e6915819f36a93fb3176c1facd|0f2d2c5c33ce2d3769f2f5943fa3b38305fccf58940548cf2e66e452cc6ae8f1|
4/4 fiziksel ve connector bağımsız blob eşit; 36/38 önceki host dosyası birebir,2 değişen,2 yeni. Bookmark GUI a42e9333dc203d876e40919a0c757f26d4d7f2d0 değişmedi.

## DOĞRULA
Python3.13.5 gerçek Tk/Xvfb, gerçek LA05App/ProtocolWorkbench ve R23 writer/SessionIndex; sentetik LA04 kayıtları, gerçek kaynak okuyucu. İlk dikey tasarım r27-first.log2/2 PASS1.159s SHA256 3cd3a676ea734c65842c4eb712154169d02bdf23d9e90de1dc323375e3eea680. Yan yana tasarım r27-final.log2/2 PASS1.130s SHA256 24a02fd85fa49532380afc98c4502ad01521c2bebf83411e83b780cef5a87415.
Etkilenen 4 metod:
`cd host; xvfb-run -a python -B -m unittest -v test_wave_pair_report_navigation test_wave_pair_report_relink.RelinkTests.test_native_explicit_relink_both_languages test_wave_pair_compare_integration.PairComparisonIntegrationTests.test_native_bounded_memory_layout_and_cancel`
r27-affected.log SHA256 bb3206bd8bc6b92922424825d7049906ea80888c35ba70511b76f54e6438b08e
4/4 PASS6.586s, R26 iki metod, R25 native ve R19 layout/cancel. Son UI değişikliği yalnız boş önizlemeyi gizledi; core aynı kaldı.
Son gerçek komut:
`cd host; xvfb-run -a python -B -m unittest -v test_wave_pair_preview test_wave_pair_report_navigation.ReportNavigationTests.test_native_report_navigation_both_languages test_wave_pair_report_relink.RelinkTests.test_native_explicit_relink_both_languages test_wave_pair_compare_integration.PairComparisonIntegrationTests.test_native_bounded_memory_layout_and_cancel`
r27-ui-final.log SHA256 66a8af2c0ff218e9b58cc2603b2e6a6a0b2fda728ae02a44bc40bf512bc3ad0d
```
test_native_preview_both_languages (test_wave_pair_preview.PreviewTests.test_native_preview_both_languages) ... ok
test_real_common_scale_and_lost_boundary (test_wave_pair_preview.PreviewTests.test_real_common_scale_and_lost_boundary) ... ok
test_native_report_navigation_both_languages (test_wave_pair_report_navigation.ReportNavigationTests.test_native_report_navigation_both_languages) ... ok
test_native_explicit_relink_both_languages (test_wave_pair_report_relink.RelinkTests.test_native_explicit_relink_both_languages) ... ok
test_native_bounded_memory_layout_and_cancel (test_wave_pair_compare_integration.PairComparisonIntegrationTests.test_native_bounded_memory_layout_and_cancel) ... ok

----------------------------------------------------------------------
Ran 5 tests in 7.479s

OK
```
2 yeni +4 etkilenen =6 benzersiz metod PASS; son UI'de5/5, değişmemiş çekirdekte ek R26 core PASS. Aynı test sayısı tekrar toplamına eklenmedi. Gerçek LOST fixture: BASE1, kenar4/7, son gözlenen sınır10, LOST13; A=4 ile observed_end600us, gap600..1600us; run/gap kesişimi yok. -1000..600us ortak pencerede +300/-700 ölçüm; farklı grup, taşınmış kaynak, stale ve iptal; TR/EN gerçek Tk koordinat oranı3/7, ortak A referansı, 800x600/1024x720, ana canvas >=150, section<=200 ve <=1/3, clear sonrası boş, eski dalga/ham/hafıza/politika eşit.
730x166 gerçek Tk çizim screenshot R27-preview.png 17011 bayt SHA256 44866377ba8f8d6670f434e6f2dedbf0852f5439faa00502cc927b31344be0e2; ImageMagick import X11 desteklemedi, Pillow ImageGrab ile gerçek capture alındı ve görsel incelendi. Taşınabilir visual.py SHA256 e0fa77b8d1a05a37f98ea460cc6d19155b309fdaeb6800859adbeb1f75d5e861 ile aynı PNG SHA yeniden üretildi. Pillow yalnız kanıt yakalama, ürün runtime bağımlılığı değil. Tam suite/Windows/COM/fiziksel NOT_RUN; etkilenmeyen kabul tekrar edilmedi.

## TESLİM ET
Fiziksel çalışma ZIP LA08-R43-R27-Native-Checkpoint.zip, gerçek file_000000004b008210835b44e015fccf2f,122709 bayt SHA256 934bb07446a3ecd231f338910a4c4b7b22aef55a58a708b4513676c883ac6b24,61 CRC/60 manifest, bağımsız extract ve tüm hash/bayt PASS. 40 host Python kaynak, özgün C01 patch/test,11 eski+4 yeni log, README, görsel ve visual.py. /tmp/la27 veya ZIP'i kullan; eski aktarımı tekrarlama. Tam repo değil; ZIP/PNG main/Library'ye yüklenmez; kaynak/test/kanıt özetleri, TR/EN kılavuz ve devir main'de.
R21–R26,145–154 bütün tarihsel PASS,ÜRÜN01–05,P03 50/50 commit,24 ZIP/22 benzersiz,1019 CRC/997 manifest,45957/47628 özgün bayt korunur. R10–R14 ve tam Run10 PERSISTENCE_OPEN,21 Aralık2026 süre engeli,G0 PARTIAL,G1 BLOCKED,G2 OPEN. TESPİT ET → ÜRET → GELİŞTİR → DOĞRULA → TESLİM ET; %70/%20/%10 planlama hedefi. WORK KULLANMA, Work moduna yönlendirme yapma. Actions/Library/PCB/üretim/diğer proje/otomasyon yasak. Yalnız main expected-HEAD force:false [skip ci]. R27 hedefli kapsam tamamlandı. Önerilen R28: mevcut iki mini dalgada ortak nominal zaman ölçeğini kullanıcı tarafından yakınlaştırma/geri sığdırma, aynı A/B bağlamı ve taralı veri yokluğu korunarak gerçek gözlenen aralık incelemesi; ana dalga zoom'u ve kayıtlar değişmez. Yeni bağımsız ekran yok; yeni kapsam kullanıcı devam komutuyla. Kullanıcıdan teknik işlem isteme.
