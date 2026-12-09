# 166 — LA08-R43-R38: doğrulanmış ana dalga HIGH/LOW vurgusu
2026-12-09 — hedefli gerçek LA05 kabulü PASS; tam suite/Windows/COM/fiziksel NOT_RUN.

## TESPİT ET
M1.101 canlı HEAD f276149d17634617059901aef9fe731493c5b19e, tree 0ad92e73a7c6af13e52fba82b93d7d604799d306, parent a0c0be9ead5f767eef70b1ec70664476b321c2a6,558 kaynak. AGENTS, ürün standardı,165 devir ve DEVIR_R37 okundu. M1.101 manifesto değişiklikleri önceki eksiksiz okunmuş M1.100 metnine ters dönüşümle tam eşit. R37 ZIP 10420939 bayt SHA256 3fae564d0c338a665bc913dd9c55f37cedd5fb5f90c8d776f5e355d93d18c6d2,89 CRC/88 manifest fiziksel doğrulandı;41 host Python blobu canlı tree ile eşleşti. Yeni kurtarma döngüsü yok. R37 orta düşen kenarı gösteriyordu, gerçek HIGH/LOW ana dalga vurgusu yoktu.

## ÜRET — GELİŞTİR
WaveWorkbench.observed_cycle_spans, R36 doğrulanmış seçimin üç ardışık gerçek ↑↓↑ kenarını, aynı kesintisiz sayfa bloğunu, doğru fiziksel kanal seviyelerini ve tam kapsamasını denetler; nominal HIGH/LOW/T, R35/R36 seçimiyle eşit olmalı. 100 µs nominal tick mevcut protokoldür. R37 marker iki doğrulanmış seviye aralığını tutar. Yalnız seçili fiziksel kanal satırında, HIGH yeşil/LOW turuncu kalın çizgi; viewport kesişimi çizilir. A/B ve R8 çizgileri vurgunun üzerinde, mor R37 elması ayrı. Alt satır Tam nominal / Full nominal etiketinde tam HIGH/LOW sürelerini gösterir; kırpılmış genişlik süre değildir. Gizli/ekran dışı bölümler çizilmez; aynı geçerli bağlamda geri görünür. Bağlam veya kaynak stat imzası değişince tüm işaret, vurgu ve süre yazıları temizlenir. R36 tam rapor ve iki kaynak SHA256/ açık onay/iptal aynen, her redraw tam SHA taraması değildir. R37/R26/R35 ve hafıza/profil/tolerans/ham veri korunur. Alt satır yerleşimi ve renk/kalınlık tasarım kararlarıdır. Yeni ekran/kayıt/otomatik arama/tolerans veya fiziksel eşzamanlılık/emniyet/nedensellik/PWM kesinliği yok.

| Dosya | Bayt | Git blob |
|---|---:|---|
| host/wave_workbench.py |21589|252c4ab5a904f4c3dfeaa075323f2f957b9ebdaf|
| host/test_wave_cycle_spans.py |9550|209b10a13ee63c228067ab707b44e1b40290dec9|
2/2 yerel kabul kaynaklarıyla uzak nesne eşit. R37 bookmark GUI40ded62f93d0d0b28e099ff0086043f1634e2970,R36 core ce01537e84fc6af559f1bbd5ed524b1b653085b5,GUI71665e6948d7d7546709cba67d49d84de2a3b6d9 değişmedi.

## DOĞRULA
Python3.13.5/Tk/Xvfb, gerçek LA05App/ProtocolWorkbench/worker, sentetik disk LA04/LA02; seçici/onay fixture. 2/2 yeni metod PASS 2.910s: gerçek iki sayfalı LA04 sınır tick129, iki sayfada ayrı geçerli iç çevrim ve sınırı aşan çevrim iki sayfada da reddedilir; eksik/gap/ek kenar reddi. Aynı tick ve aynı bayt içerikli iki ayrı LA02 frame arasında gerçek ana sayfa geçişi eski vurguyu temizler, geri dönüş kendiliğinden canlandırmaz. TR/EN native: (4,6,9) HIGH200/LOW300 µs; tam/kırpılmış/yalnız HIGH/yalnız LOW/ekran dışı koordinatları, renk, tam nominal süre, A/B ve R8 çizim sırası, gizli kanal,800×600 footer çakışmaması, kaynak stat değişikliği, ham kayıt/rapor/hafıza byte eşitliği. R8 örnek konum birlikte çizim fixture, yeni R8 navigasyon testi değil. 2/2 etkilenen native PASS 6.033s (R37 yaşam döngüsü ve R36 aktarım/iptal). Tam suite/Windows/COM/fiziksel NOT_RUN. Gerçek1024×720 iki dil görüntüsü incelendi. Pillow yalnız görsel kanıt; ortam bağımlı piksel.
Komutlar host dizininde:
- R38_VISUAL_DIR=../evidence xvfb-run -a -s '-screen 0 1280x1000x24' python -B -m unittest -v test_wave_cycle_spans
- xvfb-run -a python -B -m unittest -v test_wave_cycle_marker test_wave_pair_cycle_navigation.CycleNavigationTests.test_native_transfer_confirmation_cancel_and_preservation
r38-first.log SHA256 eaac5b2bb87f4ece1c2a08b562d04bb3327bbb87c3ba51883be29bbd370f8dfd
r38-affected.log SHA256 9c76a2d053529348af5600c6678e519f8a7f3afe5e5e0d3a3abc18941a744efc
R38-TR.png 62092 bayt SHA256 66a50c4ac86ade8937ec8c326467e8c79ac91ff2986980d701b3b7d23a2637df
R38-EN.png 63403 bayt SHA256 4c2a1425ba9401f224e4bb6153678d5da7ec21db1728209a497350f1f36140bc

## TESLİM ET
LA08-R43-R38-Native-Checkpoint.zip 10644761 bayt SHA256 9a8a9b3e7d3c7efc07a9dc80f0fb191e23debb1b86951ead401170e6cfc6d620,51 CRC/50 manifest bağımsız restore/hash/byte PASS. DEVIR_R38.md 6346 bayt SHA256 6d452c1baa2f085cfa080a2424e7086f92f444caffcb57fc1e36f38abf3f84dd.42 host Python, R38.patch, yeni kanıtlar ve history altında özgün R37 ZIP birebir; önceki arşiv zinciri onun içinde, ayrıca çoğaltılmadı. Tam repo değil; ayrı dizinde unzip ve sha256sum -c MANIFEST.sha256. ZIP/PNG rutin main/Library yüklemesi yok. Beklenen minimal 4 değişen/2 yeni/0 silinen,560 kaynak; canlı HEAD/tree/parent ve 6 teslim blobu ayrıca readback. R21–R37,145–165,ÜRÜN01–05,P03 50/50 commit,24 ZIP/22 benzersiz,1019 CRC/997 manifest,45957/47628 özgün bayt ve tüm tarihsel kabul kayıtları korunur. Özgün R34 tam ZIP erişimi açık. R10–R14/tam Run10 PERSISTENCE_OPEN,21 Aralık2026 süre engeli,G0 PARTIAL,G1 BLOCKED,G2 OPEN. Yeni Actions 0; canlı bütçe sorgulanmadı. WORK KULLANMA,Work moduna yönlendirme yapma,Codex kullanma; sonraki bütün devirlerde bağlayıcı. Actions/Library/PCB/üretim/diğer proje/otomasyon yasak. TESPİT ET → ÜRET → GELİŞTİR → DOĞRULA → TESLİM ET;%70/%20/%10 planlama hedefi. Expected-HEAD force:false [skip ci]. Kullanıcıdan teknik işlem isteme.
Önerilen R39: seçili ana dalga çevriminin nominal HIGH/LOW/T ve HIGH/T oranını mevcut A/B ölçümünden ayrı, açık kaynak/sayfa/CH bağlamıyla kompakt okunabilir satırda göster; viewport kırpılmasında tam ölçüm ve görünür kısım ayrımı. Yeni kayıt/otomatik arama/tolerans yok; yeni kapsam yalnız devam komutuyla.
