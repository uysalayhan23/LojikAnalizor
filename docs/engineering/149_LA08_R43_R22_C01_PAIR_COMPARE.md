# 149 — LA08-R43-R22-C01: iki saklı ölçümün kaynak doğrulamalı karşılaştırması
2026-12-09 — PARTIAL. Gerçek karşılaştırma çekirdeği ve inline native bileşen tamamlandı; gerçek LA05 root kabulü açık, çalışan R21 aktif kaynakları değişmedi.

## TESPİT ET
M1.84 HEAD 8561fdb38ebcba8138f23655b2ffddb4fb58cb8e,tree c6a3fa959561fdc89a63b2efcaf27f0e7e8d0970,parent16ee382b2937719aea7fa7c5ff57b6d01284b160,514 kaynak. AGENTS,148 devir ve ürün teslim standardı tam okundu; manifesto canlı exact içerikten alınarak yeni bağlayıcı çalışma konsepti işlendi. Tüm tarihsel manifest maddelerinin tek tek yeniden okunduğu iddia edilmez. Actions salt okunur10 run/10 attempt,0 active,workflow active. R18 mevcut grup/kayıt karşılaştırması kullanıcı seçimiyle iki tekil saklı çiftin farkını vermez. R22 yeni bağımsız ekran, otomatik tolerans veya rapor şema değişikliği gerektirmez.
Önceki /tmp/la43r21c03 fiziksel dizin bu oturumda yok. Erişilebilir C02 ZIP41559 bayt SHA256 9d21b6720dc50b670ca5b26e8a7b86dd8ee8cddc4f5e076d49931dd4a5ffde2c,24/24 manifest restore PASS. Önceki16 özgün motor yeniden aktarılmadı. Yerel wave_bookmarks.py aaf84a1f3846869baf09f4b72bbc4edbbd894a73, wave_service.py 974293b0f277a819411afd68d734b09b53bf7fc8, R21 wave_display_controls.py b424cce9028fcbd7b6ccabd0cc98d5f3b62a22f3 exact. Tüm LA05 bağımlılıklarını yeniden edinme döngüsü açılmadı. Aktif wave_bookmark_gui.py blob37e378d0e9fb0c04b131b40d5007efcdde82ed14 gerçek connector kaynağı exact doğrulandı, yeni bağlantı bu kaynak üzerinde hazırlandı.

## ÜRET — GELİŞTİR
[LA08_R43_R22_C01.patch](LA08_R43_R22_C01.patch) 25947 bayt SHA256 ec44ca0082ec93e7ead70da152f71c420ae210ecf21f7d66d745c5a7034ad595 blob f54118cbf11ac9c26884633b2692f7a975681635. Fiziksel /mnt/data/LA08_R43_R22_C01.patch ve /tmp/la22/LA08_R43_R22_C01.patch yerel exact. GitHub'a aktarılan patch Git blob birebir. Connector ortamında özgün bookmark GUI üzerine dört context/count hunk, yedi ankraj, dört yeni kaynakla gerçek candidate uygulanması 5/5 doğrulandı. Fiziksel yeni dört dosya ve uzak yama içinden çıkan dört dosya blob birebir. Tam aday:
| Yol | Bayt | Git blob | SHA256 (yerel yeni kaynak) |
|---|---:|---|---|
| host/wave_bookmark_gui.py |28439|3e3b91b30f7f4826a8a05fd2f5e30b502167bb2a|connector uygulanmış aday, fiziksel NOT_RUN|
| host/wave_pair_compare.py |1673|17f75e97e55d8efcc8eef3a846542ae766ca7cbf|9c8a3f8f81203bca0356f048edadb0651f3453f059cfef9bea85d3eccc88215c|
| host/wave_pair_compare_gui.py |6398|c959f4fd18798dc6986f88d7c89d75f571d9c787|773c7abfe609bcfdf916d2419eadd730ca892715705f623ee9e53c154d1e84b1|
| host/test_wave_pair_compare.py |6359|a260bc430c45cf3c1f8e4a1c3251938fa7463eb0|83f46cb07d440a6ff5e4b22583157190369641a5d685ef2f27419ee5f0016ca0|
| host/test_wave_pair_compare_integration.py |6189|8c4a37555b32530f3935760ea762485955886671|b6fc1f94a7400864619aae1986317a51cbdd99c454b58fbcfb015c1e73301201|

Çekirdek iki ayrı saklı gerçek ölçüm satırını service.check/measurement ve service.restore ile doğrular. Her kaynak yeniden fingerprint; sonuç yayınından önce memory.live signature guard. İki yol farklıysa hash aynı olsa da birleştirme yok. Aynı ölçümün farklı notlu kopyası reddedilir. Yalnız ordered fiziksel CH A/B, kenar yönü ve nominal period aynı ise delta_us=aday.us−referans.us; diğer çiftler doğrulanmış iki değer olarak gösterilir, fark None. Etiket/not fiziksel eşdeğerlik veya nedensellik kanıtı değildir. Otomatik eşik, tolerans grubu veya PASS/OUTSIDE kararı yok. Ham kayıtlar/ölçüm kimliği/önceki JSON/CSV şemaları değiştirilmez.
Hafıza bölümünde iki açık seçim, benzersiz sıra/dosya/sayfa/A/B tick/CH yönü/işaretli süre, iki readonly tam path/SHA256, TR/EN snapshot etiketi ve iki Konumu aç düğmesi. Seçim veya hafıza listesi değişince sonuç geçersiz. Worker/closing boyunca seçim ve işlem kapalı. Aday gerçek BookmarkWorkbench.init_bookmarks/refresh_bookmarks/poll akışına dört hunk ile bağlanır; pair_compare worker mevcut bookmark_start, pair_compare_open mevcut open_group_pair ve install_pair ile gider. Açma öncesi iki signature ve worker dönüşünde tekrar signature kontrolü; farklı kayıt için mevcut açık onay, iptal/hata halinde yeni sonuç temizlenir, eski görünüm değişmez. Bu son tam lifecycle henüz native root üzerinde çalıştırılmadı; aday olarak korunur.

## DOĞRULA
Python3.13.5, Tk/Xvfb. Dört yeni fiziksel kaynak py_compile PASS. Gerçek16 özgün motordan gerekli modüller ile yeni çekirdek, gerçek Tk panel ve test-only host lifecycle fixture:
`cd host; xvfb-run -a python -B -m unittest -v test_wave_pair_compare`
Gerçek log SHA256 5cff54792e6ae5a5736b16213f528f8f115169dfee80c04a4dbe1479301a83b1:
```
test_fail_closed (test_wave_pair_compare.ComparisonTests.test_fail_closed) ... ok
test_inline_tk_component_both_languages (test_wave_pair_compare.ComparisonTests.test_inline_tk_component_both_languages) ... ok
test_signed_and_distinct_source_identity (test_wave_pair_compare.ComparisonTests.test_signed_and_distinct_source_identity) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.164s

OK
```
Sentetik gerçek LA04 JSONL: +300,-700,+1300 us ve farklı falling grup; -1000,+1000,+2000 us, iki ayrı path aynı SHA256 ayrımı, aynı ölçüm reddi, farklı yön fark None, bozuk süre, iptal, değişmiş dosya, ikinci restore sırasında ilk kaynağın değişmesi fail closed. Gerçek Tk TR/EN iki seçim, iki kimlik, negatif fark, farklı yön, liste değişimi sonucu geçersiz, açık navigasyon isteği ve gerçek restore çekirdeği. Host lifecycle fixture gerçek LA05 root, worker ve canvas navigasyon kabulü değildir. 3/3 yeni hedefli test. R21 eski testleri tekrar edilmedi. Gerçek native test_wave_pair_compare_integration.py fiziksel py_compile PASS, çalıştırma NOT_RUN; worker, kaynak değiştirme onayı, stale, R8 marker, profil/zoom/ham veri koruması için gerçek root testi hazır. R21 etkilenen native test NOT_RUN; tam regresyon, Windows/COM/fiziksel NOT_RUN.

## TESLİM ET ve devam
Kullanıcı bağlayıcı konsepti AGENTS.md, PROJECT_MANIFESTO.md, docs/product/00_TESLIM_KOSULLARI.md dosyalarına eklendi. M1.85 kalıcı ayrı aday; çalışan R21 host dosyaları değişmedi. Aday yamayı M1.84/son eşit aktif bookmark tabanına ayrı checkout'ta uygula. Yeni dört kaynağı tekrar üretme; fiziksel sohbet patch mevcutsa SHA256 ve git blob doğrula. Yeni çekirdek/panel3/3 aynı dosyada tekrar edilmez. Öncelik gerçek LA05 native test ve gerçekten etkilenmiş R21/R19 hedefli kabul; gerekli kusur onarımı sonrası aktif kaynakları güvenli main teslimi. Önceki C03 fiziksel dizin yoksa 148 pinli LA05 bağımlılıklarını yalnız doğrulanabilir erişimle edin; C02 checkpoint'teki16 kaynak yeniden aktarılmaz. Yarım entegrasyonu aktif ürün diye sunma. Tam native test komutu: `cd host; xvfb-run -a python -B -m unittest -v test_wave_pair_compare_integration`. Sonra gerekli etkilenmiş regresyon, kullanıcı kılavuzu ve gerçek kabul sonrası active host. Bağımsız test/rapor döngüsü yok.
R21 C01 5+2,C02 1/iki dil/14 byte-equal,C03 1+4 native PASS,145–148 bütün tarihsel PASS,ÜRÜN01–05,P03 50/50 commit,24 ZIP/22 benzersiz,1019 CRC/997 manifest,45957/47628 özgün bayt korunur. R10–R14 ve tam Run10 PERSISTENCE_OPEN,21 Aralık2026 süre engeli,G0 PARTIAL,G1 BLOCKED,G2 OPEN. Actions/Library/PCB/üretim/diğer proje/otomasyon yok. Yalnız main,expected-HEAD force:false [skip ci]. WORK KULLANMA, Work moduna yönlendirme yapma; sonraki bütün devirlere bu yasağı işle. TESPİT ET → ÜRET → GELİŞTİR → DOĞRULA → TESLİM ET, %70/%20/%10 planlama hedefi; güvenlik kapıları korunur. Kullanıcıdan teknik işlem isteme.
