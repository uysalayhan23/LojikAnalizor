# 167 — LA08-R43-R39: ana dalga nominal çevrim özeti
2026-12-09 — hedefli gerçek LA05 yazılım kabulü PASS; tam regresyon/Windows/COM/fiziksel NOT_RUN.

## TESPİT ET
M1.102 canlı HEAD 478dd1cbdba818071222508c7f414514f3a00650, tree ce49f69a6b91247ff57a70c07697b7f781910718, parent f276149d17634617059901aef9fe731493c5b19e, 560 blob. AGENTS, ürün standardı, 166 devir, DEVIR_R38 okundu. M1.102 manifestosunun önceki eksiksiz okunmuş M1.101 metnine ters dönüşümü tam eşit. R38 özgün ZIP 10644761 bayt SHA256 9a8a9b3e7d3c7efc07a9dc80f0fb191e23debb1b86951ead401170e6cfc6d620, 51 CRC/50 manifest PASS. 42 fiziksel Python blobu canlı tree ile eşit. Yeni kaynak kurtarma yok. R38 alt satırda tam HIGH/LOW veriyordu; tam T, oran ve kırpılan görünür süre ayrı özette yoktu.

## ÜRET — GELİŞTİR
Mevcut WaveWorkbench içinde R37/R38 geçici marker bağlamına R36 doğrulanmış referans/adayı belirten role eklenir. Ana dalganın altında, mevcut A/B ölçümünden ayrı, sadece geçerli çevrimde açılan TR/EN nominal çevrim özeti: rol, dosya adı, 1 tabanlı sayfa, fiziksel CH, SHA256 ilk 12 hex karakteri (açıkça önek; tam SHA256 R36 durum satırında), tam HIGH/LOW/T (µs) ve nominal HIGH/T yüzde iki ondalık. İkinci bölümde görünür HIGH/LOW, tam gözlenen R38 parçalarının yarı açık viewport ile kesişimi × nominal 100 µs tick. Kanal gizliyse iki görünür süre 0 ve gizli notu; viewport dışında 0 ve ekran dışı notu; kısmi kapsamda kırpılmış notu. Tam ölçüm zoom/pan/gizle ile değişmez. Geçersiz bağlamda etiket silinir ve pack alanı serbest bırakılır. Normal A/B ve R38 footer çizimi korunur. 2 mantıksal satır, gerektiğinde dinamik wrap, isim + SHA öneki ve 2 ondalık gösterim tasarım kararlarıdır. Kaynak stat kontrolü her yenilemede tam SHA256 değildir; R36 tam kaynak/rapor doğrulaması korunur. Ayrı ekran/kayıt/otomatik arama/tolerans ve fiziksel eşzamanlılık/emniyet/nedensellik/PWM kesinliği yok.

| Dosya | Bayt | Git blob |
|---|---:|---|
| host/wave_workbench.py |23670|20eb2bb77f86a454bd17191b7bc61efb7f1f346c|
| host/test_wave_cycle_summary.py |7206|ff06ddefd75fe734b8f46c3e26554004cdd6f14b|
2/2 uzak nesne yerel kabul dosyasıyla eşit. R38 test_wave_cycle_spans.py 209b10a13ee63c228067ab707b44e1b40290dec9 ve diğer değişmeyen Python kaynakları korunur.

## DOĞRULA
Python3.13.5/Tk/Xvfb gerçek LA05App/ProtocolWorkbench/worker, sentetik LA04/LA02 disk kayıtları, seçici/onay fixture. 1/1 yeni TR/EN native PASS 2.767s: referans 200/300/500 µs %40, aday 100/300/400 µs %25, doğru kaynak rolü/dosya/sayfa/CH/önek; 5–8 tick görünümde 100/200 µs, yalnız HIGH, yalnız LOW, ekran dışı, gizli kanal, fit, değişmeyen A/B metni ve imleçleri, onay reddi, kaynak imzası ve ölçüm değişimiyle temizleme, gerçek aynı tick içeren iki LA02 frame arasında sayfa geçişinde temizleme ve geri dönünce canlanmama. 800×600 Hafıza açıkken dalga yüksekliği >=150 px, Hafıza <=200 px ve etiket pencere içinde. R38 native overlay/sayfa geçişi ve R36 native aktarım/iptal 2/2 etkilenen PASS 5.341s. Kaynak/rapor/hafıza bayt eşitliği, kayıt ve tolerans yok, callback hatası yok. R38 LA04 çok sayfalı sınır kabulü tarihsel korunur; yeniden çalıştırılmadı. Yeni veya eski fiziksel cihaz ölçümü değil. Tam suite, Windows/COM/fiziksel NOT_RUN.
Komutlar host dizininde:
- R39_VISUAL_DIR=../evidence xvfb-run -a -s '-screen 0 1280x1000x24' python -B -m unittest -v test_wave_cycle_summary
- xvfb-run -a python -B -m unittest -v test_wave_cycle_spans.SpanTests.test_native_overlay_and_real_frame_boundary_both_languages test_wave_pair_cycle_navigation.CycleNavigationTests.test_native_transfer_confirmation_cancel_and_preservation
r39-first.log SHA256 66c139becf0f9a94802070201305e413f488805cfcc361271a6f22b02bd35160
r39-affected.log SHA256 80bb8248b72f62fcd2bf3a7cd11eb7d18e19d15bd88769b41f229a9396107eca
R39-TR.png SHA256 23d0dc14fb2af7c34ce437de2d6e795ba2d0127eeff72eb7a6c1c7e8c147b04f
R39-EN.png SHA256 fe2df8ddbd3a743c46d56e46cbe23544c85fa9caeadeb9f9a91cceac11fc6f3d
İki gerçek 1024×720 görüntü incelendi. Pillow yalnız görsel kanıt; ortam/font bağımlı piksel.

## TESLİM ET
LA08-R43-R39-Native-Checkpoint.zip 10881916 bayt SHA256 04693b1f7a07583040a1ea6af9cf0fb4ed20d9d25400365ebe4c973536cd5087,52 CRC/51 manifest bağımsız restore/hash/byte PASS. DEVIR_R39.md 5615 bayt SHA256 b3e05a83e741e9b9855cb7c03a9fca7dda63a393bff346a8f699a7f43e88863f. 43 Python kaynağı, R39.patch, yeni kanıtlar ve tek özgün R38 ZIP kopyası history altında; önceki tüm arşiv zinciri onun içinde. Tam repo arşivi değildir; ayrı dizinde unzip ve sha256sum -c MANIFEST.sha256. ZIP/PNG rutin main/Library yüklemesi yok. Beklenen minimal 4 değişen/2 yeni/0 silinen,562 kaynak; canlı HEAD/tree/parent ve 6 teslim blobu ayrı readback. R21–R38,145–166,ÜRÜN01–05,P03 50/50 commit,24 ZIP/22 benzersiz,1019 CRC/997 manifest,45957/47628 özgün bayt ve tüm tarihsel kabul kayıtları korunur. Özgün R34 tam ZIP erişimi açık. R10–R14/tam Run10 PERSISTENCE_OPEN,21 Aralık2026 süre engeli,G0 PARTIAL,G1 BLOCKED,G2 OPEN. Yeni Actions 0; canlı bütçe sorgulanmadı. WORK KULLANMA,Work moduna yönlendirme yapma,Codex kullanma; sonraki bütün devirlerde bağlayıcı. Actions/Library/PCB/üretim/diğer proje/otomasyon yasak. TESPİT ET → ÜRET → GELİŞTİR → DOĞRULA → TESLİM ET;%70/%20/%10 planlama hedefi. Expected-HEAD force:false [skip ci]. Kullanıcıdan teknik işlem isteme.
Önerilen R40: geçerli ana çevrimde kullanıcı kontrollü başlangıç/düşen/bitiş konumuna odaklanma, A/B ve ölçüm bağlamı değişmeden; mevcut viewport fonksiyonlarını kullan, gizli kanal ve geçersiz bağlamda güvenli davran. Yeni kayıt/otomatik arama/tolerans yok; yeni kapsam yalnız devam komutuyla.
