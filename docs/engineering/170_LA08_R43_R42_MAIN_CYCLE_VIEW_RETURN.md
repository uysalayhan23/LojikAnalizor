# 170 — LA08-R43-R42: ana dalga tek adımlı önceki görünümü geri yükleme
2026-12-09 — hedefli gerçek LA05 yazılım kabulü PASS; tam regresyon/Windows/COM/fiziksel NOT_RUN.

## TESPİT ET
M1.105 canlı HEAD c6a39a03070e9636fb5943801925dcca3cddc24e, tree 1f5e61c49a9d00a9e8af94306bbdd760123129ab, parent 93d11ca5cf06e05fb55faefdeecffe225fe520de,566 blob. AGENTS, ürün standardı,169 devir ve DEVIR_R41 okundu; M1.105 manifestosu önceki M1.104 metnine ters dönüşümle tam eşit. R41 özgün ZIP 11383506 bayt SHA256 0f5650c2c6dac04eda94f7220e81fdf52200c379c63cecf4189bf018fd8016a3,55 CRC/54 manifest fiziksel PASS. 45 host Python kaynağı kullanıldı, kaynak kurtarma yok. R40 odak/R41 sığdırma sonrası eski görünümü elle kurmak gerekiyordu.

## ÜRET — GELİŞTİR
Mevcut WaveWorkbench aynı kontrol satırında ↶ Geri / ↶ Back düğmesi. Yalnız gerçekten konum/ölçek değiştiren başarılı R40/R41 eylemi öncesi tek geçici viewport (lo,hi) saklanır; aynı marker nesnesindeki doğrulanmış kaynak SHA256,sayfa,CH,ölçüm ve gerçek viewport kimliğine bağlıdır. Yeni başarılı değişiklik öncekinin yerini alır. No-op slotu ezmez; elle pan/zoom genel geçmiş oluşturmaz ve son çevrim eylemi slotunu değiştirmez. Zaten aynı aralıkta düğme pasif; başarılı geri dönüş slotu tüketir, redo yok. Viewport.position önceki kesin yarı açık aralığı geri yükler. Geçerli bağlam, gerçek ardışık kenar/spans, sayfa sınırı ve kaynak stat kontrolü; gizli CH,worker,closing,modal grab durumunda hareket yok. İptalde geçerli slot korunur; yeni marker, kaynak/sayfa/ölçüm geçersizliği slotu temizler. Kaynak stat imzası tam SHA taraması değildir; R36 tam SHA doğrulaması korunur. A/B,profil,R8,R26,R35,R36–R41 ölçümler ve ham veriler değişmez. Yeni ekran/kalıcı kayıt/genel undo/otomatik arama/tolerans ve fiziksel eşzamanlılık/emniyet/nedensellik/PWM kesinliği yok. Tek adım, aynı satır için Odak/Focus kısaltması, manuel gezinmede slotu koruma ve aynı aralıkta düğmeyi kapatma tasarım kararlarıdır.

| Dosya | Bayt | Git blob |
|---|---:|---|
| host/wave_workbench.py |30885|16fc1c53804b4690b19b886b8b89a2102fa4a2cc|
| host/test_wave_cycle_view_return.py |11626|1d19d06614616b99476769437dc3069cbdbcfb6a|
2/2 yerel kabul kaynakları uzak nesneyle eşit. 44 eski host Python byte eşit, 1 değişen, 1 yeni, toplam46.

## DOĞRULA
Gerçek LA05App/ProtocolWorkbench/worker, Tk/Xvfb, sentetik disk LA04/LA02, seçici/onay ve iptal eşzamanlama fixture. Yeni TR/EN native 1/1 PASS 4.760s: R41 üç sığdırma [4,6),[6,9),[4,9) ve eski [18,19) dönüşü, no-op saklama, R40 aynı span [3,5), [8,10) ve [4,6) dönüşü; manuel aynı aralıkta pasif, farklı aralıkta slot korunumu, gizli CH/modal blokajı, iptalde slot ve viewport korunumu, tek tick dönüşü, yeni çevrim/sayfa/ölçüm/kaynak mutasyonunda temizlik. A/B metni/imleç, profil, R8 örnek Jump, mini imleç/fit, kaynak ve ham dosyalar byte eşit; kayıt/tolerans yok, callback hatası yok. 800×600 dalga >=150 px, düğme görünür ve pencere içinde. 2/2 etkilenen native PASS 7.739s (R41 fit, R40 focus). R8 yeni navigasyon kabulü değil. 1024×720 iki gerçek görüntü incelendi; fiziksel ölçüm değildir. Tam suite/Windows/COM/fiziksel NOT_RUN.
Komutlar host dizininde:
- R42_VISUAL_DIR=../evidence xvfb-run -a -s '-screen 0 1280x1000x24' python -B -m unittest -v test_wave_cycle_view_return
- xvfb-run -a python -B -m unittest -v test_wave_cycle_interval_fit test_wave_cycle_edge_focus
r42-first.log SHA256 340df918507fe7a175f8224885dc0a9b66907d3483a5bc764a20281eb15d6132
r42-affected.log SHA256 c5ee228bb240521c2747005ff1a01d2f36e81b058a8cec7924429d9ec8cf1274
R42-TR.png 74475 bayt SHA256 23710afba6aff025e56e97303ab6d1186d091f124072de74b4504983689b1806
R42-EN.png 74904 bayt SHA256 10103e9247bbf659b14068e8da895932249390d4d0b6e99e201ad967851b2f23

## TESLİM ET
LA08-R43-R42-Native-Checkpoint.zip 11641133 bayt SHA256 23c7d04ccdbb97809a052b2cd92c31a52ecd286963c6be4e3971c2bc1c9bb542,55 CRC/54 manifest bağımsız restore/hash/byte PASS. DEVIR_R42.md 5229 bayt SHA256 c5506cc008ce7c9eab707d91473285471711a0a1a9b510162a35d16ec921bec2. 46 host Python, R42.patch (ürün farkı), yeni kanıtlar, özgün R41 ZIP tek kopya history altında ve önceki zincir onun içinde. Tam repo değil. Ayrı dizinde unzip ve sha256sum -c MANIFEST.sha256. ZIP/PNG rutin main/Library yüklemesi yok. Beklenen M1.106 minimal 4 değişen/2 yeni/0 silinen,568 blob; expected-HEAD force:false [skip ci], uzak readback ayrı. R21–R41,145–169,ÜRÜN01–05,P03 50/50 commit,24 ZIP/22 benzersiz,1019 CRC/997 manifest,45957/47628 özgün bayt korunur. R34 özgün tam ZIP erişimi açık. R10–R14/tam Run10 PERSISTENCE_OPEN,21 Aralık2026 süre engeli,G0 PARTIAL,G1 BLOCKED,G2 OPEN. Yeni Actions 0; canlı bütçe sorgulanmadı. WORK KULLANMA,Work moduna yönlendirme yapma,Codex kullanma; sonraki bütün devirlerde bağlayıcı. Actions/Library/PCB/üretim/diğer proje/otomasyon yasak. TESPİT ET → ÜRET → GELİŞTİR → DOĞRULA → TESLİM ET;%70/%20/%10 planlama hedefi. Kullanıcıdan teknik işlem isteme.
Önerilen R43: geçerli çevrimde iki özgün kenar arasındaki tam/görünür süre ayrımını koruyarak, seçili HIGH/LOW/tam çevrim için kullanıcı kontrollü bir önceki/sonraki gerçek çevrimi ana dalgaya yeniden doğrulamalı aktarım. R36 onay ve tam SHA doğrulamasını atlama; yeni kapsam yalnız devam komutuyla.
