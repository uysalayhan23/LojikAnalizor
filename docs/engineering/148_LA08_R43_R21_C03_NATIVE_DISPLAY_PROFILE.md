# 148 — LA08-R43-R21-C03: gerçek LA05 native görüntüleme profili teslimi
2026-12-09 — R21 yazılım hedefli kabul PASS; Windows/COM/fiziksel ve tam regresyon açık. Donanım üretim kapısı değildir.

## Taban, fiziksel kaynak ve kapsam
M1.83 HEAD 16ee382b2937719aea7fa7c5ff57b6d01284b160, tree e455d8d726e69ebf85aebad4ebbbd0d357dccca3, parent 0343a79a19c08d9bd48d5adf3d3c73eb5889c5c6; 509 kaynak. AGENTS ve147 eksiksiz okundu; canlı manifesto tam içerik olarak alındı, bağlayıcı yetki/koruma/teslim hükümleri ve R21 kaydı incelendi. Tarihsel tüm belge içeriklerinin bu tur tek tek yeniden okunduğu iddia edilmez. C02 fiziksel checkpoint ZIP41559 bayt SHA256 9d21b6720dc50b670ca5b26e8a7b86dd8ee8cddc4f5e076d49931dd4a5ffde2c,25 CRC ve24 manifest yeniden geri açma PASS; ayrı /tmp/la43r21c03. 16 özgün motor yeniden aktarılmadı. Kalan8 özgün modül gerçek connector içeriğinden fiziksel alındı, 147'deki pinlerin 8/8'i eşit:
- gui.py 96b91f38415f28f8412980e3fdbed0e8665cf2df
- gui_la04.py abd7a8e2635945188aa19eaba0245c5c853dd7fe
- gui_la05.py 9fe5d27ace245632bceaa24a84b02b1d15dd0ff6
- workbench_sections.py c954a814111c101993513a807fad31a3f77b2cc3
- wave_bookmark_gui.py 37e378d0e9fb0c04b131b40d5007efcdde82ed14
- wave_workbench.py (özgün) 4aa955c7c5f075723bef1839511994428210ecba
- analysis_core.py a0506da101d73e0d91c7f46d2d80dc3a7c3da350
- dwell_reference.py 2272191efd8e1b8162538cf2e05ef4734ebb7de0
İlk sıkıştırılmış dwell aktarımı hatalıydı; kabul edilmedi, özgün UTF-8 içerikle yeniden alındı ve blob eşleşti. Doğrudan raw GitHub DNS erişimi yok. 24 özgün çalışma modülü gerçek; 145'teki64 kaynak kümesinin tamamı fiziksel aktarılmadı, kullanılmayan lazy araçlar bu hedefli kabulde gerekmedi. Pyserial yok; offline gerçek GUI yolu çalıştı.

## Aktif kaynak teslimi
C01/C02 özgün yamalar korundu. Yerelde R20 üzerine 17 C01 kesin ankrajı uygulanarak C01 wave_workbench SHA256 18714c629d3fa7902182f3d6c2a38ccc7fc9e868463f93a344b174f6bd048847, ardından fiziksel C02 footer diff git apply ile hedef C02 SHA256 eşit. Diğer C02 kontrol/profil kaynakları checkpoint'ten exact. Uzak aday bağımsız olarak iki tam yamadan hunk context/count kontrolü ile oluşturuldu. Aktif beş dosyanın yerel ve uzak Git blob kimlikleri birebir:
| Yol | Bayt | Blob | SHA256 |
|---|---:|---|---|
| host/wave_workbench.py |16383|617303197253760079dd69f32630026f44fdcca6|fbfd1a4c97aedd08a102b5d1842beb499e32d0e754a3aee2f0556591a157ecca|
| host/wave_display_controls.py |5724|b424cce9028fcbd7b6ccabd0cc98d5f3b62a22f3|6e04e6a57dcb5553af87c35928f84dc1062303a10f3957bcf938a70a074dd781|
| host/wave_display_profile.py |4782|585395657628c2916fcf7376c68b1fe0089b24c9|4e86c0078f4842b461390bfad30f595b6e8b45dedd800c6378ec7ca59a06db28|
| host/test_wave_display_profile.py |4163|6c08022b7d5502cafba394b8daa48658f479dd1a|48ed04dc6f10cef09c407e43ac20ec85314c81b6ba2b93220388822b0c101c47|
| host/test_wave_display_integration.py |11145|73c63caeeb1452245a6781c5c01e79aa94b7862c|1cecec396c8dd93afc2754345357d367bc4f7a4077639fb7d2e088a2972ac889|

Son test, C02 validation/r21_c02_native.py ile bayt eşit olup normal host test keşfine alınmıştır. C01 core test önceki 5/5 kabulün birebir kaynağı; tekrar çalıştırılmadı. Yeni bağımsız ekran yok. Teknik kanal adı CH1..8 fiziksel numarasıyla birlikte; Latin/Türkçe NFC,24 karakter, kontrol/bidi/emoji reddi. Kesin LA05.wave-display/1 şeması; yalnız isim/görünürlük. Gutter ve imleç aynı geometri, CH prefix asla kesilmez, tam ad durum satırında. Gizli CH ölçümü ve gerçek renk korunur. Görünüm kaydet/yükle açık kullanıcı işlemi, no-overwrite atomik hard-link yayın, desteklenmeyen filesystem güvenli hata. Tolerans R15 profili farklı şema; ham veri/kaynak SHA/fiziksel ölçüm kimliği/CSV-JSON değişmez. Kullanıcı kılavuzu TR/EN güncellendi.

## Gerçek hedefli native kabul — Python3.13.5, Tk/Xvfb
Değiştirilmemiş 11145 bayt C02 native betiği, gerçek LA05App menü → ProtocolWorkbench → WaveWorkbench/BookmarkWorkbench. TR/EN,800x600, gerçek canvas, R8 stage/prepare/apply, kaynak doğrulamalı hafıza sakla/not/sınır/restore, gerçek seçili fiziksel CH1/8 +300 µs, gizli kanal ve renk, alias footer tekillik, görünüm dosyası kaydet/ezmeme/yükle, R15 ve servis şeması çapraz reddi, profil öncesi ve sonrası 7 çıktı x2 dil byte-equal, gerçek ham kayıt/SHA256 eşit. Dosya seçici/messagebox test girdileri sağlandı, ürün sınıfı/çekirdeği ikame edilmedi. Sentetik LA04 dosya; fiziksel saha ölçümü değil.
`PYTHONPATH="$PWD/host" xvfb-run -a python -B validation/r21_c02_native.py`
Log SHA256 f0901d4e7f8b9824f392c797453a3bf7fd6da40a5fe10168d6d198431f8a41e7:
```
.
----------------------------------------------------------------------
Ran 1 test in 1.610s

OK
```
Aktif checkout'ta yeni test `cd host; xvfb-run -a python -B -m unittest -v test_wave_display_integration` ile yeniden üretilebilir.

### Etkilenen özgün native regresyonlar — 4/4 PASS
Özgün dört test dosyası fiziksel blob eşit; hiçbir test gövdesi veya ürün sınıfı değiştirilmedi. Test-only bağımlılık daraltması: test_la08_r43_root e6d121413cd7985680c0ac444f7699aecb7a5ecf dosyasından RootChainTests.wait ve exists birebir; R9 için test_cycle_step_report_integration 8005a18be382576365b9705fe4a2d30c53299bce recording; R19 için test_wave_record_review 0cb78698b2c8b5cdc01a739b15ead310ee59508c sources, test_wave_group_evidence 57a92be08df2e80fc0f0993ab4533a04f5a8c08c fixture, test_wave_review dc2dca9d248ece990c22051c59b9486dceea4aea samples, test_wave_bookmarks e6b01ecd4eb119dbc82308e252b6938f34554708 recording işlevleri özgün gövdelerle ayrı test modüllerine alındı. Bunlar sadece test girdi/bekleme yardımcılarıdır; tam R7 teşhis zinciri kabulü veya tam bağımlılık testi değildir. Tam repo'da normal test importları kullanılabilir.
- R20 test_wave_visibility.py blob00824a03567961d9f046c7090254b7667e50692e, 1.451s PASS; renk, amplitüd, CH2/8, gerçek kenar satırı, gizli ölçüm ve +1300/+300 µs, son kanal kilidi, tümü geri açma. Log SHA256 03cb67d2675b88411ffb66cfc8fbc0140b91bc2714b38ee4a6a827651e42de71.
- R11 test_wave_pair.py blob d40c7f3b3c373823318538095204a85751a3090f, yalnız native metod 1.394s PASS; işaretli pozitif/negatif/0 gecikme, aynı tick/kenar, LA02/LOST. Log SHA256 4d1e274c00a4b0869e22c3adad1518d83a11c0ebbafe7dc90ae6222dba4b1065.
- R19 test_workbench_sections.py blob a886a300087d06c6b3ea1c72d0b404736f03df1b ve R9 test_wave_workbench.py blob 6823ed462badf535d6a07c80646707fd7792e280, 2/2 native metot 3.116s PASS; beş bölüm,800x600/1024x720, zoom ve A/B korunumu, farklı kayıt ölçüm dönüşü, gerçek R8 marker ve iptal, LA02/LOST. Log SHA256 1e5052ab5e6bf7de616afeab7a3dd89e491a864bcf52d79c73b69f159a45b3b1.
Gerçek log çıktıları:
```
test_native_visibility_and_measurement_both_languages (test_wave_visibility.VisibilityTests.test_native_visibility_and_measurement_both_languages) ... ok

----------------------------------------------------------------------
Ran 1 test in 1.451s

OK
test_native_independent_and_shared_modes (test_wave_pair.PairTests.test_native_independent_and_shared_modes) ... ok

----------------------------------------------------------------------
Ran 1 test in 1.394s

OK
test_native_collapsible_sections_and_resize (test_workbench_sections.SectionTests.test_native_collapsible_sections_and_resize) ... ok
test_native_page_zoom_marker_snap_and_cancel (test_wave_workbench.WaveTests.test_native_page_zoom_marker_snap_and_cancel) ... ok

----------------------------------------------------------------------
Ran 2 tests in 3.116s

OK
```
Yeniden üretim tam checkout:
`cd host; xvfb-run -a python -B -m unittest -v test_wave_visibility.VisibilityTests.test_native_visibility_and_measurement_both_languages test_wave_pair.PairTests.test_native_independent_and_shared_modes test_workbench_sections.SectionTests.test_native_collapsible_sections_and_resize test_wave_workbench.WaveTests.test_native_page_zoom_marker_snap_and_cancel`.
C03 1 yeni native +4 etkilenen native=5/5 gerçek hedefli PASS. C01 5+2 ve C02 1 test/iki dil/14 byte-equal tarihsel PASS; tekrar edilmedi. Yeni R21 testinin 14 eşitliği 14 ayrı test metodu değildir. Tam native araç/regresyon, Windows/DPI, COM ve fiziksel NOT_RUN. R21 yazılım hedefi tamamlandı, genel ürün nihai kabul değil.

## Koruma ve devam
R20 1+4, R19 1+2, R18–R13 her biri2+1,R12 2,R11 2,R10 2,R9 2,R8–R4 her biri1,R3 2,R2 8,R1 6,R43 12,R42 15,R42-R1 6,R42-R2 5,R41-R1 13 tarihsel PASS,ÜRÜN01–05, P03 50/50 commit,24 ZIP/22 benzersiz,1019 CRC/997 manifest,45957/47628 özgün bayt kayıtları korunur; arşivlerin erişim kapıları değişmez. R10–R14 ve tam Run10 PERSISTENCE_OPEN,21 Aralık2026 süre engeli,G0 PARTIAL,G1 BLOCKED,G2 OPEN. Actions metadata10 run/10 attempt,0 active,workflow active; yeni çalıştırma yok. Yalnız main,expected-HEAD force:false [skip ci], Work KULLANMA ve sonraki bütün devirlerde yasak açık. Actions/Library/PCB/üretim/diğer proje/otomasyon yasak. Yeni bağımsız ekran/otomatik eşik/fiziksel nedensellik yok. R21 yeniden test veya kurtarma döngüsüne dönülmez. Sonraki R22 (R43-R22) önerisi: mevcut Workbench üzerinde kullanıcı kontrollü iki gözlenen ölçüm çiftinin kaynak doğrulamalı karşılaştırması; farkın işaretli nominal değeri ve açık iki fiziksel CH/direction kimliği, mevcut tolerans ve ölçüm dosyaları değişmeden; yalnız kullanıcı seçimi, fiziksel nedensellik iddiası yok. %70 ürün,%20 dokümantasyon,%10 hedefli doğrulama. ÜRET–DOĞRULA–TESLİM ET, kullanıcıdan işlem isteme.
