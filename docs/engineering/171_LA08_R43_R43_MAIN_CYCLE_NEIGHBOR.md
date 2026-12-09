# 171 — LA08-R43-R43: doğrulanmış komşu çevrime geçiş
2026-12-09 — hedefli gerçek LA05 yazılım kabulü PASS; tam regresyon/Windows/COM/fiziksel NOT_RUN.

## TESPİT ET
M1.106 canlı HEAD 51b29d0537f2122115b6760f6526e62d69d4fee7, tree 07a5f27fe1ea2d77d253eb6da3702339897988b3, parent c6a39a03070e9636fb5943801925dcca3cddc24e,568 blob. AGENTS, ürün standardı,170 devir ve DEVIR_R42 okundu; M1.106 manifestosu önceki eksiksiz okunmuş M1.105 metnine ters dönüşümle tam eşit. R42 özgün ZIP 11641133 bayt SHA256 23c7d04ccdbb97809a052b2cd92c31a52ecd286963c6be4e3971c2bc1c9bb542,55 CRC/54 manifest fiziksel restore/sha PASS.46 host Python mevcut checkpoint'ten kullanıldı, kaynak kurtarma yok.

## ÜRET — GELİŞTİR
Ana dalga mevcut kontrol satırında kompakt ← Ç / Ç → (EN ← C / C →) düğmeleri. Ç/C çevrim/cycle kısaltması; 800×600 alanını korumak için seçildi. Yalnız R36 ile aktarılan geçerli marker ve aynı rapor snapshot, rol, fiziksel CH, iki mini imleç ve seçili çevrim bağlamı eşleşince gösterilir. R34 mevcut gözlenen çevrim listesinden aynı kanalın hemen önceki/sonraki ordinali ve birebir ortak yükselen sınırı kontrol edilir; farklı sayfa, gap, LOST, mini imleç aralığı dışı ve atlamalı arama yok. Erişilebilirlik kontrolü mevcut listeye bakar, otomatik kayıt taraması/otomatik geçiş yok. Her geçişte açık onay, hedef yol/P/CH/tick ve A/B değişikliği belirtilir. R36 prepare_cycle_navigation tam rapor ve iki kaynak SHA256, özgün/effective yollar, gerçek ardışık kenar, kesintisiz blok kontrolü yeniden çalışır; ayrıca eski ve hedef çevrim ilişkisi yeniden doğrulanır. Worker sonucu aynı marker/rapor/selection/cursor/visibility bağlamına ait değilse kurulmaz. Başarılı geçiş A/B'yi yeni gerçek başlangıç/bitişe taşır; R37/38/39 ölçümü yeniler, R42 geri dönüş slotunu temizler, mini ordinal değişir ama mini viewport ve imleçler korunur. R40/R41, R26, profil/R8, ham veri/hafıza/tolerans değişmez. Onay reddinde ana ve mini durum korunur. İptal veya doğrulama hatasında R36 gibi rapor incelemesi geçersizleşir, eski ana dalga ve geçerli R42 slotu korunur; devam için raporu yeniden doğrula ve R36 ile çevrimi aç. Kaynak stat kontrolü tam SHA taraması değildir; R36 tam SHA kapısı her geçişte korunur. Yeni bağımsız ekran, kalıcı kayıt, genel undo, otomatik arama, tolerans, fiziksel eşzamanlılık/emniyet/nedensellik/PWM kesinliği yok.

| Dosya | Bayt | Git blob |
|---|---:|---|
| host/wave_workbench.py |31956|a8c17bcf1d3fa5f75ee086bc446a237c99aa6a99|
| host/wave_pair_report_review.py |10867|574ac7edde542490394e9c3c1556422c90368e64|
| host/wave_pair_report_review_gui.py |41578|b3748c21a0b86665601d0793933be1a638ffb727|
| host/wave_bookmark_gui.py |31229|a2d14920434dbdd698cc465ce82dffe481034662|
| host/test_wave_cycle_neighbor.py |10911|e1ec2012d9bb3ccdb27e88774788733fb4315a53|
5/5 uzak nesne yerel kabul kaynağıyla eşit;42 eski host Python birebir,4 değişen,1 yeni,47 toplam.

## DOĞRULA
Gerçek LA05App/ProtocolWorkbench/worker, Python3.13.5/Tk/Xvfb, sentetik LA04/LA02 disk kayıtları; onay/iptal fixture. İlk 2 metoddan 1 FAIL: rapor seçim değişiminde ana düğme pasifliği poll'a kalıyordu; anında refresh_cycle_neighbors onarımı. Son 2/2 PASS 2.749s (çekirdek komşu, gerçek TR/EN native): referans 4→6→9 T500 µs ve 9→14→17 T800 µs ileri/geri, ilk/son sınır, yapay gap listesi reddi, yanlış yön, onay reddi, gizli CH, rapor seçimi, gerçek iptal, diğer kaynak mutasyonu, R42 slot temizleme/koruma, mini fit/imleç ve profil, ham dosyalar byte eşit, callback hatası yok,800×600 dalga >=150 px ve düğmeler pencere içinde. Ek gerçek LOST sonlandırmalı LA04 ve yarı açık seçili aralık sınırı 1/1 PASS 0.062s. Ek fixture ilk denemede son kenardan sonra gözlenen örnek eksik olduğu için mevcut güvenli capture reddetti; ikinci deneme mevcut rapor dosyasına yazmayı mevcut güvenlik reddetti. Örnek ve ayrı yeni rapor yolu düzeltilince PASS; ürün kodu değişmedi. Böylece 3 yeni metod PASS (2 çekirdek,1 iki dilli native); 2/2 etkilenen native PASS 8.077s (R42 viewport dönüşü,R36 aktarım/iptal). Yeni R8 navigasyon veya ayrı çok sayfalı native testi yok. Gerçek TR/EN 1024×720 görüntüler incelendi; fiziksel ölçüm değil. Pillow yalnız görsel kanıt.
Komutlar host dizininde:
- R43_VISUAL_DIR=../evidence xvfb-run -a -s '-screen 0 1280x1000x24' python -B -m unittest -v test_wave_cycle_neighbor (ilk iki metod, LOST eklenmeden)
- python -B -m unittest -v test_wave_cycle_neighbor.NeighborTests.test_actual_lost_terminal_and_selection_boundary
- xvfb-run -a python -B -m unittest -v test_wave_cycle_view_return test_wave_pair_cycle_navigation.CycleNavigationTests.test_native_transfer_confirmation_cancel_and_preservation
r43-first.log SHA256 6acba34298400316169b4bcad01c437baea79086a5607e206ebec01af0be0c56
r43-final.log SHA256 7c74ca9eaa1a17b7072704a86319e0c1af973a183ebb74135b6a5ae992f718e3
r43-lost-final.log SHA256 71f6fb56da49098aa41a2c6a751f941a174a630e7b9c4a2a9381ee52fd6cabe8
r43-affected.log SHA256 f24dffd473f278b2a9210694990a32cee60f2209ffa99b2eb14f3d4821c226f1
R43-TR.png 98425 bayt SHA256 7b5c7a2854021243de8c456c7358435b922be7757f83a43f1d7141ed71b39b29
R43-EN.png 97850 bayt SHA256 b8c504739320bd5703481d19fa3f0e09dd91412b7ef9adcfdff017443bc612f4

## TESLİM ET
LA08-R43-R43-Native-Checkpoint.zip 11956466 bayt SHA256 3cd0b6d6fdb5a1cfbd475d487515e4d10ff01a8cb1b7a75d7b0122190a452fde,60 CRC/59 manifest bağımsız restore/hash/byte PASS. DEVIR_R43.md 6869 bayt SHA256 1c7c52131559cefb2bb3d141a57b69108bc43f103552f21f93db1156923ffdcc.47 host Python,R43.patch (4 değişen+1 yeni gerçek kaynak), yeni kanıtlar ve özgün R42 ZIP tek kopya history altında; önceki zincir onun içinde. Tam repo değil. Ayrı dizinde unzip ve sha256sum -c MANIFEST.sha256. ZIP/PNG rutin main/Library yüklemesi yok. Beklenen M1.107 minimal 7 değişen/2 yeni/0 silinen,570 blob; expected-HEAD force:false [skip ci], uzak readback ayrı. R21–R42,145–170,ÜRÜN01–05,P03 50/50 commit,24 ZIP/22 benzersiz,1019 CRC/997 manifest,45957/47628 özgün bayt korunur. R34 özgün tam ZIP erişimi açık. R10–R14/tam Run10 PERSISTENCE_OPEN,21 Aralık2026 süre engeli,G0 PARTIAL,G1 BLOCKED,G2 OPEN. Yeni Actions 0; canlı bütçe sorgulanmadı. WORK KULLANMA,Work moduna yönlendirme yapma,Codex kullanma; sonraki bütün devirlerde bağlayıcı. Actions/Library/PCB/üretim/diğer proje/otomasyon yasak. TESPİT ET → ÜRET → GELİŞTİR → DOĞRULA → TESLİM ET;%70/%20/%10 planlama hedefi. Kullanıcıdan teknik işlem isteme.
Önerilen R44: ana dalgadaki komşu çevrim düğmelerine mevcut sıra/toplam ve neden geçiş yok (ilk/son, kayıt boşluğu, rapor bağlamı) açık TR/EN gösterimi; yalnız mevcut doğrulanmış liste, otomatik arama yok. Mevcut 800×600 yerleşimi koru. Yeni kapsam yalnız devam komutuyla.
