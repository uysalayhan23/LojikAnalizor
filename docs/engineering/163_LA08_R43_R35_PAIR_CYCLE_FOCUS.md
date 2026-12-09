# 163 — LA08-R43-R35: gözlenen çevrim vurgusu ve gerçek LA05 kök kabulü
2026-12-09 — hedefli ürün kabulü PASS; tam regresyon/Windows/COM/fiziksel kabul NOT_RUN.

## TESPİT ET
M1.98 canlı HEAD ae0eca5777fd67cf1377cbdcd8e2596d9045bd9d, tree c88398ef732fe624431bfcb8738d08375d93a8c1, parent 4bb4174a6a05e15fb1891e96582357ac4690221e, 549 blob. AGENTS, tüm manifesto, ürün standardı ve 162 devir okundu. R35-REAL-REPORT-PARTIAL 1100281 bayt SHA256 72ac5895d813becdcf8d84225dcdc9c2eec3d9a712dc71c9958fbaff426b7df1,38 CRC/37 manifest fiziksel doğrulandı. 16 eksik statik ürün bağımlılığı 122453 bayt özgün Git blob/mode/byte kontrolüyle tamamlandı; önceki 16/104074 bayt yeniden aktarılmadı. Toplam 32 özgün ürün modülü 226527 bayt; üç gerekli özgün regresyon dosyası 28369 bayt. Tam R34 özgün ZIP bu turda erişilemedi; tam repo restore iddiası yok.

## ÜRET — GELİŞTİR
Mevcut Hafıza rapor inceleme alanında açık kaynak/fiziksel kanal seçimi, seçilen bağımsız çevrim ordinal'inin gerçek yükselen/düşen/yükselen tick'leri ve yalnız gözlenen kesintisiz HIGH (yeşil)/LOW (turuncu) parçaları. AB tek fiziksel kanal, ilk lane boyanır. Eksik kenar/yanlış seviye/boşlukta vurgu yok. Çevrime sığdır iki mini grafiğe ortak nominal pencere uygular; her iki imleç, ana dalga, profil, hafıza ve tolerans korunur. Yeni aralık, clear, hata ve iptal seçim/vurguyu temizler. R26 aynı doğrulanmış rapor navigasyonu seçimi korur. Kontroller mini dalga altı row14–16; R19 sınırlı kaydırma korunur. Ayrı ekran, otomatik arama, fiziksel saat eşleme, frekans/PWM/tolerans/emniyet/nedensellik iddiası yok. Kabul edilen önceki R35 GUI/helper adayları değiştirilmedi.

| Dosya | Bayt | Git blob |
|---|---:|---|
| host/wave_pair_report_review_gui.py |35131|9f2dd92ec828ca409939a55225cb0c687377f67d|
| host/wave_pair_cycle_focus.py |4489|e3da7314a78f619c5b688ad9513203fc4990ce12|
| host/test_wave_pair_cycle_focus.py |4554|c1778a84fc9a074129784c7fbfaf843c630663f8|
| host/test_wave_pair_focus_report.py |9507|eb95893474d09286a16b045fb5e4294c4a9473f3|
| host/test_wave_pair_focus_root.py |8126|768188f6ae21d3258306073822b494eebd3989be|

## DOĞRULA
Python 3.13.5 / Tk 8.6 / Xvfb. Gerçek LA05App menüsü, ProtocolWorkbench, SessionIndex, gerçek report/worker ve ana dalga; yalnız sentetik LA04/LA02 disk kayıtları, dosya seçici ve onay fixture, gerçek worker iptal eşzamanlaması. İlk kök 1/1 PASS 1.549s; genişletilmiş aynı metod 1/1 PASS 2.355s (iki kere sayılmaz). TR/EN, taşınmış iki gerçek kayıtlı ölçümün worker ile içe alınması, rapor SHA256, üç tick, iki mini imleç, fit/restore, bağımsız kaynak seçimi, R26 dönüşü, gerçek iptal, ana dalga ve RAM/disk hafıza/ham veri/rapor byte eşitliği; callback hatası yok. R34 native ordinal ve R19/R22 bounded memory/iptal 2/2 etkilenen PASS 3.410s. Önceki 4 bileşen+2 standalone panel+3 gerçek dosya kabulü tarihsel PASS, yeniden sayılmadı. Repo-native dosya harness yolu uyarlaması yapıldı; kök kabulünde fixture üretimi gerçek çalıştı. Tam suite çalıştırılmadı.
Komutlar host dizininde:
- xvfb-run -a python -B -m unittest -v test_wave_pair_focus_root
- R35_VISUAL_DIR=../evidence xvfb-run -a -s '-screen 0 1280x1000x24' python -B -m unittest -v test_wave_pair_focus_root
- xvfb-run -a python -B -m unittest -v test_wave_pair_preview_cycles.CycleTests.test_native_cycle_ordinal_both_languages test_wave_pair_compare_integration.PairComparisonIntegrationTests.test_native_bounded_memory_layout_and_cancel
- Bileşen: xvfb-run -a python -B -m unittest -v test_wave_pair_cycle_focus; dosya harness: xvfb-run -a python -B -m unittest -v test_wave_pair_focus_report.
r35-root-final.log SHA256 e8de31dd3451ccd6d4c2cc4c373a6e04ec7f95355c8b6615a1d0ffc4c12118c6; r35-affected-native.log SHA256 d314dff04bd6374dfa429bf8e4d2a09c78b76623fa77269dba0d8b9409a61084.
Gerçek 1024x720 LA05 kök görselleri (kaydırılmış iki görünüm, Pillow yalnız kanıt için):
- R35-LA05-TR-wave.png SHA256 0a0ecaf320a7f177652514a5da55e924299c955e58b0ae12808f942148c6640f
- R35-LA05-TR-controls.png SHA256 fc4bee04f5b95b0348e258577b90eacbed4fe6d0e4b5f71e3e6dcda9729b4ab4
- R35-LA05-EN-wave.png SHA256 b366fe59970cac294f56a0bb0f390c3365311fbb7e69a160ed29c5c72580ac29
- R35-LA05-EN-controls.png SHA256 7fe9c61da39e81aa19c0ec99d458f8234c0c87a76f64d485756382783b92e96a
Görsel pikselleri ortam/font/path bağımlıdır; byte-deterministik üretim iddiası yok. Fiziksel ölçüm değil.

## TESLİM ET
LA08-R43-R35-Native-Checkpoint.zip 2499828 bayt SHA256 eaf44fb520e4f4c276a385a0bfa513363188d8952f876460d8c2379fbfe36f5d,70 CRC/69 manifest bağımsız restore ve byte eşitliği PASS. DEVIR_R35_ROOT.md SHA256 4e8c8b5801eb0899427641c0d7025750811b450afee8fda4d4d63e86b7666ea0. ROOT_RECOVERED.tsv, özgün R34 GUI ve önceki üç R35 arşivi korunur. Restore: ayrı dizine unzip; sha256sum -c MANIFEST.sha256. ZIP geçici sohbet teslimi, GitHub'da yalnız gerekli kaynak/test/devir/kılavuz/indeks/manifesto; ZIP/PNG main/Library'ye yüklenmez. Tarihsel arşivler kendi manifestlerine aittir.
Beklenen minimal diff 4 değişen/5 yeni/0 silinen; önceki 545 blob birebir; nihai 554 blob. Bu belge commit öncesi yazılır; canlı HEAD/tree/parent ve uzak readback sonrasında ayrı doğrulanır. R21–R34,145–162,ÜRÜN01–05,P03 50/50 commit,24 ZIP/22 benzersiz,1019 CRC/997 manifest,45957/47628 özgün bayt tarihsel kayıtları korunur. R10–R14 ve tam Run10 PERSISTENCE_OPEN,21 Aralık 2026 süre engeli,G0 PARTIAL,G1 BLOCKED,G2 OPEN değişmez. 0 yeni Actions; canlı bütçe bu turda sorgulanmadı (kullanıcı yasağı). TESPİT ET → ÜRET → GELİŞTİR → DOĞRULA → TESLİM ET; %70/%20/%10 planlama hedefi. WORK KULLANMA, Work moduna yönlendirme yapma, Codex kullanma; sonraki tüm devirlerde koru. Actions/Library/PCB/üretim/diğer proje/otomasyon yasak. Yalnız main expected-HEAD force:false [skip ci]. Kullanıcıdan teknik işlem isteme.
Önerilen sonraki R36: seçili gerçek kaynak/kanal çevriminden açık kullanıcı onayıyla ana dalgaya kontrollü konum aktarımı, yeniden kaynak doğrulaması ve R26 eski A/B dönüşünün korunması; yeni kapsam yalnız devam komutuyla.
