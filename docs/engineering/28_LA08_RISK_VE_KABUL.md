# LA08 — risk ve kabul
R0/R1/R2 ayrı revizyon olarak korunmuştur. R1 açık giriş marjı, önceki gate HIGH (0.99*Vcc), 3.3V kademe, 4.75/5.25V, 7 bağımsız direnç tolerans işareti, ±4mV offset; 512 köşe / kombinasyon. 3 pulldown seçeneği ve -2/0/+2/+10µA varsayımsal net enjeksiyon ile 6144 köşe. Kaçak değerleri bileşen garantisi değildir. Marj Vref−Vsense; negatif değer yanlış aktif ihtimali. Minimum marj mV:
|pulldown|−2µA|0µA|+2µA|+10µA|
|---|---:|---:|---:|---:|
|yok|20.782|5.437|-9.908|-71.289|
|330k|33.284|18.114|2.944|-57.735|
|100k|39.899|24.822|9.745|-50.563|
100k pulldown 24V'ta 240µA ek yük, 330k 72.7µA. Yeni direnç BOM/şemaya uygulanmadı; tüm sıcaklık, kaçak, offset, güç sekansı ve gerçek giriş testi olmadan güvenli seçim yapılamaz.
R2 QP C-E kısa varsayımı: ideal 28.8V kaynak, Vf LED 1.2V, seri diyot .25V, 100R => 273.5mA, 7.480W direnç kaybı. Gerçek arızada diyot/LED/direnç zarar görebilir; model fiziksel fault limit değildir. PC817 çıkışının çekmesi gereken akım için ihtiyatlı ayrı köşeler (5.25V−0.3*4.75V)/(4.7k*0.99)=0.822mA. 3.3V giriş IF 5mA altına düşebildiğinden CTR/doğrulanmış LOW seviyesi kabulü yok. Tek arıza sınırlama, ters polarite, TVS/SOA/ısı ve fiziksel eşik açık. R2 nihai mimari seçilmedi.
R1/R2 netlist-CAD pin denetimi sırasıyla 570/570 ve 218/218, 0 missing/extra/cross-island mapping. Bu ERC değildir. KiCad gerçek kütüphane/import/footprint, PCB/DRC, AVR/Windows/COM, fiziksel ve mekanik kabul açık. Mevcut 158x66 PCB zarfı varsayım. Üretim ve makine bağlantısı onayı yok.
