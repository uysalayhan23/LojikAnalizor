# 169 — LA08-R43-R41: ana dalga HIGH/LOW/tam çevrime sığdırma
2026-12-09 — hedefli gerçek LA05 yazılım kabulü PASS; tam regresyon/Windows/COM/fiziksel NOT_RUN.

## TESPİT ET
M1.104 canlı HEAD 93d11ca5cf06e05fb55faefdeecffe225fe520de, tree f397b32378994337f4e8598a66a52dc003e9b9c3, parent 650a10a4950cbad66754756f0352dd4c01b42afa,564 blob. AGENTS, ürün standardı,168 devir ve DEVIR_R40 okundu; M1.104 manifestosu önceki M1.103 metnine ters dönüşümle tam eşit. R40 özgün ZIP 11129334 bayt SHA256 e5d91dd36d8a43c580c18920e6b1fea3e5421e73d8406e24e66fede9f3598b52, CRC ve 52 manifest fiziksel PASS. 44 host Python mevcut checkpoint'ten kullanıldı; kaynak kurtarma yok. R40 aynı ölçekli kenar odaklama sağlıyordu, seçili seviye aralığına sığdırma yoktu.

## ÜRET — GELİŞTİR
Mevcut WaveWorkbench içinde R40 üç kenar odağının yanında Sığdır / Fit ayrı kontrol grubu: HIGH, LOW, Tam çevrim / Full cycle. Yalnız R36 onaylı, R37 bağlamı geçerli, R38 gerçek üç ardışık kenar ve kesintisiz spans doğrulamasıyla eşit seçimin yarı açık [başlangıç,bitiş) aralığı Viewport.position ile tam sığdırılır. Ek pay yok: minimum 1 tick mümkündür; bitiş sınırı sağ kenarda, görünür süreye dahil değil. R40 aynı ölçekli odaklama değişmedi. Sayfa sınırları dışına çıkmaz. Worker/closing/modal grab durumunda hareket yok; gizli CH düğmeleri devre dışı, kanal otomatik açılmaz. Kaynak/sayfa/ölçüm bağlamı geçersizse işaret/özet/kontrol temizlenir. Geçersiz tuş argümanı etkisiz. R39 tam/görünür özet, R38 renkli parçalar, R37 mor marker, R8 teşhis, A/B, profil, R35 mini görünüm ve R26 eski dönüş korunur. R36 tam rapor/iki kaynak SHA256 değişmez; etkileşimde stat imzası ve gerçek kenar/spans kontrolü tam SHA taraması değildir. Yeni ekran/kayıt/otomatik arama/tolerans veya fiziksel eşzamanlılık/emniyet/nedensellik/PWM kesinliği yok.
İlk yerleşimde ayrı ikinci satır 800×600 dalga yüksekliğini 142 px'e düşürdü (hedef >=150 px), test FAIL. R41 grubu R40 satırına kompakt olarak taşındı, HIGH/LOW düğme genişliği 6, tam çevrim 11 karakter. Son native PASS, sağdaki düğme pencere içinde ve dalga >=150 px. Bu yerleşim, kesin yarı açık aralık ve pay eklememe tasarım kararlarıdır.

| Dosya | Bayt | Git blob |
|---|---:|---|
| host/wave_workbench.py |28308|00a4c7845c0f0f75a1dc7407463cf3618f314c8e|
| host/test_wave_cycle_interval_fit.py |10421|ac1992182965c5aa830a182fd0523c169cf49a98|
2/2 yerel kabul kaynağı uzak Git nesnesiyle eşit. Yeni 45 host Python.

## DOĞRULA
Python3.13.5/Tk/Xvfb gerçek LA05App/ProtocolWorkbench/worker, sentetik disk LA04/LA02, seçici/onay ve iptal eşzamanlama fixture. İlk FAIL yerleşim, son 1/1 yeni TR/EN native PASS 4.481s: referans HIGH [4,6), LOW [6,9), tam [4,9), tekrar sığdırma idempotent; 200/300/500 µs tam süre değişmez, görünür 200/0,0/300,200/300; yalnız görünür renk parçaları. R40 fit sonrası aynı span ile tick9 odağı [8,10); aday LOW [22,23) ve HIGH [23,24) tek tick, tam [23,27). Gerçek worker iptalinde eski marker/viewport korunur ve düğmeler geri etkinleşir; gizli CH, modal grab, geçersiz argüman, ölçüm değişimi, aynı tick'li ikinci LA02 frame ve kaynak mutasyonu güvenli. A/B metni/imleç, kaynak/sayfa/profil, R8 örnek Jump, mini imleç/fit korunur, ham dosyalar byte eşit ve callback hatası yok. R8 yeni navigasyon testi değil. 2/2 etkilenen native PASS 7.011s (R40 edge focus, R39 summary). Tam suite/Windows/COM/fiziksel NOT_RUN. Gerçek TR/EN 1024×720 görseller incelendi; sentetik veri, fiziksel ölçüm değil. Pillow yalnız görsel kanıt.
Komutlar host dizininde:
- R41_VISUAL_DIR=../evidence xvfb-run -a -s '-screen 0 1280x1000x24' python -B -m unittest -v test_wave_cycle_interval_fit
- xvfb-run -a python -B -m unittest -v test_wave_cycle_edge_focus test_wave_cycle_summary
r41-first.log SHA256 a2954ae2af641ef4e2ec3020a546d50e2e89856281a86a4f514f45edc9f82498
r41-final.log SHA256 6b160419daab2c1fcb5d1ea2a6da546aa79a39b94671606c933ca5781b937e8b
r41-affected.log SHA256 4519dd1ce265ea66bd243c8f2ab2b6fcaeb40d7e89f18cc86154e63231d83ea8
R41-TR.png 74546 bayt SHA256 c83c29d2873fd229b94a49999547cfd506155bbf97ef474b7dab9db8521366c0
R41-EN.png 74684 bayt SHA256 fdfcdd76016043c9d8c0184554df94357b392d34e622d8779dc26557e400924f

## TESLİM ET
LA08-R43-R41-Native-Checkpoint.zip 11383506 bayt SHA256 0f5650c2c6dac04eda94f7220e81fdf52200c379c63cecf4189bf018fd8016a3,55 CRC/54 manifest bağımsız restore/hash/byte PASS. DEVIR_R41.md 5684 bayt SHA256 466de22cb8b1b2d118e9afef04d880774ec45aad9b4c074125a4a6efb153ddc3. 45 host Python, R41.patch, yeni kanıtlar, özgün R40 ZIP tek kopya history altında ve tüm önceki zincir onun içinde. Tam repo değil. Ayrı dizinde unzip ve sha256sum -c MANIFEST.sha256. ZIP/PNG rutin main/Library yüklemesi yok. Beklenen M1.105 minimal 4 değişen/2 yeni/0 silinen,566 blob; expected-HEAD force:false [skip ci], uzak readback ayrı. R21–R40,145–168,ÜRÜN01–05,P03 50/50 commit,24 ZIP/22 benzersiz,1019 CRC/997 manifest,45957/47628 özgün bayt korunur. R34 özgün tam ZIP erişimi açık. R10–R14/tam Run10 PERSISTENCE_OPEN,21 Aralık2026 süre engeli,G0 PARTIAL,G1 BLOCKED,G2 OPEN. Yeni Actions 0; canlı bütçe sorgulanmadı. WORK KULLANMA,Work moduna yönlendirme yapma,Codex kullanma; sonraki bütün devirlerde bağlayıcı. Actions/Library/PCB/üretim/diğer proje/otomasyon yasak. TESPİT ET → ÜRET → GELİŞTİR → DOĞRULA → TESLİM ET;%70/%20/%10 planlama hedefi. Kullanıcıdan teknik işlem isteme.
Önerilen R42: seçili geçerli çevrimde açık kullanıcı kontrollü önceki görünümü geri yükleme (yalnız viewport, tek geçici geri dönüş, kaynak/sayfa/ölçüm kimliği bağlı); R40/R41 eylemleri ve R39 özet korunur. Yeni kapsam yalnız devam komutuyla.
