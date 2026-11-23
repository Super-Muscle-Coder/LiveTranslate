| set | flag | segments | boundary F1 (time) | P/R | finalize p50/p95 ms | fragmented | seg sec med/p99 | seg words med/p99 | >30 words |
|---|---|---|---|---|---|---|---|---|---|
| vi | off (B-015v3) | 716 | 0.245 | 0.16/0.51 | 515/625 | 0.292 | 2.3/8.7 | 8/35 | 0.028 |
| vi | ON (B-019) | 410 | 0.421 | 0.33/0.57 | 594/4407 | 0.163 | 2.7/8.2 | 16/44 | 0.117 |
| en | off (B-015v3) | 424 | 0.435 | 0.37/0.52 | 1375/2547 | 0.045 | 5.8/9.0 | 15/33 | 0.019 |
| en | ON (B-019) | 441 | 0.611 | 0.51/0.75 | 2391/5578 | 0.054 | 4.6/8.9 | 14/32 | 0.018 |
| ru | off (B-015v3) | 401 | 0.357 | 0.30/0.45 | 562/1406 | 0.045 | 6.6/9.0 | 14/24 | 0.000 |
| ru | ON (B-019) | 420 | 0.591 | 0.48/0.77 | 1492/5140 | 0.040 | 4.4/8.9 | 12/27 | 0.005 |
| en-l2vi | off (B-015v3) | 544 | 0.501 | 0.54/0.47 | 1063/2391 | 0.096 | 3.3/8.9 | 9/24 | 0.000 |
| en-l2vi | ON (B-019) | 636 | 0.707 | 0.70/0.71 | 2633/6531 | 0.079 | 3.2/8.8 | 8/22 | 0.000 |

```json
{
 "vi": {
  "audio_min": 44.6,
  "punct_applied_n": 3365,
  "punct_applied_p50_ms": 16.0,
  "punct_applied_p95_ms": 47.0,
  "commit_reasons": {
   "reason=pause": 277,
   "reason=model": 131,
   "reason=cap": 1,
   "reason=flush": 1
  },
  "ws_peak_mb": 1041.6,
  "commit_peak_mb": 2894.2,
  "rss_peak_mb_bench_sampler": 1046.3,
  "priority_seen": [
   "Normal"
  ],
  "ended_reason": "source_ended",
  "error_code": null,
  "chunks_dropped": 0
 },
 "en": {
  "audio_min": 44.6,
  "punct_applied_n": 2005,
  "punct_applied_p50_ms": 16.0,
  "punct_applied_p95_ms": 32.0,
  "commit_reasons": {
   "reason=model": 218,
   "reason=pause": 223
  },
  "ws_peak_mb": 1669.6,
  "commit_peak_mb": 3494.1,
  "rss_peak_mb_bench_sampler": 1678.0,
  "priority_seen": [
   "Normal"
  ],
  "ended_reason": "source_ended",
  "error_code": null,
  "chunks_dropped": 0
 },
 "ru": {
  "audio_min": 42.8,
  "punct_applied_n": 3150,
  "punct_applied_p50_ms": 16.0,
  "punct_applied_p95_ms": 46.0,
  "commit_reasons": {
   "reason=model": 239,
   "reason=pause": 181
  },
  "ws_peak_mb": 1027.9,
  "commit_peak_mb": 1864.4,
  "rss_peak_mb_bench_sampler": 1092.4,
  "priority_seen": [
   "Normal"
  ],
  "ended_reason": "source_ended",
  "error_code": null,
  "chunks_dropped": 0
 },
 "en-l2vi": {
  "audio_min": 43.8,
  "punct_applied_n": 1890,
  "punct_applied_p50_ms": 16.0,
  "punct_applied_p95_ms": 31.0,
  "commit_reasons": {
   "reason=pause": 302,
   "reason=model": 334
  },
  "ws_peak_mb": 1669.1,
  "commit_peak_mb": 3492.9,
  "rss_peak_mb_bench_sampler": 1675.1,
  "priority_seen": [
   "Normal"
  ],
  "ended_reason": "source_ended",
  "error_code": null,
  "chunks_dropped": 0
 }
}
```
