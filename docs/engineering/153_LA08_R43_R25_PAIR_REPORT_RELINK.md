# 153 — LA08-R43-R25: taşınmış rapor kaynaklarının açık geçici eşlemesi
2026-12-09 — hedefli yazılım kabulü PASS; genel ürün/fiziksel kabul değil.

## TESPİT ET
M1.88 canlı HEAD 722e43c2bf52b5d10b2d9934fb72b29bd0d6c396, tree a3f729ac6c5414856f6acfd44385bb8e5aa0b2c1, parent ce293836853446dff05e95bd750fb1a208e01f7c,528 kaynak. AGENTS, ürün standardı,152 tam okundu. M1.88 manifestonun 96228 karakterli canlı içeriği önceki eksiksiz okunmuş M1.87 ile satır bazında karşılaştırılıp yeni/değişen satırlar okundu. R24 fiziksel ZIP 90111 bayt SHA256 c3ed8deaf5c9d4bc5ba057f749d0e35d47810bfd95452f43c9c6628bfe49f1b2,47 CRC/46 manifest; gerçek mount file_000000002de88210a883a766b35ef368 kullanıldı. /tmp/la25 içine geri açılan36 Python dosyasının Git blob/mode kimliği pinned canlı tree ile eşleşti. Eski kaynak aktarımı tekrarlanmadı. Actions salt okunur10 run/10 attempt,0 active,workflow active.

## ÜRET — GELİŞTİR
R24 özgün kaynak yolu yoksa incelemeyi reddediyordu. R25 aynı Hafıza panelinde Referans kaynağı seç / Choose reference source ve Karşılaştırılan kaynağı seç / Choose candidate source, Özgün yollar / Original paths, Yeniden doğrula / Reverify düğmelerini ekler. Geçerli şemalı rapor seçildiğinde sınırlı 256KiB ön okuma ve SHA256 pin, özgün yollar ile yeniden doğrulama başlar. Kaynak eksik olsa da seçilen rapor ve kimlik korunur, doğrulanmış sonuç yoktur. Kullanıcı her role ayrı dosya seçer, otomatik arama yok. Seçimler Bekliyor/Pending, doğrulanmışsa Doğrulandı/Verified, özgün ve fiili yollar salt okunur gösterilir. Dosya seçici iptali önceki durumu korur; seçim/yol reseti eski doğrulama sonucunu temizler. Yeni rapor açmak ve İncelemeyi temizle bütün geçici eşlemeyi kaldırır. Worker ve kapanışta kaynak/yol/yeniden doğrula düğmeleri kilitli; Stop sonucu temizler. Rapor seçildiği andaki hash değişirse yeniden açılması gerekir. R24 mevcut worker bağlantısı, R23 writer, R22 compare, hafıza, tolerans, dalga ve profil motorları değişmedi.

Çekirdek: inspect_report(path,cancelled,*,replacements=(None,None),expected_sha256=None). Yalnız iki açık rol, None özgün yol, mutlak geçici yol ve resolve; özgün rows/data korunur, fiili rows sadece RAM içinde oluşturulur. İki farklı özgün yolun aynı çözümlenmiş yola birleşmesi reddedilir; aynı özgün dosyanın farklı ölçümleri aynı fiili kaydı kullanabilir. Bu ihtiyatlı yol ayrımı teknik tasarım kararıdır. SHA256 içerik eşitliği sağlar; byte-identical farklı kopyaların tarihsel fiziksel kökenini birbirinden ayıramaz, rol seçimi kullanıcıya aittir. Katı R24 şema, gerçek R22 restore/kenarlar, nominal fark, kayıt sürümü, iki kaynak hash/signature ve rapor ham baytları başlangıç/son doğrulaması korunur. Sonuç original_rows/effective_paths ekler; özgün rapor kimliği değişmez. Yeni dosya/rapor/hafıza yazımı yok. Sonuç anlık doğrulanmış içerik, sürekli izleme/dijital imza/otomatik tolerans/fiziksel emniyet veya nedensellik kanıtı değil. R24'ün yerel işletim sistemi mutlak yol kuralı aynen; başka işletim sistemi path biçimi dönüşümü kapsam dışı.

| Yol | Bayt | Git blob | SHA256 |
|---|---:|---|---|
| host/wave_pair_report_review.py |6785|2f3c44034edfaac14db394f50e4c2c9e216fa1a9|ffa0a23f986bd9386c4cf77240e06d97b24aa6df5b16757760772ffa2a70fc95|
| host/wave_pair_report_review_gui.py |8799|00d362c71f07546125d52b4a6df6b86136d04504|8b23378d3340f816c3dba84777694da1f779dc0206039e2ce37c1b0369d19129|
| host/test_wave_pair_report_relink.py |9576|0b233e820df9cc1a1481c6dac003392e5682ef2c|1d0ed855cc3ff098cf5e2852cc08b8bd0f9b4dfb001588f009ea9597fa77288c|
3/3 fiziksel/connector bağımsız blob üretimi birebir. R24 bookmark gui099fbf417b1c679b9ffa5ae994300cb0bc754c1b ve özgün R24 test dc976b0f58fd5347b410134b0fd36fb309b02caf değişmedi.

## DOĞRULA
Python3.13.5 gerçek Tk/Xvfb, gerçek LA05App/ProtocolWorkbench, sentetik LA04 kayıtları, özgün R23 rapor üreticisi, gerçek dosya rename ve kaynak hash/restore; dosya seçici ve iptal senkronizasyonu test girdileri. İlk komut:
`cd host; xvfb-run -a python -B -m unittest -v test_wave_pair_report_relink`
r25-first.log SHA256 088e30d46152d440cb1f2dcfe4f6fd1070b093c87d7b8f430d048e1a8c315dc5
```
test_moved_sources_preserve_original_evidence (test_wave_pair_report_relink.RelinkTests.test_moved_sources_preserve_original_evidence) ... ok
test_native_explicit_relink_both_languages (test_wave_pair_report_relink.RelinkTests.test_native_explicit_relink_both_languages) ... ok
test_relink_fail_closed_and_pinned_report (test_wave_pair_report_relink.RelinkTests.test_relink_fail_closed_and_pinned_report) ... ok

----------------------------------------------------------------------
Ran 3 tests in 2.273s

OK
```
İki taşınmış/tek taşınmış kaynak, +1000/-1000/null, aynı özgün dosyada farklı kenar çiftleri, byte-identical ayrı yollar, hatalı/eksik/bağıl/çakışan kaynak, değişmiş kaynak SHA, seçimden sonra değişen rapor, Stop, iki dil, rol düğmesi kilidi, reset/clear/yeni rapor ve seçici iptali, mevcut hafıza/dalga/profil/zoom ve ham dosyalar byte equal.
Etkilenen R24 okuyucu ve R19 yerleşim:
`cd host; xvfb-run -a python -B -m unittest -v test_wave_pair_report_review test_wave_pair_compare_integration.PairComparisonIntegrationTests.test_native_bounded_memory_layout_and_cancel`
r25-affected.log SHA256 93fdf3006c9b9fffdaf7f486949c9686120cbcf50a8f77633dbe6d57e7ad39f3
```
test_native_read_only_both_languages (test_wave_pair_report_review.ReportReviewTests.test_native_read_only_both_languages) ... ok
test_original_reports_and_strict_schema (test_wave_pair_report_review.ReportReviewTests.test_original_reports_and_strict_schema) ... ok
test_tampered_edges_sources_and_report_race (test_wave_pair_report_review.ReportReviewTests.test_tampered_edges_sources_and_report_race) ... ok
test_native_bounded_memory_layout_and_cancel (test_wave_pair_compare_integration.PairComparisonIntegrationTests.test_native_bounded_memory_layout_and_cancel) ... ok

----------------------------------------------------------------------
Ran 4 tests in 3.377s

OK
```
3 yeni +4 doğrudan etkilenen metod 7/7 PASS; eski test gövdeleri değiştirilmedi. Etkilenmeyen R23 writer ve eski kapsam gereksiz tekrarlanmadı. Tam suite/Windows/COM/fiziksel NOT_RUN. İlk yeni kabulden sonra ürün kodu değişmedi.

## TESLİM ET
Geçici fiziksel devam ZIP LA08-R43-R25-Native-Checkpoint.zip, file_00000000c2548210a5df54fe587a4da5,94841 bayt SHA256 0db160756e4b5a9a8201840e94c8ae789f3639216f20cb7d1c4fa2494a8bc04a,50 CRC/49 manifest bağımsız extract byte exact. 37 Python kaynak, özgün C01 patch/test, önceki7 ve yeni2 gerçek log,README/manifest. /tmp/la25 veya ZIP'i kullan; eski kaynak aktarımı yok. Tam repo değil, ZIP main/Library'ye yüklenmez. Aktif kaynak/test, TR/EN kılavuz ve devir main'de.
R21–R24 ve145–152 bütün tarihsel PASS,ÜRÜN01–05,P03 50/50 commit,24 ZIP/22 benzersiz,1019 CRC/997 manifest,45957/47628 özgün bayt korunur. R10–R14 ve tam Run10 PERSISTENCE_OPEN,21 Aralık2026 süre engeli,G0 PARTIAL,G1 BLOCKED,G2 OPEN. TESPİT ET → ÜRET → GELİŞTİR → DOĞRULA → TESLİM ET ve %70/%20/%10 planlama hedefi. WORK KULLANMA, Work moduna yönlendirme yapma; Actions/Library/PCB/üretim/diğer proje/otomasyon yasak. Yalnız main, expected-HEAD force:false [skip ci]. R25 kapanmıştır. Önerilen R26: doğrulanmış raporun referans/karşılaştırılan gerçek kenarlarına mevcut dalga ekranında açık ve kontrollü geri dönüş; R25 geçici kaynakları tekrar doğrula, farklı kayıt için mevcut onay ve R8/R21 koruması, rapor/hafızaya yazma yok. Yeni bağımsız ekran yok; kullanıcı devam komutuyla yeni kapsam. Kullanıcıdan teknik işlem isteme.
