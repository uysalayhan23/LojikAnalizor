# 151 — LA08-R43-R23: kaynak doğrulamalı bağımsız karşılaştırma servis raporu
2026-12-09 — hedefli yazılım kabulü PASS; genel ürün/fiziksel kabul değil.

## TESPİT ET
M1.86 canlı HEAD 6c53d979cf15ecfa0352a9873c4ea6d73689666c, tree 20a50ca330d2bb74db3787100d23d1b820c1bbc4, parent 42acb2d89ed8464d08b91a439e8c22066d2dabb7,521 kaynak. AGENTS, ürün standardı ve150 tam okundu. M1.86 manifestonun 95123 karakterli tüm içeriği canlı alındı; önceki tur eksiksiz okunan M1.85 94441 karakterle tüm satırlar karşılaştırıldı, kalan farkların tamamı okundu; eski bağımsız belgelerin hepsini yeniden okuma iddiası yok.
Özgün R22 checkpoint 77505 bayt SHA256 67464fd9fd67d860ed07b77fb8489cd9762b9d4430b2bcf0daa84dff8cf18641,38 CRC/37 manifest PASS. Önceki devirdeki file ID yerine bu sohbetin gerçek mount edilmiş dosyası kullanıldı; developer tarafından doğrulanan ID file_00000000957c82108f74d0fd48eb5914. /tmp/la23 içine geri açıldı,31/31 Python kaynak canlı tree Git blob/mode eşit. Hiçbir eski kaynak yeniden aktarılmadı. Actions 10 run/10 attempt,0 active,workflow active; salt okunur sorgu.
R22 iki seçili ölçümü doğruluyor ve konumlarına dönüyor; ayrı, tekrar kaynak doğrulamalı karşılaştırma servis kanıtı henüz yoktu.

## ÜRET — GELİŞTİR
Mevcut Hafıza R22 satırında TR/EN Servis raporu (JSON)/Service report (JSON) düğmesi. Sadece doğrulanmış iki seçim için aktif, worker ve kapanışta kilitli. Dosya seçici dönüşünde snapshot kimliği/seçim yeniden denetlenir; iptal edilen seçicide işlem başlamaz. Mevcut bookmark_start/poll işçisi kullanılır; tamamlanan yayının ardından geç gelen Stop, başarıyı yanlış biçimde iptal diye göstermez. Hata veya yayın öncesi iptal karşılaştırma anlık sonucunu geçersiz kılar; kullanıcı yeniden doğrular. Mevcut dalga, seçimler, hafıza, politika, R8/R21 görünüm ve diğer ihracatlar değişmez.

Yeni bağımsız LA43-R23/1 UTF-8 JSON (Unicode kayıpsız escape, dil bağımsız belirlenmiş alanlar, sort_keys/indent): reference/candidate içinde tam source_path/source_sha256, record_version, page_1based, a_tick/a_channel_1based/a_edge, b_tick/b_channel_1based/b_edge, signed_ticks, nominal_us, period_us, relation, label, note. Üst düzey comparable, delta_us, delta_definition, scope ve schema. Aynı fiziksel sıralı CH/yön/nominal periyot ise aday−referans; diğer durumda null. Etiket/not fiziksel eşdeğerlik kanıtı değildir. Kaynak yolları ve notlar JSON'da düz metin olarak korunur; paylaşımda yerel yolların görüneceği bilinmeli. Yeni rapor bir ölçüm hafızası import biçimi değildir; R12–R21 şemaları değiştirilmedi. Otomatik tolerans, fiziksel emniyet/causality yok.
Yayın: özgün R22 compare ile her iki gerçek kenar yeniden restore, snapshot rows/comparable/delta eşitliği, aynı dizinde .partial, flush/fsync, iki tam SHA256 tekrar, iki dosya signature kontrolü, iptal kontrolü, os.link atomik no-overwrite. Yayın sınırında kaynağın sonradan değişmeyeceği garanti edilmez; canlı izleme değil. Hard-link desteklemeyen filesystem güvenli hata verir; geçici dosya temizlenir. Sonuçta rapor tam yolu ve rapor SHA256 durum alanına. JSON seçimi kullanıcı tarafından biçim belirtilmediği için teknik karar: kayıpsız yol/not ve null fark, eski CSV'lere dokunmama.

| Yol | Bayt | Git blob | SHA256 |
|---|---:|---|---|
| host/wave_pair_report.py |2595|d2c74d1b97446d44e008f64a23fd0664d0f3864f|34d49664d21538c831925d9ab118934b46d1e684dd28fbd4946b57eb636fd5c8|
| host/test_wave_pair_report.py |8968|2646c11e306ac1d2f3e43c7fade566a1dc258c24|aad5631103d17b7b0564d6aa3156bbd6682408fae7c43c9349857deebc07afe8|
| host/wave_bookmark_gui.py |28722|7f8f1c9db114b5a3836e30604435b1a687122ae7|c8a2b8d2ace95b4d8be9f3cb8bd24544c0e434309d2753ed6e4321bb8b667855|
| host/wave_pair_compare_gui.py |7615|9cb644af10644d104cefe82186f7334036c5ea06|c7fb6d8da3121849ae482bc9c3ba32f0c96d218aa646df132159fc3ca4d50d77|
4/4 fiziksel ile connector bağımsız oluşturulan blob eşit. Aktif comparison motoru17f75e97e55d8efcc8eef3a846542ae766ca7cbf, R22 native test95db59b0e5a1ade78711068bdff18fe990671bea değişmedi.

## DOĞRULA
Python3.13.5 Tk/Xvfb gerçek LA05App, sentetik LA04 kayıtları gerçek SessionIndex/restore, gerçek worker; yalnız dosya seçici ve yarış/iptal senkronizasyonu test girdisi. İlk3/3 PASS 2.235s, r23-first.log SHA256 ac936bf84d979fc77508851d3c70ede986b0942e9500b795c67b814e22fde70b. TestCase sınıfının doğrudan importu unittest keşfinde eski testlerin iki kez alınmasına yol açabileceğinden modül importuna değiştirildi; ürün kodu değişmedi. Son kaynakta:
`cd host; xvfb-run -a python -B -m unittest -v test_wave_pair_report test_wave_pair_compare_integration`
r23-final.log SHA256 e43f1c6061f2391ed87177236b65a5bf75801a3e4bba763ad6bd285be8a25c9a
```
test_exact_evidence_and_no_overwrite (test_wave_pair_report.ReportTests.test_exact_evidence_and_no_overwrite) ... ok
test_fail_closed_and_publication_race (test_wave_pair_report.ReportTests.test_fail_closed_and_publication_race) ... ok
test_native_report_both_languages (test_wave_pair_report.ReportTests.test_native_report_both_languages) ... ok
test_native_bounded_memory_layout_and_cancel (test_wave_pair_compare_integration.PairComparisonIntegrationTests.test_native_bounded_memory_layout_and_cancel) ... ok
test_real_native_two_saved_pairs (test_wave_pair_compare_integration.PairComparisonIntegrationTests.test_real_native_two_saved_pairs) ... ok

----------------------------------------------------------------------
Ran 5 tests in 5.472s

OK
```
3 yeni +2 etkilenen R22 native (özgün test gövdesi değişmedi). -1000/+1000 us, farklı grup null, byte-identical kayıt ayrı path, Unicode not, yanlış snapshot reddi, eski JSON import reddi, rapor hash, kaynak değişikliği, ikinci fingerprint sırasında ilk kaynağın değişmesi, yayın çakışması ve mevcut byte koruma, prepublish worker iptal ve .partial temizliği. TR/EN gerçek hafıza menüsü ve ihracat düğmesi, rapor seçili kayıtlar, stale/ezmeme/iptal, mevcut raw/profile/cursors/zoom/policy/memory korunumu. R22 layout/marker/navigasyon kabulü etkilenmiş arayüz nedeniyle hedefli tekrar; eski R22 core3/3, R21 ve genel suite gereksiz tekrarlanmadı. Windows/COM/fiziksel/tam regresyon NOT_RUN.

## TESLİM ET
Geçici sohbet fiziksel devam ZIP LA08-R43-R23-Native-Checkpoint.zip, file_00000000047c821094f1a10fcd0b4e16,82554 bayt SHA256 5f14db142c5d100142f005656c5dc0ecd21b4c46f71acc5c7d7cb9d68500ef94,42 CRC/41 manifest, bağımsız restore byte exact. 33 Python dosyası, eski C01 patch/özgün C01 native test, önceki üç log ve iki yeni log, README ve manifest. /tmp/la23 veya ZIP'i kullan; tekrar kaynak aktarımı yok. Tam repo değil; ZIP main/Library'ye yüklenmedi. Aktif ürün, test ve bu devir main'de; kılavuz TR/EN güncellendi. R22 C01 3/3,C02 2+1 native ve R21 C01 5+2,C02 1/iki dil/14 byte-equal,C03 1+4 native PASS,145–150 ve ÜRÜN01–05, P03 50/50 commit,24 ZIP/22 benzersiz,1019 CRC/997 manifest,45957/47628 özgün bayt korunur. R10–R14 ve tam Run10 PERSISTENCE_OPEN,21 Aralık2026 süre engeli,G0 PARTIAL,G1 BLOCKED,G2 OPEN. WORK KULLANMA, Work moduna yönlendirme yapma; Actions/Library/PCB/üretim/diğer proje/otomasyon yasak. Yalnız main expected-HEAD force:false [skip ci]. TESPİT ET → ÜRET → GELİŞTİR → DOĞRULA → TESLİM ET, %70/%20/%10 planlama hedefi. R23 kapanmıştır. Önerilen R24: mevcut Hafıza içinde bağımsız servis raporunun katı şema ile salt okunur inceleme ve gerçek iki kaynak/kenar yeniden doğrulaması; raporu ölçüm hafızasına otomatik aktarma yok, eski şemalar korunur. Yeni kapsam yalnız kullanıcı devam komutuyla. Kullanıcıdan teknik işlem isteme.
