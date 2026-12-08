# R19 — tam şema ve revizyon kapısı (ÜRÜN02 DRAFT)

Üretim onayı YOK. Bu çalışma R19 deneysel saha + R18 lojik birleşimidir, R20 ayrı deneydir. Ürün Geliştirme ve Eksiksiz Teslim Standardı V1.0 bağlayıcı.

## Tam teknik kapsam

224 referans: 120 saha, 104 lojik/UART/besleme. 605 mantıksal pin, 581 bağlı uç, 24 NC, 156 net, 10 model iletken bölgesi; 48 BOM grubu. 32 split-bias direnç değişimi, R18 lojik korunur. Model izolasyon bölgeleri fiziksel izolasyon garantisi değildir.

KiCad taslak: R19_DRAFT.kicad_sch + 13 alt sayfa (CH01–08, POWER, UART_A/B, GUARD_A/B), R19Draft.kicad_sym, sym-lib-table, proje. Özel net etiketli semboller; çok pinli elemanlar pin bloklarıdır; standart üretici sembolü/kılıf yeterliliği yok. Native KiCad açılış, ERC, netlist ihracı NOT_RUN. PDF 14 A2 sayfalık bağımsız vektör atlas; KiCad plot değildir. BOM_BY_REF 224 satır, BOM_GROUPED 48 grup, PIN_MAP 605 satır, NETLIST 156 satır, SERVICE_INTERFACES 39 satır. 62 referansta aday MPN,162 referansta kesin MPN açık. Tolerans/güç/gerilim alanları model metninden alınır; UNSPECIFIED bilinmeyendir, gerilim sütunu mutlak sınır değildir.

## Yeniden üretim

Depo kökünde mevcut Python 3.13.5 ve Node 22.16.0 ortamında:

```sh
python hardware/R2DTR19/generate_product.py yeni-taslak
python hardware/R2DTR19/verify_product.py yeni-taslak
python hardware/R2DTR19/render_atlas.py yeni-taslak/R19-Sema-Atlasi.pdf
```

PDF için ReportLab; kullanıcı cihazında kurulum istenmez. ÜRÜN01 saha tablosu mevcutsa verify komutuna --field-map R19_FIELD_PIN_MAP.csv eklenebilir. Kaynak zinciri Git hashleriyle sabittir; eski girdiler değişirse durur. Native KiCad değil, bağımsız yapısal okuma. Nihai teslim ZIP'i geçici kullanıcı teslimidir; yeniden üretim kaynakları main'de tutulur. PDF normalizasyonu nedeniyle birebir PDF/ZIP byte üretimi kabul edilmemiştir.

## Revizyon bağlayıcılığı

PCB ancak aynı DESIGN.json ve şema root kimliği, native netlist ile 605 pinin doğrulanması, kesin MPN/pin/footprint yeterliliği ve G1–G3 kapanışı sonrası üretilir. Eski 80 parçalı PCB'nin yeni tasarıma uyum iddiası yok. G0 PARTIAL; G1 BLOCKED; G2 OPEN; G3 OPEN_NATIVE_ERC_NOT_RUN; G4/G7 BLOCKED. Gerber, delik, mekanik fit, üretim BOM'u yok. 0/288 gerçek saha ölçümü; UART açılış/kapanış, reverse/CTR/SOA/termal, 3.3V headroom, BBM, gerçek Pro Mini ve kılıf pin kontrolleri açık. Sahaya bağlantı/fabrikasyon yasak. G5 bağımsız yazılım kazanımları korunur.

Ürün03: fiziksel parça/pin/footprint seçimleri ve daha okunabilir geleneksel devre şeması; somut G1/G2 kusurlarını gerçek kanıtla çöz, native KiCad imkânı varsa ERC ve netlist. Eski testleri sırf rapor için yineleme. [Teknik devir 116](../engineering/116_LA08_URUN_ODAKLI_TESLIM02.md).
