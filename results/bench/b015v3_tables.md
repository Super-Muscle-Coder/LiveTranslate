
**v5dev-vi** (old = `v5dev-vi-longform` run r0, new = `v5dev-vi-longform-v3`)

| metric | old | new |
|---|---|---|
| segments | 406 | 716 |
| sec med/p90/p99/max | 5.1/8.6/9.0/9.0 | 2.3/5.8/8.7/9.0 |
| words med/p90/p99/max | 15/28/34/35 | 8/21/35/39 |
| >15 s | 0.000 | 0.000 |
| >30 words | 0.039 | 0.028 |
| fragmented | 0.071 | 0.292 |
| boundary F1 | 0.322 | 0.245 |
| boundary P/R | 0.24/0.49 | 0.16/0.51 |
| finalize p50/p95 ms | 547/1437 | 515/625 |
| F1 gap 150 | 0.25 | 0.10 |
| F1 gap 250 | 0.37 | 0.14 |
| F1 gap 350 | 0.40 | 0.22 |
| F1 gap 600 | 0.21 | 0.33 |
| F1 gap 900 | 0.37 | 0.40 |
| punct F1 . | 0.69 | 0.43 |
| punct F1 , | 0.00 | 0.00 |
| punct F1 ? | 0.00 | 0.00 |
| punct F1 ! | 0.00 | 0.00 |

**v5dev-en** (old = `v5dev-en-longform` run r0, new = `v5dev-en-longform-v3`)

| metric | old | new |
|---|---|---|
| segments | 330 | 424 |
| sec med/p90/p99/max | 5.8/8.6/9.0/9.0 | 5.8/8.6/9.0/9.0 |
| words med/p90/p99/max | 14/24/31/33 | 15/25/33/36 |
| >15 s | 0.000 | 0.000 |
| >30 words | 0.012 | 0.019 |
| fragmented | 0.073 | 0.045 |
| boundary F1 | 0.286 | 0.435 |
| boundary P/R | 0.25/0.34 | 0.37/0.52 |
| finalize p50/p95 ms | 1421/2516 | 1375/2547 |
| F1 gap 150 | 0.20 | 0.19 |
| F1 gap 250 | 0.35 | 0.20 |
| F1 gap 350 | 0.25 | 0.36 |
| F1 gap 600 | 0.45 | 0.70 |
| F1 gap 900 | 0.22 | 0.66 |
| punct F1 . | 0.86 | 0.84 |
| punct F1 , | 0.74 | 0.72 |
| punct F1 ? | 0.00 | 0.00 |
| punct F1 ! | 0.00 | 0.00 |

**v5dev-ru** (old = `v5dev-ru-longform` run r0, new = `v5dev-ru-longform-v3`)

| metric | old | new |
|---|---|---|
| segments | 348 | 401 |
| sec med/p90/p99/max | 5.4/8.6/9.0/9.0 | 6.6/8.7/9.0/9.0 |
| words med/p90/p99/max | 11/19/22/24 | 14/20/24/27 |
| >15 s | 0.000 | 0.000 |
| >30 words | 0.000 | 0.000 |
| fragmented | 0.057 | 0.045 |
| boundary F1 | 0.114 | 0.357 |
| boundary P/R | 0.09/0.15 | 0.30/0.45 |
| finalize p50/p95 ms | 547/1187 | 562/1406 |
| F1 gap 150 | 0.16 | 0.13 |
| F1 gap 250 | 0.08 | 0.19 |
| F1 gap 350 | 0.03 | 0.18 |
| F1 gap 600 | 0.12 | 0.50 |
| F1 gap 900 | 0.16 | 0.68 |
| punct F1 . | 0.81 | 0.50 |
| punct F1 , | 0.00 | 0.00 |
| punct F1 ? | 0.00 | 0.00 |
| punct F1 ! | 0.00 | 0.00 |

**v5dev-en-l2vi** (old = `v5dev-en-l2vi-longform` run r0, new = `v5dev-en-l2vi-longform-v3`)

| metric | old | new |
|---|---|---|
| segments | 594 | 544 |
| sec med/p90/p99/max | 3.0/7.5/8.8/9.0 | 3.3/8.1/8.9/9.0 |
| words med/p90/p99/max | 7/17/23/26 | 9/20/24/26 |
| >15 s | 0.000 | 0.000 |
| >30 words | 0.000 | 0.000 |
| fragmented | 0.101 | 0.096 |
| boundary F1 | 0.664 | 0.501 |
| boundary P/R | 0.66/0.66 | 0.54/0.47 |
| finalize p50/p95 ms | 968/2140 | 1063/2391 |
| F1 gap 150 | 0.31 | 0.10 |
| F1 gap 250 | 0.45 | 0.08 |
| F1 gap 350 | 0.71 | 0.23 |
| F1 gap 600 | 0.82 | 0.84 |
| F1 gap 900 | 0.86 | 0.82 |
| punct F1 . | 0.00 | 0.00 |
| punct F1 , | 0.00 | 0.00 |
| punct F1 ? | 0.00 | 0.00 |
| punct F1 ! | 0.00 | 0.00 |

5 longest finalized segments by words (dev -v3 sets, cut at 30 words)

- v5dev-vi-v3, 39 words: Phát âm trong tiếng ý tương đối dễ vì đa phần các từ đều viết sao đọc vậy mục tiêu chính của khoa học là tìm ra cách thức mà …
- v5dev-vi-v3, 38 words: Công viên có diện tích trên mười chín ngàn năm trăm ki lô mét vuông và được chia thành mười bốn khu sinh thái khác nhau mỗi khu là nơi …
- v5dev-vi-v3, 38 words: Công viên có diện tích trên mười chín ngàn năm trăm ki lô mét vuông và được chia thành mười bốn khu sinh thái khác nhau mỗi khu là nơi …
- v5dev-vi-v3, 36 words: Họ vẫn cần sự thích nghi như trước kia điều lệ cần có sự nhất trí từ tất cả các bang trước khi sửa đổi và các bang xem nhẹ …
- v5dev-vi-v3, 36 words: Bảo rằng bất cứ một hành động nào ở i rắc vào thời điểm này sẽ giúp chấm dứt chiến tranh phe phái sự gia tăng bạo lực hay sự …
