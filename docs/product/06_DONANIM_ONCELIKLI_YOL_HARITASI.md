# LA08 — Donanım öncelikli nihai ürün yol haritası V1.0 (BAĞLAYICI)
Kullanıcı onayı: 2026-12-10. Bu belge, AGENTS ve PROJECT_MANIFESTO ile birlikte uygulanır. Önce P5 mevcut yazılım bütünleşmesi, ardından donanım; gereksiz yeni yazılım özelliği/P6 yok. Daha eski yazılım ağırlıklı öncelik ifadelerinin yerine bu sıra geçer. Tarihsel kabul kayıtları değişmez. Üretim ve fiziksel kabul yetkisi verilmiş değildir.

## Aşamalar ve somut çıkışlar
| Aşama | Teslim | Çıkış kapısı |
|---|---|---|
| H0 — P5 yazılım kapanışı | ROOT PARTIAL2'de kalan özgün R43 bağımlılıkları, gerçek LA05App/ProtocolWorkbench TR/EN uçtan uca kabul, P5 M1.118/182, çalışır dağıtım talimatı | Yeni özellik yok; ana pencere kabulü PASS olmadan P5 yayımlanmaz. Windows/COM/fiziksel NOT_RUN ise ayrı açık kalır. |
| H1 — Koruma mimarisi (G1/G2) | R10–R21/R19A gerçek kaynaklı karşılaştırma, hata mekanizması ve elektriksel sınırlar; seçilebilir az parçalı mimari | G1 BLOCKED/G2 OPEN; simülasyon fiziksel güvenlik kanıtı değil. U9/SW9, CTR/IF/3.3V, reverse/ESD/surge, backfeed, UV/OV, brownout, missed trigger, rail collapse, single fault, safe rearm, SOA/termal ve izolasyon açıkları gerçek kanıtla ele alınır. |
| H2 — Nihai devre ve şema/BOM (G3) | Aynı seçilmiş revizyona ait gerçek çok sayfalı fonksiyonel KiCad şema, PDF, pin/net/NC/domain listesi ve kesin BOM | G1/G2 mimari önkoşulları; üretici pin/kılıf, footprint, tedarik ve ERC kök nedenleri doğrulanır; eski R19A net-hattı atlası nihai şema değildir. |
| H3 — PCB (G4) | Aynı revizyona ait KiCad board/project, placement/routing, test noktaları, stackup, izolasyon ve termal gerekçeler, DRC | G1–G3 kabul edilmeden yeni PCB yok. Eski R5/R6 DRC yeni karta taşınmaz. |
| H4 — Mekanik (G4) | Düzenlenebilir SCAD/CAD, STL, ölçülü çizim, konnektör/kablo/test noktası ve montaj erişimi | Aynı yeni PCB ve fiziksel fit; eski STL fiziksel kanıt değildir. |
| H5 — Teknik paket ve kabul (G5/G6) | Aynı revizyon firmware/host, TR/EN kullanıcı ve servis kılavuzu, hesap/simülasyon/ölçüm izlenebilirliği, montaj, kalibrasyon ve arıza giderme | Fiziksel düşük enerjili uzman bench ve gerçek Windows/COM/AVR kabulü ayrı; erişim yoksa NOT_EXECUTED/NOT_RUN. Kullanıcıdan kurulum veya teknik işlem isteme. |
| H6 — Üretim (G7) | Tam revizyon manifesti, onaylı BOM/PCB/Gerber/drill/montaj/kutu/firmware/host/doküman | Tüm ilgili G1–G6 gerçek kabul ve açık üretim onayı olmadan fabrikasyon/release yok. |

H0 tamamlanıncaya kadar yalnız mevcut P5 kapanışı ve zorunlu kusur düzeltmesi. Sonrasında H1–H6 sırası; G5'te yalnız gerçek ürün kusuru, cihaz uyumu, güvenlik veya zorunlu paketleme eksikleri. Yeni bağımsız analiz motoru, kozmetik mikro tur, tekrar test/rapor döngüsü yasak. Bağlayıcı planlama hedefi %85 gerçek ürün, %10 teknik doküman/kalıcı teslim, %5 gerekli hedefli doğrulama; fiziksel kapılar bu oranla atlanamaz. Donanım geliştirmesi için izin vardır, ancak üretim/PCB kapıları açılmadan fiili yeni kart tasarımı veya üretim yok. Belge ve kaynaklar her tur aynı revizyona izlenebilir; yalnız gerçek kanıt PASS. TESPİT ET → ÜRET → GELİŞTİR → DOĞRULA → TESLİM ET.

## Yetki ve korunacak durumlar
Yalnız uysalayhan23/LojikAnalizor mevcut main, expected-HEAD force:false [skip ci], minimal diff, tam tree ve readback; 4A/4B bağlayıcı. Work/Work yönlendirme/Codex/Actions koşusu/Library yazımı/diğer proje/otomasyon/PR/yeni dal/force-push/izinsiz silme yasak. G0 PARTIAL, G1 BLOCKED, G2/G3 OPEN, G4/G7 BLOCKED, G5 PARTIAL, G6 NOT_EXECUTED; R10–R14/tam Run10 PERSISTENCE_OPEN ve 21 Aralık 2026 kayıtlı süre sınırı, R34 özgün tam ZIP erişim engeli, toplu Tk timeout OPEN. Açık kapılar gerekçesiz değiştirilmez. 3.3V evrensel garanti yok; fiziksel nedensellik, emniyet, arıza kesinliği veya sertifika iddiası yok. Kullanıcıdan teknik işlem isteme.

## Durum güncellemesi — M1.118 / 182
H0 hedefli gerçek LA05 TR/EN kök kabulü 1/1 PASS ve P5 kaynak teslimi; önceki 2/2 ve 1/1 korunur. Sıradaki kapsam H1 G1/G2 koruma mimarisi. Windows/COM/fiziksel kabul ve tüm diğer açık kapılar değişmedi. P6 yok. [182 kabul kaydı](../engineering/182_LA08_URUN06_P5_RECORD_REVIEW.md).
