# LA08 — Ürün geliştirme ve eksiksiz teslim standardı V1.0
Kullanıcı talimatı 2026-12-08. Bağlayıcı: PROJECT_MANIFESTO.md ve AGENTS.md ile birlikte uygulanır. Amaç yalnız yazılım veya test sayısı değil, aynı revizyona ait gerçek, kullanılabilir, izlenebilir ve eksiksiz ürün.

## Çalışma konsepti
**Bağlayıcı çalışma konsepti (2026-12-09, kullanıcı talimatı): TESPİT ET → ÜRET → GELİŞTİR → DOĞRULA → TESLİM ET.** Her tur gerçek ürün eksiği/kusuru tespit edilir; kullanılabilir kaynak/çözüm üretilir; işlev, teknik doğruluk ve kullanıcı deneyimi geliştirilir; yalnız değişiklikten etkilenen gerekli hedefli kabul gerçekleştirilir ve hatalar onarılır; tamamlanan benzersiz kaynak ve kanıt kontrollü GitHub teslimiyle kalıcılaştırılır. %85 gerçek ürün, %10 teknik dokümantasyon ve kalıcı teslim, %5 gerekli hedefli doğrulama planlama hedefidir; güvenlik/nihai kabul atlanmaz. Sonuçsuz tekrar eden kaynak kurtarma, aynı test ve durum raporu döngüsü yok. Tam kabul edilemeyen aday çalışan üründen ayrı PARTIAL/BLOCKED olarak saklanır. Bu konsept ve Work yasağı sonraki bütün devir promptlarında açıkça korunur. Kullanıcıdan teknik işlem istenmez.

Normal geliştirme turlarında hedef dağılım %85 somut ürün/tasarım geliştirme, %10 teknik dokümantasyon ve kalıcı teslim, %5 gerekli hedefli doğrulama. Bu oran planlama hedefidir, güvenlik/kabul zorunluluklarını sınırlamaz; harcanan gerçek süre ölçülmedikçe ölçülmüş oran diye raporlanmaz. Gerekli fiziksel güvenlik, elektriksel, mekanik ve nihai kabul yapılmadan geçilmez.
Her tur gerçek ürün kusurunu gider, özelliği geliştir veya eksik kullanılabilir teslim dosyasını üret. Sadece rapor, tekrar eden aynı test, aynı kaynak kurtarma, test sayısı artırma yok. Test önceki kanıtı etkileyen değişiklik, gerçek hata veya zorunlu yeni kabul için yapılır. Başarısızlıkları gizleme. Ürün iyileştirmesi ve üretilebilir teslim çıktısı öncelikli. Tam kapsam tek turda mümkün değilse somut biten kısmı kalıcılaştır.
Öncelik: G1–G3 donanım ve tam şema hazırlığı, G4 aynı adayın PCB ve mekanik tasarımı ancak kapılar açılırsa; eş zamanlı bağımsız G5 kullanım ve uygulama geliştirmesi. Eski R6 kart, R19/R20 adayları ve LA05 aynı fiziksel revizyon gibi sunulamaz. G1/G2 açıkken yeni PCB/fabrikasyon veya üretim release yok. Kullanıcının yeni talimatı kapsamı zorunlu kılar, kapıları atlatma yetkisi vermez.

## Nihai teslim kapısı: tüm satırlar aynı revizyona izlenebilir
| Kalem | Gerekli gerçek teslim | Kapanış ölçütü |
|---|---|---|
| Gereksinimler | Girişler, doğrulanmış aralıklar, sınırlar, performans, arayüzler, kabul | Her gereksinim tasarım ve kanıtla izlenebilir; bilinmeyen açık |
| Elektrik şeması | KiCad düzenlenebilir standart çok sayfalı tam şema, PDF, net/pin haritası | Tüm bağlantılar aynı netlist; doğru pin/NC/polarite/ground-domain, ERC kök nedenleri kapalı |
| BOM | Her referans, adet, değer, tolerans, güç, kesin MPN/üretici, kılıf, footprint, onaylı tedarik | Netlist ve PCB eşleşir; belirsiz parça/alternatif requalification |
| PCB | KiCad .kicad_pcb/.kicad_pro, footprint ve katman/stackup, konnektör, test noktası, mekanik ölçüler | Aynı şema/netlist, tam routing, gerçek DRC ve izolasyon/termal/fault gerekçeleri; fiziksel fit ve üretim kapıları |
| Fabrikasyon | Gerber, drill, çizim, montaj listesi, üretim notu | Yalnız G1–G6 ve onay kapıları kapandıktan sonra G7; eski board kanıtı aktarılmaz |
| Mekanik | Düzenlenebilir SCAD/CAD, STL, ölçülü çizim, montaj ve kablo erişimi | Aynı PCB ölçü/konnektörleri ve gerçek fit |
| Firmware | Kaynak, derleme talimatı, derlenmiş HEX, pin/timer/protokol, sürüm | Gerçek hedef AVR build, protokol/timing ve donanım uyumu |
| Host | TR/EN çalışır giriş, kayıt/analiz/teşhis, hata durumları, bağımlılık/paket talimatı | Kabul edilmiş özellikler korunur, Windows/COM ve gerçek cihaz kanıtı ayrı |
| Kullanıcı kılavuzu | TR/EN kullanım, güvenli sınırlar, görseller, örnek kayıt, hata giderme | Güncel gerçek UI ve seçilmiş donanım, yanlış bağlantı teşviki yok |
| Mühendislik | Elektrik hesapları ve veri sayfası şartları, tolerans/termal/CTR/SOA, arıza analizi, tasarım gerekçesi, ölçüm belirsizliği | Model ve ölçüm ayrımı, gerçek kaynak ve açık durumlar |
| Servis | Pin/konnektör, test noktaları, yetkili düşük enerjili bench prosedür, bakım ve teşhis | Aynı donanım revizyonu; fiziksel güvenlik kanıtı |
| Kalıcılık | Kaynak/tree, sürüm manifesti, tekrar üretim komutu, hash, benzersiz kabul kanıtı | 4A/4B, expected-HEAD force:false, [skip ci], uzak okuma ve sıfır izinsiz silme |

%100 doğruluk ve eksiksizlik hedeftir; doğrulanmamış iddia, dosya, ölçüm veya garanti uydurulmaz. Bir kalem UNKNOWN/BLOCKED/NOT_RUN ise final release verilmez. Ara ürün taslağı açıkça etiketlenir; açık engeller ve gereken kanıt yazılır. Kullanıcı cihazına kurulum, yeni Actions, diğer repo/otomasyon, Library yazma/silme veya ücretli hizmet yok. Mevcut fiziksel kabul ve üretim sınırları sürer.

ÜRÜN06 hızlandırılmış yöntem: bir turda bağlantılı önemli işlevleri bütünleştir; mikro onay işleri, gereksiz regresyon ve rapor döngüsü yok. Zorunlu kabul ve fiziksel üretim kapıları aynen.

## 2026-12-10 kullanıcı onaylı öncelik eki (bağlayıcı)
[Donanım öncelikli nihai ürün yol haritası V1.0](06_DONANIM_ONCELIKLI_YOL_HARITASI.md) eski paralel yazılım geliştirme önceliğinin yerine geçer. P5 mevcut kapanıştan sonra yeni gereksiz yazılım özelliği yok. H1 güvenlik ve H2 nihai devre/şema/BOM, G1–G3 gerçek kapılarından sonra H3 PCB/H4 mekanik, H5 eş revizyon belge ve kabul, H6 yalnız tüm kapı ve açık üretim onayıyla. 4A/4B ve bütün güvenlik sınırları korunur.
