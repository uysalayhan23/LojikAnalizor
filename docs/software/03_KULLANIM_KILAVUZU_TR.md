# Lojik Analizör LA02 — Kullanım kılavuzu (TR)
## Kurulum
Şu anda EXE yok. Windows Python 3.10+ (Tcl/Tk dahil) ve pyserial gerekir. GitHub kaynak ZIP'ini aç. Proje kökünde `python -m pip install pyserial`, ardından `python host/gui.py`. Donanım için USB-TTL sürücüsü gerekebilir; üretici sürücüsü kullan. Fiziksel kabul tamamlanmadan saha devresine bağlama.
## İlk kullanım
Simülasyon düğmesi donanım olmadan örnek grafikleri gösterir; kaynak etiketi Simülasyon olmalıdır. TR/EN menüsü dili değiştirir. COM listesini Yenile; doğru portu seç, Tek kayıt düğmesi C komutunu gönderir. Hata çıkarsa COM başka uygulamada açık mı, kart besleniyor mu, 115200 ve firmware doğru mu kontrol et. LA02 yalnız LA01 çerçevesini kabul eder.
## Grafik ve ölçüm
8 kanalın kutularını aç/kapat; isimleri düzenle. 3.3/5/12/24 V alanları etiket, elektriksel kademe seçmez. 1/2/4/8/16× zoom, yatay kaydırma. Sol tık A, sağ tık B; ölçüm kanalını seç. A/B arası fark ms; frekans ve periyot için en az iki yükselen kenar, duty yalnız tam çevrimler üzerinden. Sabit lojik seviyede frekans yok. Nominal örnekleme ve opto gecikmesi sonucu etkiler.
## Kayıt
CSV kaydet yalnız görüntülenen blok. Uzun kayıt JSONL dosya yolu ister; Durdur mevcut blok tamamlandıktan sonra durdurmayı talep eder. Kayıt aç son bloğu gösterir, tüm oturum navigasyonu yok. Bloklar arası sinyal kaybı olabilir; kesintisiz kayıt değildir. Uygulamayı kapatmadan önce Durdur. Gerçek COM ve Windows GUI kabulü henüz tamamlanmadı.
