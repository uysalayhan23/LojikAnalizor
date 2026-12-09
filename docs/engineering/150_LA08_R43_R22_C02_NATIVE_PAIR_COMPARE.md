# 150 — LA08-R43-R22-C02: iki saklı ölçümün gerçek LA05 bütünleşmesi
2026-12-09 — R22 hedefli yazılım kabulü PASS; genel fiziksel/Windows/COM/tam regresyon açık.

## TESPİT ET
M1.85 canlı HEAD 42acb2d89ed8464d08b91a439e8c22066d2dabb7, tree d75080e0aa32d2e7d95b3ca771ddfdbab912eb41, parent 8561fdb38ebcba8138f23655b2ffddb4fb58cb8e,516 kaynak. AGENTS, ürün standardı,149 ve M1.85 manifestonun 94441 karakteri 0–19000–38000–57000–76000–son ardışık kesitlerle eksiksiz okundu. Tarihsel bağımsız tüm eski belge içeriklerinin yeniden okunduğu iddia edilmez. C01 fiziksel patch25947 bayt SHA256 ec44ca0082ec93e7ead70da152f71c420ae210ecf21f7d66d745c5a7034ad595 blob f54118cbf11ac9c26884633b2692f7a975681635; yerel /tmp/la22 dört yeni dosya ve16 özgün motor exact, yeniden üretilmedi. C01 3/3 tarihsel PASS korunur. C02 eski checkpoint41559 bayt SHA256 9d21b6720dc50b670ca5b26e8a7b86dd8ee8cddc4f5e076d49931dd4a5ffde2c erişilebilir. Eksik 8 modül özgün Git içeriklerinden fiziksel tamamlandı,8/8 pin eşit:
- analysis_core.py a0506da101d73e0d91c7f46d2d80dc3a7c3da350
- workbench_sections.py c954a814111c101993513a807fad31a3f77b2cc3
- dwell_reference.py 2272191efd8e1b8162538cf2e05ef4734ebb7de0
- gui.py 96b91f38415f28f8412980e3fdbed0e8665cf2df
- gui_la04.py abd7a8e2635945188aa19eaba0245c5c853dd7fe
- gui_la05.py 9fe5d27ace245632bceaa24a84b02b1d15dd0ff6
- wave_workbench.py 617303197253760079dd69f32630026f44fdcca6 (aktif R21)
- wave_bookmark_gui.py 37e378d0e9fb0c04b131b40d5007efcdde82ed14 (özgün C01 yama öncesi)
İki aktarım kopyası (workbench_sections ve dwell) reddedildi, özgün metin/line hash ile onarıldı; ancak doğru blob eşleşmesinden sonra kullanıldı. Pyserial olmadan gerçek offline başlatıcı çalıştı. Yeni native test için gerekli tüm modüller artık fiziksel checkpoint içinde; lazy komşu teşhis araçlarının tam bağımlılıkları kapsam dışı.

## ÜRET — GELİŞTİR
Özgün C01 patch'in yalnız host/wave_bookmark_gui.py dört hunkı fiziksel git apply --check ve git apply ile uygulandı; mevcut dört yeni kaynak tekrar yamalanmadı. Aday 28439 bayt blob3e3b91b30f7f4826a8a05fd2f5e30b502167bb2a exact. Ürün kodunda ek onarım gerektiren native kusur tespit edilmedi. İki seçili gerçek ölçüm, ayrı kaynak yol+SHA256, sıralı fiziksel CH/yön/nominal periyot, yalnız karşılaştırılabilir durumda aday−referans işaretli fark. Eşdeğer olmayan çiftlerde delta yok; tolerans otomasyonu yok. Mevcut Hafıza bölümünde kontrollü doğrula ve aç; kaynak değişiminde geçersiz sonuç, farklı kayıt için onay, iptal/kapanış ve eski görünüm koruması. Ham veri ve mevcut JSON/CSV/tolerans şemaları değişmedi. C01 native test gövdesi değişmedi; yeni R19 etkisi ve gerçek worker iptali için ikinci metod eklendi. Beş aktif kaynak fiziksel ve connector bağımsız patch uygulamasında blob exact:
| Yol | Bayt | Git blob | SHA256 |
|---|---:|---|---|
| host/wave_bookmark_gui.py |28439|3e3b91b30f7f4826a8a05fd2f5e30b502167bb2a|4622ef1cf94c42a292dd1c5f3494b7e3dad20bf885f4649783482ee8684a6003|
| host/wave_pair_compare.py |1673|17f75e97e55d8efcc8eef3a846542ae766ca7cbf|9c8a3f8f81203bca0356f048edadb0651f3453f059cfef9bea85d3eccc88215c|
| host/wave_pair_compare_gui.py |6398|c959f4fd18798dc6986f88d7c89d75f571d9c787|773c7abfe609bcfdf916d2419eadd730ca892715705f623ee9e53c154d1e84b1|
| host/test_wave_pair_compare.py |6359|a260bc430c45cf3c1f8e4a1c3251938fa7463eb0|83f46cb07d440a6ff5e4b22583157190369641a5d685ef2f27419ee5f0016ca0|
| host/test_wave_pair_compare_integration.py |11438|95db59b0e5a1ade78711068bdff18fe990671bea|dc6d4f55547a7c61d2d13c90eda835151eed1e88e3d00fc3bfdac4cf7b1fd9e2|
R21 wave_workbench,display profile/controls, eski hafıza motoru, R8/R19 başlatıcıları değişmedi. TR/EN kullanıcı kılavuzu eklendi. Karşılaştırma anlık kaynak doğrulaması; canlı izleme, fiziksel bağlantı eşdeğerliği veya nedensellik kanıtı değil.

## DOĞRULA
Python3.13.5 gerçek Tk/Xvfb ve gerçek LA05App menü → ProtocolWorkbench → BookmarkWorkbench → karşılaştırma paneli. Sentetik LA04 dosyaları, gerçek kaynak okuyucu ve fingerprint/restore. Dosya seçici/onay test girdileri; ürün sınıfları ikame edilmedi.
1. C01 değişmemiş native metod: `cd host; xvfb-run -a python -B -m unittest -v test_wave_pair_compare_integration.PairComparisonIntegrationTests.test_real_native_two_saved_pairs`. TR/EN: -1000/+1000 us, farklı kenar grubu fark yok, ayrı path/SHA, açma reddi/onayı, gerçek A/B14/7, stale kaynak reddi, R8 aynı kayıt korunumu/farklı kayıt temizliği, R21 profil/zoom, kayıt byte eşit. Log r22-native.log SHA256 8a562b8a43599e6d67a89075ba0dd3de9de53b538c11fa9bfd13c298b35ce266.
```
test_real_native_two_saved_pairs (test_wave_pair_compare_integration.PairComparisonIntegrationTests.test_real_native_two_saved_pairs) ... ok

----------------------------------------------------------------------
Ran 1 test in 2.036s

OK
```
2. Etkilenen özgün R21 native test blob73c63caeeb1452245a6781c5c01e79aa94b7862c (11145 bayt SHA256 1cecec396c8dd93afc2754345357d367bc4f7a4077639fb7d2e088a2972ac889), `cd host; xvfb-run -a python -B -m unittest -v test_wave_display_integration`. TR/EN profil ve 7 çıktı biçimi×2 dil, hafıza/ölçüm/ham kaynak korunumu. Log r21-affected.log SHA256 f21d0ad92d92fe953dacde5e78d78f77872cd0dbbd7dad0de126e75d0dbd9746.
```
test_real_root_display_profiles_preserve_measurement_evidence (test_wave_display_integration.DisplayIntegrationTests.test_real_root_display_profiles_preserve_measurement_evidence) ... ok

----------------------------------------------------------------------
Ran 1 test in 1.358s

OK
```
3. Yeni R22/R19 bounded layout ve gerçek worker iptal metodu: `cd host; xvfb-run -a python -B -m unittest -v test_wave_pair_compare_integration.PairComparisonIntegrationTests.test_native_bounded_memory_layout_and_cancel`. TR/EN800x600/1024x720, beş bölüm tek görünür, dalga en az150px, bölüm max200px/üçte bir, son karşılaştırma sonuç satırına gerçek scrollbar erişimi, seçim ve sonuç korunumu. Gerçek fingerprint çağrısı önünde kontrollü fixture ile worker senkronize, Stop olayı ve gerçek iptal; seçimler kilitli, sonuç silinir, önceki kaynak/örnek/imleç/marker ve hafıza korunur. Log r22-layout-cancel.log SHA256 0560fc9de305abb23e53df4769f655057ef55bc6770f744b2334e7b2b3e221db.
```
test_native_bounded_memory_layout_and_cancel (test_wave_pair_compare_integration.PairComparisonIntegrationTests.test_native_bounded_memory_layout_and_cancel) ... ok

----------------------------------------------------------------------
Ran 1 test in 1.532s

OK
```
C02 yeni2 native+1 etkilenen özgün R21=3/3 hedefli PASS. R19 etkisi yeni layout metoduyla kontrol edildi; özgün R19 tam test tekrarlanmadı. C01 3/3 tarihsel ve C03 R21 1+4 tarihsel PASS korunur; yeni test sayısıyla karıştırılmaz. Tam host/native suite, diğer lazy araçlar, Windows/COM/fiziksel NOT_RUN.

## TESLİM ET
Geçici sohbet fiziksel checkpoint LA08-R43-R22-C02-Native-Checkpoint.zip, file_0000000048e48210901d4e977ff6e931,77505 bayt SHA256 67464fd9fd67d860ed07b77fb8489cd9762b9d4430b2bcf0daa84dff8cf18641,38 CRC/37 manifest, bağımsız extract ve tüm byte/manifest PASS. 31 gerçek host Python dosyası, özgün C01 patch, özgün C01 native test kopyası,3 gerçek log,README ve manifest. /tmp/la22c02 veya ZIP'i doğrulayarak doğrudan kullan; 24 modülü yeniden aktarma. Patch zaten uygulanmış. ZIP main/Library'ye yüklenmedi; kaynak ve gerçek log özetleri main'de kalıcı. Bu geçici çalışma paketi tam repo değildir.
R21 C01 5+2,C02 1/iki dil/14 byte-equal,C03 1+4 native PASS,145–149 ve ÜRÜN01–05, P03 50/50 commit,24 ZIP/22 benzersiz,1019 CRC/997 manifest,45957/47628 özgün bayt korunur. R10–R14 ve tam Run10 PERSISTENCE_OPEN,21 Aralık2026 süre engeli,G0 PARTIAL,G1 BLOCKED,G2 OPEN. Actions salt okunur10 run/10 attempt,0 active,workflow active; yeni koşu yok. WORK KULLANMA, Work moduna yönlendirme yapma; Actions/Library/PCB/üretim/diğer proje/otomasyon yasak. Yalnız main expected-HEAD force:false [skip ci]. Bağlayıcı TESPİT ET → ÜRET → GELİŞTİR → DOĞRULA → TESLİM ET ve %70/%20/%10 planlama hedefi. R22 kapanmıştır; yeniden kaynak kurtarma veya aynı kabul tekrarı yok. Önerilen sonraki R43-R23: kullanıcı tarafından açıkça seçilmiş iki doğrulanmış ölçümün yeniden kaynak doğrulamalı, ezmesiz bağımsız karşılaştırma kanıtı dışa aktarımı; mevcut R12–R18 dosya şemalarını değiştirme, karşılaştırılamaz durumda fark yok, fiziksel nedensellik veya otomatik tolerans yok. Yeni kapsam kullanıcı devam komutuyla başlar. Kullanıcıdan teknik işlem isteme.
