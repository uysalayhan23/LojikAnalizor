# LA03 olay protokolü
115200 8N1. LA01 C komutu aynen korunur. Ayrı LA03 sketch yüklenmelidir. E + mode byte (0 free,1 rising,2 falling) + channel byte (0..7). ACK ASCII LA03; geçersiz parametre ERR3. S stop; E oturumu sırasında başka komut gönderilmez.
8 bayt: A3 magic, kind, uint32 LE tick, state bit mask, CRC-8/ATM (poly 0x07, init=0, no reflection, xorout=0) ilk 7 bayt üzerinde. Tick nominal 100µs, timer ISR sayacı; fiziksel saat sapması/jitter ölçülmedi.
| Kind | Anlam |
|---:|---|
|1|BASE ilk gözlenen durum, tetik anı|
|2|CHANGE değişen durum|
|3|HEART her 10000 tick, değişim yoksa|
|4|STOP normal durdurma|
|5|LOST ilk tampon taşması; cihaz durur|
|6|TIMEOUT 10 s tetik bekleme|
|7|LIMIT 600 s oturum sınırı|
Terminal paket son pakettir, aynı tick olabilir. BASE öncesi veri yok. Tetik örneklenen kenar, pretrigger yok. HEART bağlantı kontrolüne yardımcı olur. CRC tüm bozulmaları garantiyle yakalamaz; paket sıra sayacı yok, fiziksel örnek arası darbe/ISR kaçırma algılanamaz. LOST tampon taşmasıdır, tüm olası kayıpların dedektörü değildir. Host LOST öncesi son intervali ihtiyatla çizmez. Eksik terminal oturum tamamlanmamış demektir.
