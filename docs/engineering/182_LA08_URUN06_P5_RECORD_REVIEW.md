# 182 — LA08 ÜRÜN06 P5 kayıt inceleme ve gerçek LA05 kapanışı
2026-12-10 · M1.118 · H0 hedefli yazılım teslimi. Donanım kabulü değildir.
## Taban ve fiziksel kaynak
P4 ürün tabanı add1129c7a5ca07bcd437af4d9e69c9cc894fc4c / 6db54152dd697514ece14dee8afd6e0990ba76b9. Bağlayıcı politika checkpoint M1.117-HWPLAN 416917ae925166b6de17526af30d62ea97bf1dc7 / 052d6a2a0491b2d9905dc8b31f0659d5d49b8267, 600 blob. Önceki ROOT PARTIAL2 arşivi 244341 bayt SHA256 c6f11b186d31b864dc90e55c326c0557bfa202002d2f0b1ca20dbed61fa036ab, 40 CRC/39 manifest tarihsel korunur. 26 özgün kaynağa 15 gerçek R43 bağımlılığı, 180138 bayt eklendi; 41 özgün Python dosyası 329238 bayt, tamamı pinned Git blob eşit. Tam repo değildir. P4 büyük checkpoint 14883565 bayt özgün SHA256 1827886fe788cac9f3a7b2c7208ae12f728445bf0c37e9a913878277c04c8878 erişimi hâlâ açık; yeniden üretildiği iddia edilmez.
## Ürün kapsamı ve kaynaklar
Mevcut P5 adayının üç dosyası ve iki kabul testi birebir, toplam 41934 bayt, net host +34939 bayt; P1/P2/P3/P4/R43 motorları değişmedi. Yeni yazılım özelliği eklenmedi. Aktif kayıt veya seçili bulgunun kaynağı SHA256/metadata/gerçek gözlenen noktalarıyla doğrulanır, kayıt kapsamı ve terminal/gap/LOST/önek sınırları özetlenir. LA02 bağımsız bloklar birleşik zaman ekseni sayılmaz, dış gözlem UNKNOWN, fiziksel arıza veya nedensellik sonucu çıkarılmaz. Seçili gerçek nokta mevcut R43 Jump olarak hazırlanır; gerçek ana dalga Konumu aç ile tekrar doğrulama, farklı kayıt için açık onay, Vazgeç ile iptal. Özet satırına sahte konum verilmez. P4 export ve sepet davranışı korunur.
| Host kaynak | Git blob | Bayt |
|---|---|---:|
| service_report_gui.py | 6f2777cb5ae8d78c85d8f730d0d5bc35699ecb67 | 12993 |
| service_review.py | fab3b15f55f5adc0d8e8968dccd6e19f93663294 | 7538 |
| test_service_review.py | 5b451d62aa925939e05d8e4fda9d9c43e34e975a | 10451 |
| test_service_review_root.py | b2745290e799b6f3baf9bb4a0cdcf4fe8a1ff703 | 7431 |
| test_service_review_controller.py | 8a93f5f361e5c76b4fa5e4a2211b4eaf6d11a08d | 3521 |
## Hedefli kabul (yeni)
Linux native Tk/Xvfb 800x600x24, gerçek LA05App ve ProtocolWorkbench, TR/EN. Gerçek R43 renderer diagnostic_jump tag, gerçek prepare/stage/apply/poll; aynı kaynak, farklı kaynak ret/onay, staging sonrası kaynak değişimi reddi, discard, gerçek nonempty bookmark ve A/B yapılandırması, sepet ve ham kayıt byte korunumu. Sentetik LA04 kayıtları; factory yalnız pencere referansı/test planlaması, askyesno test girdisi, ürün davranışı simüle edilmedi. P1/P2/P3 fixture gerçek çekirdeklerden; her eski menü/regresyon yeniden çalıştırılmadı.
Komut: host dizininde P5_ROOT_VISUAL_DIR mevcut bir dizine ayarlanarak timeout 45 xvfb-run -a -s '-screen 0 800x600x24' python -B -m unittest -v test_service_review_root.
Gerçek log:
    test_real_la05_root_tr_en (test_service_review_root.FullRootTests.test_real_la05_root_tr_en) ... ok
    
    ----------------------------------------------------------------------
    Ran 1 test in 1.848s
    
    OK
Log SHA256 7a07cebc460acce9c28e93c899deb45a60823f560c87df6107f1684713eb0664. TR ekran d26b40cc9757affe5caee953a7f86187db9e419d35c496c7d14a62350e178df5; EN ekran 8d252931abb81f0d7d7fc7c88023a4e19c1e562528f012015efe5b284298ae7a.
Önceki panel/çekirdek 2/2 ve sınırlı controller 1/1 tarihsel korunur, yeniden çalıştırılmadı. Yerel teslim LA08-URUN06-P5-KAPANIS.zip 478687 bayt, SHA256 1e04bab0b6110e3a1977d2ed5e3c00708d7f53d39bd2183bddc500e5b3d179fe, 53 CRC / 52 dosya byte restore PASS; 41 özgün, 5 aday, kaynak manifesti, nested tarihsel checkpoint, log ve iki native ekran. Tam/nested ZIP main veya Library'ye yüklenmez. Dağıtım: tam repo host kaynaklarıyla Python/Tk, canlı COM için seri port desteği; host/gui_la05.py mevcut uygulama girişi. Bu kullanıcıya kurulum görevi veya Windows EXE teslimi değildir.
## Sonraki bağlayıcı kapsam
H0 P5 hedefli yazılım kabulü tamamlandı; H1 G1/G2 güvenlik/koruma mimarisi sırada; P6 yok. 182A ve docs/product/06_DONANIM_ONCELIKLI_YOL_HARITASI.md bağlayıcı. G0 PARTIAL, G1 BLOCKED, G2/G3 OPEN, G4/G7 BLOCKED, G5 PARTIAL, G6 NOT_EXECUTED. Windows/COM/fiziksel NOT_RUN, toplu Tk timeout OPEN, Run10/R10–R14 PERSISTENCE_OPEN, 21 Aralık 2026 süre sınırı, R34 özgün ZIP engeli. Yalnız aynı main expected-HEAD force:false [skip ci], Work/Codex/Actions/Library/diğer proje/otomasyon yasak; PCB/üretim kapıları aşılmaz. Kullanıcıdan teknik işlem isteme.
