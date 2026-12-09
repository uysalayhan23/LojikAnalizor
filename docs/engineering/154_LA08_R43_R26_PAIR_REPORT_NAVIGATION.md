# 154 — LA08-R43-R26: doğrulanmış servis raporundan gerçek ölçüm dönüşü
2026-12-09 — hedefli yazılım kabulü PASS; genel ürün/fiziksel kabul değil.

## TESPİT ET
M1.89 canlı HEAD 7295410b31cd9c32e0a0da9ba79cad6e561f5a03, tree a4ae300439439fe8dfab1812c776edf94e3d4872, parent 722e43c2bf52b5d10b2d9934fb72b29bd0d6c396,530 kaynak. AGENTS, ürün standardı ve153 eksiksiz okundu; M1.89 manifestonun 96750 karakterlik canlı içeriği önceki eksiksiz okunmuş M1.88 ile karşılaştırıldı, yeni/değişen satırlar okundu. R25 fiziksel ZIP 94841 bayt SHA256 0db160756e4b5a9a8201840e94c8ae789f3639216f20cb7d1c4fa2494a8bc04a,50 CRC/49 manifest PASS. Gerçek mount file_00000000cec08210a9d10e3dffe3dc05 kullanıldı. /tmp/la26 içine açılan37 Python dosyası canlı tree Git blob kimlikleriyle eşleşti. Eski aktarım tekrarlanmadı. Actions salt okunur10 run/10 attempt,0 active,workflow active.
R25 rapor ve geçici fiili kaynak doğrulaması sağlıyor; raporun gerçek kenarlarına doğrudan mevcut dalga ekranında dönme işlevi yoktu.

## ÜRET — GELİŞTİR
Mevcut Hafıza içindeki rapor inceleme paneline Referans ölçümü aç / Open reference pair ve Karşılaştırılan ölçümü aç / Open candidate pair düğmeleri. Yalnız doğrulanmış sonuçta ve worker/kapanış yokken etkin. R25 rapor seçimi ve iki ayrı fiili yol korunur. Farklı kayda geçişte mevcut onay metni ve mekanizması ortak confirm_pair_record metoduna çıkarıldı; R16–R22 mevcut grup/kayıt navigasyonu aynı onayı kullanır. Onay reddinde hiçbir dalga veya rapor değişikliği yok. Aynı kaynakta gereksiz onay yok.
Yeni prepare_navigation(snapshot,role,cancelled): kesin 0/1 rol, özgün rapor SHA256 pin, iki etkin kaynağın tekrar SHA256/gerçek kenar doğrulaması, özgün satırlar/fiili yollar/rapor data eşitliği, seçilen gerçek A/B satırının restore, son signature/iptal kontrolü. Farklı grupta delta null olsa da geçerli gerçek ölçüm açılabilir. Worker sonucunda tekrar selection ve iki kaynak/rapor signature kontrolü; yalnız kabul edilen satır ve gerçek sayfa/segmentler mevcut install_pair ile kurulur. Hafızada bulunma şartı yok; otomatik hafıza ekleme/rapor yazma yok. R8 marker aynı path/hash/page ise korunur, farklıysa temizlenir. R21 alias/visibility profili değişmez. Başarıda mevcut dalga viewport davranışı geçerlidir; başarılı kayda geçişte eski zoom'un korunacağı iddia edilmez. Stop, hata veya doğrulama sonrası kaynağın değişmesi önceki dalgayı korur, rapor doğrulama sonucu temizlenir; R25 seçimi/eşleme kalır. Rapor veya kaynak son kontrol sonrasında değişebilir: anlık içerik doğrulaması, canlı izleme/kimlik doğrulaması/fiziksel nedensellik/emniyet/tolerans kabulü değil.
Teknik tercih: ek pencere yerine iki rol düğmesi, mevcut worker/poll ve install_pair kullanımı. R23 writer, R22 compare, eski şemalar, tolerans ve ham kayıtlar değişmedi.

| Yol | Bayt | Git blob | SHA256 |
|---|---:|---|---|
| host/wave_bookmark_gui.py |29925|a42e9333dc203d876e40919a0c757f26d4d7f2d0|1b0a0899f296039c56fd680488116a149ef5b1f448a679510bdef69e7af26b1d|
| host/wave_pair_report_review.py |7739|6f3b18049820ba4c3c5cf97627afa2e652c0a183|79352bc700a0f43ffea654e72d4a6cb6a6322870fe49d36652b16661eb26bf64|
| host/wave_pair_report_review_gui.py |10502|65980cbbbabdfe2d2ba05512f7222c7f1f1a9515|53d8eb9992106c4d3f46ed15525ff6f97eeafbae9c131bef359bee6550f51c5d|
| host/test_wave_pair_report_navigation.py |10032|018a437ed3c4953e385c1748fbc725baeb28ed43|dd34c8d61c03faa4ff1172121cd6b3c7807c2124a8cb14be7835e1c04ecc9ab0|
4/4 yerel fiziksel ve connector bağımsız blob üretimi birebir.

## DOĞRULA
Python3.13.5 gerçek Tk/Xvfb, LA05App/ProtocolWorkbench, sentetik LA04 kayıtları, gerçek R23 writer/R25 inspection/restore; dosya seçicisi, farklı kayıt onayı ve iptal/yarış kontrollü test girdileridir. Gerçek cihaz ölçümü değil.
`cd host; xvfb-run -a python -B -m unittest -v test_wave_pair_report_navigation`
r26-first.log SHA256 ad465a21bf1a5280304c0ddfe7c05d79070f0aa47a8e034034c41e19a34fe9b7
```
test_native_report_navigation_both_languages (test_wave_pair_report_navigation.ReportNavigationTests.test_native_report_navigation_both_languages) ... ok
test_reverified_navigation_and_stale_non_target (test_wave_pair_report_navigation.ReportNavigationTests.test_reverified_navigation_and_stale_non_target) ... ok

----------------------------------------------------------------------
Ran 2 tests in 3.253s

OK
```
İki rol, taşınmış aday, -1000 ve null grup, özgün/fiili yol ve rapor SHA256, yanlış rol, değişmiş hedef olmayan kaynak, rapor değişikliği, Stop; iki dilde gerçek boş hafıza üzerinden A/B 4/7 ve14/7, CH1/CH8 rising, page0, farklı kayıt onay reddi ve kabul, aynı kayıtta onaysız dönüş, işlem kilidi, geç değişmiş ikinci kaynakta son UI guard, R8 marker ve R21 alias/visibility, iptal/hata halinde eski dalga/zoom, ham dosya byte equal.
Etkilenen mevcut ortak onay ve panel yerleşimi:
`cd host; xvfb-run -a python -B -m unittest -v test_wave_pair_report_relink.RelinkTests.test_native_explicit_relink_both_languages test_wave_pair_compare_integration.PairComparisonIntegrationTests.test_real_native_two_saved_pairs test_wave_pair_compare_integration.PairComparisonIntegrationTests.test_native_bounded_memory_layout_and_cancel`
r26-affected.log SHA256 57f3bf087236c5fb80c1ea4c210f39e79f2b2052e02ef9fc2cb7682e7ca71f6e
```
test_native_explicit_relink_both_languages (test_wave_pair_report_relink.RelinkTests.test_native_explicit_relink_both_languages) ... ok
test_real_native_two_saved_pairs (test_wave_pair_compare_integration.PairComparisonIntegrationTests.test_real_native_two_saved_pairs) ... ok
test_native_bounded_memory_layout_and_cancel (test_wave_pair_compare_integration.PairComparisonIntegrationTests.test_native_bounded_memory_layout_and_cancel) ... ok

----------------------------------------------------------------------
Ran 3 tests in 5.373s

OK
```
2 yeni+3 etkilenen metod 5/5 PASS, toplam8.626s. Eski test gövdeleri değişmedi. Etkilenmeyen eski testler tekrar edilmedi. Tam suite/Windows/COM/fiziksel NOT_RUN. Ürün kodu ilk kabulden sonra değişmedi.

## TESLİM ET
Geçici fiziksel devam ZIP LA08-R43-R26-Native-Checkpoint.zip, file_00000000c33c8210ac400e582a46181c,98779 bayt SHA256 e78eb4d275168b221e47c2da178071ccfcfb284dd27d6b2d1da4619f19ffc01f,53 CRC/52 manifest, bağımsız extract byte exact. 38 Python kaynak, önceki özgün C01 patch/test,9 eski ve2 yeni log,README/manifest. /tmp/la26 veya ZIP'i kullan. Tam repo değil; ZIP main/Library'ye yüklenmez. Aktif kaynak/test, TR/EN kılavuz ve devir main'de.
R21–R25,145–153 bütün tarihsel PASS,ÜRÜN01–05,P03 50/50 commit,24 ZIP/22 benzersiz,1019 CRC/997 manifest,45957/47628 özgün bayt korunur. R10–R14 ve tam Run10 PERSISTENCE_OPEN,21 Aralık2026 süre engeli,G0 PARTIAL,G1 BLOCKED,G2 OPEN. TESPİT ET → ÜRET → GELİŞTİR → DOĞRULA → TESLİM ET, %70/%20/%10 planlama hedefi. WORK KULLANMA, Work moduna yönlendirme yapma. Actions/Library/PCB/üretim/diğer proje/otomasyon yasak. Yalnız main expected-HEAD force:false [skip ci]. R26 kapanmıştır. Önerilen R27: mevcut doğrulanmış rapor panelinde iki gerçek A/B çiftinin kanal ve tick bağlamını karşılıklı, ortak nominal zaman ölçekli salt okunur mini dalga önizlemesinde göster; yalnız doğrulanmış gerçek segmentler, kesinti/LOST sınırı, fark gruplarında ortak kıyas iddiası yok. Var olan R26 dalga dönüşünü ve hafızayı koru, bağımsız pencere/otomatik tolerans yok. Yeni kapsam kullanıcı devam komutuyla. Kullanıcıdan teknik işlem isteme.
