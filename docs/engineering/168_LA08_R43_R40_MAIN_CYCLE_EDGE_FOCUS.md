# 168 — LA08-R43-R40: ana dalgada üç gerçek çevrim kenarına odaklanma
2026-12-09 — hedefli gerçek LA05 yazılım kabulü PASS. Tam regresyon/Windows/COM/fiziksel NOT_RUN.

## TESPİT ET
M1.103 canlı HEAD 650a10a4950cbad66754756f0352dd4c01b42afa, tree 948d21ae84189f4b0c402aeb54e94d232f0680e3, parent 478dd1cbdba818071222508c7f414514f3a00650,562 blob. AGENTS, ürün standardı,167 devir ve DEVIR_R39 eksiksiz okundu. M1.103 manifestosu önceki okunmuş M1.102 metnine ters dönüşümde tam eşit. R39 ZIP 10881916 bayt SHA256 04693b1f7a07583040a1ea6af9cf0fb4ed20d9d25400365ebe4c973536cd5087,51 manifest fiziksel PASS. 43 Python kaynağı yeniden aktarılmadı. R39 tam/görünür özet veriyor, üç gerçek çevrim kenarına ayrı odaklanma yoktu.

## ÜRET — GELİŞTİR
Mevcut WaveWorkbench altında geçici çevrim geçerliyken Görünüme odaklan / Focus view satırı ve ↑ Başlangıç / Start, ↓ Düşen / Fall, ↑ Bitiş / End düğmeleri; her birinde özgün tick. R36 onayla aktarılan R37 marker, R38 doğrulanmış spans ve R39 özet kullanılır. Callback işçi/closing/modal durumlarını engeller; aktif kaynak stat imzası, sayfa, ölçüm bağlamı, üç gerçek ardışık kenar ve kesintisiz span eşitliğini yeniden denetler. Gizli CH düğmeleri devre dışı, görünürlük değiştirilmez. Geçersiz bağlamda marker/özet/kontrol temizlenir, geri dönünce canlanmaz. Yalnız mevcut Viewport.focus ve wave_action kullanılır; mevcut span sabit, seçili tick merkeze mümkün olduğunca gelir, sayfa sınırında clamp, 1 tick görünüm destekli. Fit tüm sayfadayken hareket etmez. Ana A/B imleçleri, ölçüm metni, profil, kaynak, sayfa, R8 konumu ve mini imleç/fit aynen. Gerçek worker iptalinde eski geçerli marker/görünüm korunur. Açık onay R36'da; salt viewport hareketi yeni onay gerektirmez. Kaynak stat kontrolü tam SHA taraması değildir; R36 iki kayıt/rapor tam SHA doğrulaması değişmedi. Yeni pencere/kayıt/otomatik arama/tolerans yok. Fiziksel eşzamanlılık/emniyet/nedensellik/PWM kesinliği yok. Ayrı kompakt düğme satırı, gizli kanalda devre dışı, aynı ölçek ve sayfa sınırı tasarım kararları.

| Dosya | Bayt | Git blob |
|---|---:|---|
| host/wave_workbench.py |26020|b8b588a69c2637f1eed30afae998f6fd8efa8dae|
| host/test_wave_cycle_edge_focus.py |8941|4b10605ac732c958553442cf0397822bc57b6b2a|
2/2 kabul kaynakları uzak nesneyle eşit; R39 summary testi ve R38/R37/R36 çekirdekleri değişmedi.

## DOĞRULA
Gerçek LA05App/ProtocolWorkbench/worker, Tk/Xvfb, sentetik disk LA04/LA02, seçici/onay ve iptal eşzamanlama fixture. 1/1 yeni TR/EN native PASS 4.247s: referans tick4/6/9, aday20/22/23, üç odak ekran dışından, 1 tick ve tüm sayfa, değişmeyen A/B/profil/mini özet ve R8 örnek işareti, gizli CH, gerçek worker iptali/yeniden etkinleşme, 800×600 sınırlı Hafıza ve dalga >=150 px, aynı tick'li ikinci LA02 frame'e geçiş, ölçüm değişikliği, kaynak stat değişikliği ve byte eşitliği. R8 örnek Jump fixture; yeni R8 navigasyon testi değil. 2/2 etkilenen native PASS 6.078s (R39 özet ve R36 aktarım/iptal). Önceki kabul yeniden sayılmaz. Gerçek 1024×720 TR/EN görüntüler incelendi. Pillow yalnız görsel kanıt. Fiziksel ölçüm değildir.
Komutlar host dizininde:
- R40_VISUAL_DIR=../evidence xvfb-run -a -s '-screen 0 1280x1000x24' python -B -m unittest -v test_wave_cycle_edge_focus
- xvfb-run -a python -B -m unittest -v test_wave_cycle_summary test_wave_pair_cycle_navigation.CycleNavigationTests.test_native_transfer_confirmation_cancel_and_preservation
r40-first.log SHA256 f3d3a2dbdb90323738753883f4c38768ce6224f75b4132269d0e88b43ce78e21
r40-affected.log SHA256 a8bc786657f6228f2b7a0cfff95c0c0716aeb99efb840652ca8c7bdafa19ca03
R40-TR.png 72615 bayt SHA256 7ea4ae8dda01d0d03c7917e335ff210430e54389c8376756bba8de9b0baa5bc0
R40-EN.png 72938 bayt SHA256 24079d95bf0eb7304e3585f6e703a85945fe178306b3141162e0372553f8f705

## TESLİM ET
LA08-R43-R40-Native-Checkpoint.zip 11129334 bayt SHA256 e5d91dd36d8a43c580c18920e6b1fea3e5421e73d8406e24e66fede9f3598b52,53 CRC/52 manifest bağımsız restore/hash/byte PASS. DEVIR_R40.md 5207 bayt SHA256 7d84ff04a9c9e0b147efbaae9297e9adcd394a45d704dd1c97b52a4155c8b3ea. 44 host Python, R40.patch, özgün R39 ZIP tek kopya history altında, önceki tarihsel zincir onun içinde. Ayrı dizinde unzip ve sha256sum -c MANIFEST.sha256. Tam repo arşivi değildir. ZIP/PNG rutin main/Library yüklemesi yok. M1.104 minimal 4 değişen/2 yeni/0 silinen,564 blob beklenir; expected-HEAD force:false [skip ci], uzak readback ayrı. R21–R39,145–167,ÜRÜN01–05,P03 50/50 commit,24 ZIP/22 benzersiz,1019 CRC/997 manifest,45957/47628 özgün bayt korunur. R34 özgün tam ZIP erişimi açık. R10–R14/tam Run10 PERSISTENCE_OPEN,21 Aralık2026 süre engeli,G0 PARTIAL,G1 BLOCKED,G2 OPEN. Yeni Actions 0; canlı bütçe sorgulanmadı. WORK KULLANMA,Work moduna yönlendirme yapma,Codex kullanma; sonraki bütün devirlerde bağlayıcı. Actions/Library/PCB/üretim/diğer proje/otomasyon yasak. TESPİT ET → ÜRET → GELİŞTİR → DOĞRULA → TESLİM ET;%70/%20/%10 planlama hedefi. Kullanıcıdan teknik işlem isteme.
Önerilen R41: aynı geçerli çevrimde HIGH/LOW bölümüne ve tam çevrime ayrı kullanıcı kontrollü sığdırma; R40 aynı ölçekli kenar odaklarından ayrı, ana A/B ve kaynak bağlamı korunur. Yeni kapsam yalnız devam komutuyla.
