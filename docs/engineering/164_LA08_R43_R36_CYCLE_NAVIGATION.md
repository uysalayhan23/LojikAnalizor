# 164 — LA08-R43-R36: seçili çevrimin ana dalgaya kontrollü aktarımı
2026-12-09 — hedefli gerçek LA05 uygulama kabulü PASS; tam suite, Windows/COM ve fiziksel kabul NOT_RUN.

## TESPİT ET
M1.99 canlı HEAD f7b7a58baae6b6ac49fb8a4321684484688c1c87,tree 3ad3df46eac0bb3b771befb324092b30f32d1fa0,parent ae0eca5777fd67cf1377cbdcd8e2596d9045bd9d,554 kaynak. AGENTS,ürün standardı,163 devir,DEVIR_R35_ROOT eksiksiz okundu; M1.99 değişiklikleri önceki eksiksiz okunmuş M1.98 metnine ters dönüşümle byte eşit doğrulandı. R35 ZIP 2499828 bayt SHA256 eaf44fb520e4f4c276a385a0bfa513363188d8952f876460d8c2379fbfe36f5d,69 manifest fiziksel eşit; 39/39 fiziksel host Python kaynak canlı blob/mode eşit. Yeni kurtarma döngüsü yok. R35 seçili çevrimi yalnız mini dalgada gösteriyordu; ana dalga eski R26 saklı A/B ölçümüne dönebiliyordu.

## ÜRET — GELİŞTİR
Mevcut Hafıza rapor panelinde Ana dalgada aç / Open in main wave düğmesi, yalnız gerçek seçili çevrim ve gerçek Workbench desteği varsa etkin. Aynı kayıt için de açık kullanıcı onayı, kaynak yolu, sayfa, fiziksel kanal ve üç tick gösterilir. R26 motoru ile rapor SHA256 ve iki kaynak SHA256, özgün/fiili yol ve rapor kimliği yeniden doğrulanır. R35 aralık/ordinal/fiziksel kanal ve tam çevrim verisi eski seçimle eşit olmalı; gerçek EdgeIndex sayfada ardışık ↑↓↑ üç kenarı ve kesintisiz gözlemi ayrıca doğrular. Eksik/sahte kenar/GAP/LOST köprüsü yok. UI yayını öncesi aynı seçim ve canlı dosya imzaları tekrar kontrol edilir. İptal/hata eski ana dalgayı değiştirmez, rapor incelemesini temizler; onay reddi incelemeyi de korur. Başarılı aktarım eski install_pair ile geçici kenar çifti olarak ana sayfayı açar; A/B imleçleri başlangıç/bitiş yükselen kenarları, ana ölçüm kanalı seçili fiziksel CH, görünüm her yanda en az bir tick veya %5 payla çevrime odaklanır, sayfa sınırında kırpılır. Üç tick/HIGH/LOW/T ve kaynak SHA256 durum satırında, düşen kenar özgün ana dalgada. Profil/görünürlük korunur; gizli CH notu gösterilir. Bu açık tasarım kararlarıdır. İlk görsel inceleme sonrası ana ölçüm kanalının seçili kanalla eşleşmesi onarıldı. R26 eski A/B dönüşü ve R35 mini imleç/fit/ordinal/kanal korunur. Yeni ölçüm kaydedilmez, ham kayıt/rapor/hafıza/tolerans değişmez. Yeni pencere/otomatik arama yok; fiziksel eşzamanlılık, frekans/PWM, tolerans, emniyet veya nedensellik kesinliği iddiası yok.

| Dosya | Bayt | Git blob |
|---|---:|---|
| host/wave_pair_report_review.py |9345|ce01537e84fc6af559f1bbd5ed524b1b653085b5|
| host/wave_pair_report_review_gui.py |37719|71665e6948d7d7546709cba67d49d84de2a3b6d9|
| host/wave_bookmark_gui.py |30933|709345fe9bb4f08c2da59cb3e7a3abbd70803293|
| host/test_wave_pair_cycle_navigation.py |9633|a3587332781f9d813fb1e800762a8010a827c3ea|
R35 helper e3da7314a78f619c5b688ad9513203fc4990ce12 ve R34 preview 089f4ec88f066a9fbedb56f047847dd0e84010a0 değişmedi. Dört yeni/changed blob yerel kabul dosyalarıyla eşit.

## DOĞRULA
Python3.13.5/Tk8.6/Xvfb gerçek LA05App/ProtocolWorkbench/worker, sentetik disk LA04/LA02. Dosya seçici/onay ve iptal eşzamanlama fixture. İlk 2/2 PASS, ana ölçüm kanalı onarımı sonrası aynı 2 yeni metod 2/2 PASS 3.986s; R35 kök ve R34 ordinal 2/2 etkilenen native PASS 3.405s. Önceki koşular yeni metod olarak sayılmaz. Ref CH1 (4,6,9) HIGH200/LOW300/T500µs, taşınmış aday LA02 CH1 (23,24,27) HIGH100/LOW300/T400µs; R26 eski A/B20/27. Onay reddi, aynı ve farklı kayıt onayı, sahte tick/süre/ordinal reddi, diğer kaynak/rapor değişikliği, gerçek worker iptali, ana dalga ve mini imleç/ortak fit, hafıza/tolerans/profil, ham veri/rapor/hafıza byte equal; callback hatası yok. TR/EN 800×600 gerçek kabul, iki gerçek 1024×720 görsel incelendi. Fiziksel ölçüm değil. Son kabulden sonra ürün kodu değişmedi.
Komutlar host dizininde:
- R36_VISUAL_DIR=../evidence xvfb-run -a -s '-screen 0 1280x1000x24' python -B -m unittest -v test_wave_pair_cycle_navigation
- xvfb-run -a python -B -m unittest -v test_wave_pair_focus_root test_wave_pair_preview_cycles.CycleTests.test_native_cycle_ordinal_both_languages
r36-final.log SHA256 62b8995fb1f2398775237bc4f5923005b352ac435ffcad3c70ff32e87a480463
r36-affected-final.log SHA256 e62aba0c3a0d98c34be3c75a9324fd226337a5db5bd963f0c7579899f9a6f9d9
R36-TR.png 80580 bayt SHA256 fcc37a959cad624586ed478fb1e7419b847e690dccdff73923172a6d3cca00dc
R36-EN.png 83261 bayt SHA256 b10462920527b39427444d2ec266cb7b03eb53cc56428259bb16e27a3879dcfb
Pillow yalnız görsel kanıt için; ortam/font/path bağımlı piksel, deterministik byte garanti yok.

## TESLİM ET
LA08-R43-R36-Native-Checkpoint.zip 5152890 bayt SHA256 2c2bb5549fd17d355d117ed670957c10493891eb60b2293e1858a907e4d8c679,80 CRC/79 manifest bağımsız restore/hash/byte PASS; DEVIR_R36.md 6763 bayt SHA256 bfb6f5f4a84a4e3e9669a68f9acb5d0faf8b4bc95fec2e68761cf2c22826823f. 40 host Python, özgün R35 ZIP history içinde byte eşit, eski manifestler özgün revizyonlarına ait, tam repo değil. Ayrı dizinde unzip ve sha256sum -c MANIFEST.sha256. ZIP/PNG geçici sohbet teslimi, rutin main/Library yüklemesi yok. 6 değişen/2 yeni/0 silinen,556 blob beklenen minimal diff; canlı HEAD/tree/parent ve 8 teslim blobu ayrı readback ile doğrulanır. R21–R35,145–163,ÜRÜN01–05,P03 50/50 commit,24 ZIP/22 benzersiz,1019 CRC/997 manifest,45957/47628 özgün bayt ve R35 4+2+3+1+2 tarihsel PASS korunur. Özgün R34 ZIP erişimi açık. R10–R14 ve tam Run10 PERSISTENCE_OPEN,21 Aralık 2026 süre engeli,G0 PARTIAL,G1 BLOCKED,G2 OPEN. Yeni Actions 0; canlı bütçe sorgulanmadı (kullanıcı yasağı). Work çalıştırılmadı; sistemin yönlendirme isteği reddedildi. Codex/Library/PCB/üretim/diğer proje/otomasyon yok. TESPİT ET → ÜRET → GELİŞTİR → DOĞRULA → TESLİM ET;%70/%20/%10 planlama hedefi. WORK KULLANMA,Work moduna yönlendirme yapma,Codex kullanma,sonraki tüm devirlerde bağlayıcı. Expected-HEAD force:false [skip ci]. Kullanıcıdan teknik işlem isteme.
Önerilen R37: aktarılan gerçek çevrimin orta düşen kenarını ana dalgada geçici kaynak/CH/tick kimlikli marker olarak göster; zoom/pan ve R8 işaretini koru. Yeni kayıt/otomatik arama yok; yeni kapsam yalnız devam komutuyla.
