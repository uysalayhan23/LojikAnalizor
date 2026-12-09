# 147 — LA08-R43-R21-C02: gerçek veri yolu bütünleşmesi ve profil ayrımı
2026-12-09 — PARTIAL, çalışan R20 korunur; tam LA05 native kabul açık.

## Taban ve kaynaklar
M1.82 HEAD 0343a79a19c08d9bd48d5adf3d3c73eb5889c5c6, tree 9e3eb5021d99c4044bd08843b0dab6621cd38f46, parent 1adee3247932907360a940c1b5491be70126897b. Canlı507 blob; M1.81 farkı503 birebir/2 yeni/2 belge değişen/0 silinen/+37962 bayt. AGENTS ve146 tam okundu; manifesto M1.82 taze erişildi, koruma/teslim bölümleri ve R21 delta gözden geçirildi, eski M1.81 tarihsel okumaları korunur. Ürün standardı V1.0 ve 4A/4B bağlayıcı. Önceki /tmp/la43r21 ve /mnt/data/LA08-R43-R21-C01 bulunamadı; doğrudan GitHub DNS ve public raw erişimi başarısız. GitHub connector içeriği fiziksel aktarımı başarıyla yapıldı. C01 yama SHA256 2fe6f33dc8adb71b3ac9251da282b3c125a1d770badf8f86fdf493f887d26f52,31338 bayt blob c7834bd7d141e3e04bd9a14226f33f86759cc79d. Connector ortamında özgün R20 taban ve C01 yama 5/5 çıktı SHA256 birebir doğrulandı. C01 5+2 tarihsel testleri tekrar edilmedi.
Fiziksel16 özgün host kaynağı Git blob eşit, /tmp/la43r21c02/host:
- capture.py 1cd113cf717384655ea3ad4c44e0e39dbf21eb30
- event_core.py 243b07bca5471eaec9e6bf8f4b92f68760f2e2d2
- sequence_core.py bf9e31f1f504bd374b68af9575eaeb1c5543decf
- session_index.py c59ce077382bf5b09fdf7d76c35d640d1d0095ee
- timing_core.py 3a1995b28f02c37e60f01066e471751f0ab6e10d
- wave_edges.py 55c027ad4cf31531fc83f5ff6597aef91dfce1d1
- wave_view.py 3b7d114669b5f25f0efbe6e34eb2f1abf88471a1
- pulse_search.py 6f58590236e2aae8494e9ffedeee61415916b518
- diagnostic_jump.py b6dbaad98fe16e1603ed4f3e7c4dd76c0c0ad3bc
- wave_bookmarks.py aaf84a1f3846869baf09f4b72bbc4edbbd894a73
- wave_service.py 974293b0f277a819411afd68d734b09b53bf7fc8
- wave_policy.py f8a18727b3d66173a419c88cf91b24d01d9256ed
- wave_review.py b7e75091fd5559cf3f6ee45871d442ce24dc3853
- wave_group_review.py 185d6af35faedc3daddc5f62fd5b70a49f342c5b
- wave_group_evidence.py f961ab623ee221d9d7a154128dcd8f5b438a723d
- wave_record_review.py 8815c4896fd8611d57218cc11d9e9733b54d58f9
C01 wave_display_profile.py SHA256 4e86c0078f4842b461390bfad30f595b6e8b45dedd800c6378ec7ca59a06db28, C01-wave_display_controls.py SHA256 f28679f28ea34853b9ef45a825de1a79fb03849bcebe9d54a15c3b83d60f5aeb fiziksel eşleşti. İlk kopyalama satır farklılıkları kimlik doğrulamasında yakalandı, çalışma öncesi düzeltilip doğru SHA doğrulandı.

## Gerçek ürün delta
[LA08_R43_R21_C02.patch](LA08_R43_R21_C02.patch) 24842 bayt, SHA256 8b4f2ff387a18ef62f48b0032d49d6cb4e5d287a93533d0df2f7209bb36d0307, Git blob 4fd4501236f2377de182c6518649e5c736cb554f. C01 üzerine artımlı uygulanır, tek başına R20 üzerine uygulanmaz. Yama fiziksel ve connector byte/SHA eşit. 4 çıktı: wave_display_controls.py 5724 bayt SHA256 6e04e6a57dcb5553af87c35928f84dc1062303a10f3957bcf938a70a074dd781; gerçek yeni TR/EN düğme adları Görünümü kaydet/yükle, Save/Load display, görüntüleme JSON dosya seçici türü; R15 tolerans profili ile karışma azaltıldı. Profil çekirdeği değişmedi. wave_workbench.py 16383 bayt SHA256 fbfd1a4c97aedd08a102b5d1842beb499e32d0e754a3aee2f0556591a157ecca; 6 kaynak ankrajı/3 diff hunk, tam teknik isim ortak kaynak/hedef ve bağımsız A/B durumunda birer kez, sayısal alanlar ve gizli notlar fiziksel CH kimliğiyle. Bu footer değişikliği connector ortamında exact C01 üzerine uygulama kontrolü PASS, yerel native draw kabulü NOT_RUN; gerçek kompakt çizim başarısı iddia edilmez. 16 özgün motorun hiçbirinde ürün değişikliği yok. Yeni bağımsız ekran veya otomatik eşik yok.

## Yeni kabul (gerçek)
validation/r21_c02_data_path.py 7503 bayt SHA256 5e1132c1e7895f3656c0955ef166433f8c20eeffa6875221141b1abd2447a42c; Python3.13.5, gerçek Tk/Xvfb, 1 test metodu/iki dil alt koşulu PASS0.197s.
`PYTHONPATH="$PWD/host" xvfb-run -a python -B validation/r21_c02_data_path.py`
Log SHA256 ee58f95a15baf3520b109469ab4539044b929b6919001e1b660e9d7ea7322f0e. Gerçek log:
```
.
----------------------------------------------------------------------
Ran 1 test in 0.197s

OK
TR r12.json 1047 bytes byte-identical
TR r13.json 1212 bytes byte-identical
TR r15.json 203 bytes byte-identical
TR r13.csv 880 bytes byte-identical
TR r14.csv 990 bytes byte-identical
TR r17.csv 1316 bytes byte-identical
TR r18.csv 550 bytes byte-identical
EN r12.json 1047 bytes byte-identical
EN r13.json 1212 bytes byte-identical
EN r15.json 203 bytes byte-identical
EN r13.csv 880 bytes byte-identical
EN r14.csv 990 bytes byte-identical
EN r17.csv 1316 bytes byte-identical
EN r18.csv 550 bytes byte-identical
```
Sentetik LA04 fiziksel dosya, CH1/CH8 +300/-700/+1300 us gerçek memory.capture ve source fingerprint; görünüm değişiminden sonra yeniden ölçüm satırları birebir. 7 çıktı formatı x2 dil=14 bayt eşitliği, 14 bağımsız test değil. Gerçek profil UI düğme/filtre, yanlış profil türü reddi iki yönlü, zoom/ham/kaynak SHA/CH fiziksel numara/ölçüm ve R8 prepare ile memory.restore çekirdekleri PASS. Tk layout/draw test fixture; tam root değil, gerçek R8 UI işaret ve gerçek restore UI NOT_RUN. Fiziksel/Windows/COM NOT_RUN.

validation/r21_c02_native.py 11145 bayt SHA256 1cecec396c8dd93afc2754345357d367bc4f7a4077639fb7d2e088a2972ac889; gerçek LA05App ve ProtocolWorkbench kök menü, actual bookmark UI, gerçek R8 UI, görünürlük ve gerçek canvas, profil öncesi/sonrası 7 çıktı ve alias tekillik kabulü tasarlandı, fiziksel py_compile PASS, native test NOT_RUN. Test gerçek root helper bağımlılığı olmadan yazıldı. C02 yerel ve connector aktarılan 3 dosya SHA eşit; footer dahil 4 çıktı exact patch uygulanması connector düzeyinde doğrulandı. R20/R19/R11/R9 ve R12-R18 etkilenmiş native regresyon NOT_RUN.

## Fiziksel checkpoint ve sonraki adım
Geçici sohbet ZIP LA08-R43-R21-C02-Fiziksel-Checkpoint.zip 41559 bayt SHA256 9d21b6720dc50b670ca5b26e8a7b86dd8ee8cddc4f5e076d49931dd4a5ffde2c,25 CRC/24 manifest bağımsız restore birebir PASS, file_00000000bbb08243981fb5aeb4608bc6. Bu ZIP main veya Library'ye yüklenmedi; fiziksel oturum devri kolaylaştırmak için geçici sohbet dosyasıdır, kalıcı kaynaklar main'dedir. Sonraki oturum erişilebilirse ZIP'i doğrudan doğrula ve geri aç,16 özgün dosyayı yeniden aktarma. Önce gerçek yerel LA05 import zincirinde eksik 8 özgün modül: gui.py 96b91f38415f28f8412980e3fdbed0e8665cf2df,gui_la04.py abd7a8e2635945188aa19eaba0245c5c853dd7fe,gui_la05.py 9fe5d27ace245632bceaa24a84b02b1d15dd0ff6,workbench_sections.py c954a814111c101993513a807fad31a3f77b2cc3,wave_bookmark_gui.py 37e378d0e9fb0c04b131b40d5007efcdde82ed14,wave_workbench.py 4aa955c7c5f075723bef1839511994428210ecba,analysis_core.py a0506da101d73e0d91c7f46d2d80dc3a7c3da350,dwell_reference.py 2272191efd8e1b8162538cf2e05ef4734ebb7de0. Gerçek LA05 offline yolunda serial importları lazy, yerel pyserial yok; COM/fiziksel test yapma. C01 ardından C02 yamaları ayrı temiz R20 ağaçta uygula (checkpoint'teki controls zaten C02, tekrar yama uygulama; C01 fiziksel kopyası ayrı). Yeni native test `PYTHONPATH="$PWD/host" xvfb-run -a python -B validation/r21_c02_native.py`; gerekli etkilenen gerçek native kabul. Önceki 5+2 ve C02 veri yolu aynı kaynakta tekrar edilmez. Tam gerçek kabul ve gerekli koruma tamamlanırsa aktif host kaynakları kontrollü main teslimi. Bu checkpoint'te aktif host değişmedi. Yeni test/rapor döngüsü veya yeni kapsam açma.

## Koruma
R20 1+4, R19 1+2, R18–R13 her biri2+1,R12 2,R11 2,R10 2,R9 2,R8–R4 her biri1,R3 2,R2 8,R1 6,R43 12,R42 15,R42-R1 6,R42-R2 5,R41-R1 13 tarihsel PASS; ÜRÜN01–05 ve P03 50/50 commit,24 ZIP/22 benzersiz,1019 CRC/997 manifest,45957/47628 özgün bayt korunur. G0 PARTIAL,G1 BLOCKED,G2 OPEN. R10–R14 ve tam Run10 PERSISTENCE_OPEN,21 Aralık2026 süre engeli korunur. Actions read-only metadata10 run/10 attempt,0 active,workflow active; yeni koşu yok. WORK KULLANMA, her devirde Work yasağı; Actions/Library/PCB/üretim/diğer proje/otomasyon yasak. Expected-HEAD force:false [skip ci]. ÜRET–DOĞRULA–TESLİM ET. Kullanıcıdan işlem isteme.
