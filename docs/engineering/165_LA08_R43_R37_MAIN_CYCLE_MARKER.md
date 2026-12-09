# 165 — LA08-R43-R37: ana dalgada geçici çevrim düşen kenar işareti
2026-12-09 — hedefli gerçek LA05 kabulü PASS; tam suite/Windows/COM/fiziksel NOT_RUN.

## TESPİT ET
M1.100 canlı HEAD a0c0be9ead5f767eef70b1ec70664476b321c2a6, tree 05b923ab07c913837f49689854fbd2d7b4eea0e1, parent f7b7a58baae6b6ac49fb8a4321684484688c1c87, 556 blob. AGENTS, ürün standardı, 164 devir ve DEVIR_R36 eksiksiz okundu; M1.100 manifestosu önceki eksiksiz okunmuş M1.99 metnine ters dönüşümde tam eşit. R36 ZIP 5152890 bayt SHA256 2c2bb5549fd17d355d117ed670957c10493891eb60b2293e1858a907e4d8c679,80 CRC/79 manifest fiziksel PASS. 40 özgün host Python blob kimliği canlı tree ile eşit. Yeni kaynak kurtarma yok. R36 orta düşen tick metindeydi, özel ana dalga işareti yoktu.

## ÜRET — GELİŞTİR
Başarılı R36 açık onaylı aktarım sonrası geçici RAM marker; doğrulanmış fiili yol, SHA256, sayfa, fiziksel CH, üç özgün tick, index/segments kimliği ve ana ölçüm ayarları. Mor elmas ve ↓tick yalnız gerçek düşen kenarın kanal satırında; A/B ve turuncu R8 işareti ayrı. Zoom/pan/fit ve görünürlük yeniden hesaplanır, gizli/ekran dışı durumda çizilmez ve TR/EN araç çubuğu notu gösterilir. Ana imleç, kaynak/hedef CH, A/B modu/kenar yönü veya sayfa/kayıt snapshot değiştiğinde marker silinir, geri aynı ayara dönmek canlandırmaz. Eski R26 install_pair yeni marker üretmez. R36 tam rapor/iki kaynak SHA256 kapısı aynen; redraw/poll yalnız aktif kaynak dosya stat imzası ve gerçek kenar kontrolü, tam SHA taraması değildir. İmza değişirse marker silinir. Onay reddi/başarısız aktarım ana durumu değiştirmez. Ham veri, rapor, hafıza, profil, R35 mini fit ve R36 aktarımı korunur. Mor renk, kanal-yerel elmas ve ölçüm bağlamı değişince kalıcı temizleme teknik tasarım kararlarıdır. Yeni ekran/kayıt/otomatik arama/tolerans yok; fiziksel eşzamanlılık/emniyet/nedensellik/PWM kesinliği yok.

| Yol | Bayt | Git blob |
|---|---:|---|
| host/wave_workbench.py |18971|8add3fd1a60dfadc0ba24567fbcfa74e80fe5da0|
| host/wave_bookmark_gui.py |31014|40ded62f93d0d0b28e099ff0086043f1634e2970|
| host/test_wave_cycle_marker.py |6683|1fb96a8e0b49fe9683d6459a9383edcbb04ced07|
R36 report core ce01537e84fc6af559f1bbd5ed524b1b653085b5, GUI 71665e6948d7d7546709cba67d49d84de2a3b6d9, R35 helper ve R34 preview değişmedi. 3/3 yerel kabul blobu uzak nesne ile eşit.

## DOĞRULA
Python 3.13.5/Tk/Xvfb gerçek LA05App/ProtocolWorkbench/worker, sentetik disk LA04/LA02, seçici/onay fixture. İlk native FAIL: tek pan işareti dışarı taşımadığı için test varsayımı hatalı; viewport sonuna taşıyarak onarıldı, ürün kodu değişmedi. Son 1/1 yeni TR/EN native PASS 4.222s, 2/2 etkilenen native (R36 aktarım/iptal, R19/R22 sınırlı Hafıza) PASS 5.249s. R8 birlikte çizim için örnek konum fixture olarak active_jump'a kondu, yeni R8 navigasyon kabulü değildir. Sayfa yeniden yükleme sınandı, ayrı çok sayfalı kayıt gezintisi NOT_RUN. Marker kaynak SHA/tick, zoom/pan/fit, gizli/ekran dışı, onay reddi, R26 eski çift, ölçüm/kayıt değişikliği, aktif dosya mutasyonu, ham kayıt/hafıza byte eşitliği, callback hatasızlık. Gerçek TR/EN 1024×720 görsel, fiziksel ölçüm değil.
Komutlar host dizininde:
- R37_VISUAL_DIR=../evidence xvfb-run -a -s '-screen 0 1280x1000x24' python -B -m unittest -v test_wave_cycle_marker
- xvfb-run -a python -B -m unittest -v test_wave_pair_cycle_navigation.CycleNavigationTests.test_native_transfer_confirmation_cancel_and_preservation test_wave_pair_compare_integration.PairComparisonIntegrationTests.test_native_bounded_memory_layout_and_cancel
r37-first.log SHA256 ef16f44df79cdd3b7f4d242ee50e9123dc667e4d4cc672291c9350cc476ac88d
r37-final.log SHA256 00fa0a75bec442bd50d9a6ac8018d92cfb6590fe7d1a8aed2843a7a3323e14d5
r37-affected.log SHA256 e7f34782316e85322638d05f8a1c15c3f83fcb34be621272b3b19bfbc4b67b6e
R37-TR.png 59216 bayt SHA256 fcb6bce153c7d2e1b7d826651efef2120408d96f9664fbc549265d5fc1c50144
R37-EN.png 60434 bayt SHA256 b6f389fb628d1c4d3f106ad526bd58d2aecf61cec48dca986922521d95992001
Pillow yalnız görsel kanıt için; ortam bağımlı pikseller.

## TESLİM ET
LA08-R43-R37-Native-Checkpoint.zip 10420939 bayt SHA256 3fae564d0c338a665bc913dd9c55f37cedd5fb5f90c8d776f5e355d93d18c6d2,89 CRC/88 manifest bağımsız restore/hash/byte PASS. DEVIR_R37.md 5446 bayt SHA256 1d7ef8e48b482942ad0f0cd204f9cf84c47da987b7708c7240d5c282f5698c5e. 41 host Python, history altında özgün R36 ZIP ve tarihsel zincir. Tam repo değil; ayrı dizinde unzip ve sha256sum -c MANIFEST.sha256. ZIP/PNG rutin main/Library yüklemesi yok. Beklenen minimal 5 değişen/2 yeni/0 silinen,558 blob; canlı HEAD/tree/parent ve 7 teslim blobu ayrı readback ile doğrulanır. R21–R36,145–164,ÜRÜN01–05,P03 50/50 commit,24 ZIP/22 benzersiz,1019 CRC/997 manifest,45957/47628 özgün bayt korunur. R34 özgün ZIP erişimi açık. R10–R14/tam Run10 PERSISTENCE_OPEN,21 Aralık 2026 süre engeli,G0 PARTIAL,G1 BLOCKED,G2 OPEN. Yeni Actions 0; canlı bütçe sorgulanmadı. Work, Codex, Library, PCB, üretim, diğer proje ve otomasyon yok. TESPİT ET → ÜRET → GELİŞTİR → DOĞRULA → TESLİM ET;%70/%20/%10 planlama hedefi. WORK KULLANMA,Work moduna yönlendirme yapma,Codex kullanma; sonraki bütün devirlerde bağlayıcı. Expected-HEAD force:false [skip ci]. Kullanıcıdan teknik işlem isteme.
Önerilen R38: doğrulanmış çevrimin HIGH/LOW parçalarını ana dalga seçili kanal satırında nominal süreleriyle vurgula; R37 geçici bağlam ve R8/A/B çizimlerini koru; yeni kayıt/otomatik arama yok. Yeni kapsam yalnız devam komutuyla.
