# LA01 seri protokolü — LA02 uyumlu
115200 baud, 8N1. Host açar, olası reset için bekler, input buffer temizler, ASCII C (0x43) gönderir. Cevap:

| Ofset | Boyut | Anlam |
|---:|---:|---|
|0|4|ASCII LA01 (4C 41 30 31)|
|4|2|uint16 LE 1024 (00 04)|
|6|2|uint16 LE 100 µs (64 00)|
|8|1024|Her byte 8 kanal, bit0 CH1…bit7 CH8|

Örnek 0x81: CH1 ve CH8 aktif. Header doğrulanır; eksik byte timeout, geçersiz header ValueError. CRC, cihaz timestamp, sequence, framing recovery yok; aktarım bozulması her zaman yakalanamaz. Yeni komut gönderilmeden önce cevap tamamlanmalı. LA02 host monotonic timestamps ve UTC anchor; cihaz örnek başlangıç zamanı değildir. JSONL session ve frame kayıtları; continuous=false. between_requests_ns önceki teslim ile sonraki komut arasıdır, tam ölçüm boşluğu değildir. 1032 byte transfer ≥89.58ms. CSV time_us yalnız tek blok göreli örnek zamanı.
