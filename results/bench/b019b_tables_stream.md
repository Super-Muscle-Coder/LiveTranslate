| set | column | segments | boundary F1 (time) | P/R | finalize p50/p95 ms | fragmented | >30 words |
|---|---|---|---|---|---|---|---|
| vi | off B-015v3 | 716 | 0.245 | 0.16/0.51 | 515/625 | 0.292 | 0.028 |
| vi | on B-019 | 410 | 0.421 | 0.33/0.57 | 594/4407 | 0.163 | 0.117 |
| vi | on B-019b | 405 | 0.424 | 0.34/0.57 | 594/3969 | 0.156 | 0.119 |
| en | off B-015v3 | 424 | 0.435 | 0.37/0.52 | 1375/2547 | 0.045 | 0.019 |
| en | on B-019 | 441 | 0.611 | 0.51/0.75 | 2391/5578 | 0.054 | 0.018 |
| en | on B-019b | 443 | 0.609 | 0.51/0.75 | 2125/5375 | 0.036 | 0.016 |
| ru | off B-015v3 | 401 | 0.357 | 0.30/0.45 | 562/1406 | 0.045 | 0.000 |
| ru | on B-019 | 420 | 0.591 | 0.48/0.77 | 1492/5140 | 0.040 | 0.005 |
| ru | on B-019b | 434 | 0.562 | 0.45/0.74 | 1102/4703 | 0.021 | 0.000 |
| en-l2vi | off B-015v3 | 544 | 0.501 | 0.54/0.47 | 1063/2391 | 0.096 | 0.000 |
| en-l2vi | on B-019 | 636 | 0.707 | 0.70/0.71 | 2633/6531 | 0.079 | 0.000 |
| en-l2vi | on B-019b | 613 | 0.689 | 0.70/0.68 | 2422/6266 | 0.067 | 0.000 |

```json
{
 "vi": {
  "audio_min": 44.6,
  "punct_applied_n": 3364,
  "punct_applied_p50_ms": 16.0,
  "punct_applied_p95_ms": 46.0,
  "commit_reasons": {
   "reason=pause": 280,
   "reason=model": 124,
   "reason=flush": 1
  },
  "forced_cut_n": 23,
  "v2_pause_after_forced_cut_stream_200ms": 5,
  "v2_in_b019_for_reference": 0,
  "ws_peak_mb": 1044.7,
  "commit_peak_mb": 2897.4,
  "rss_peak_mb_bench_sampler": 1049.7,
  "priority_seen": [
   "Normal"
  ],
  "ended_reason": "source_ended",
  "error_code": null,
  "chunks_dropped": 0
 },
 "en": {
  "audio_min": 44.6,
  "punct_applied_n": 2012,
  "punct_applied_p50_ms": 16.0,
  "punct_applied_p95_ms": 32.0,
  "commit_reasons": {
   "reason=model": 173,
   "reason=pause": 270
  },
  "forced_cut_n": 137,
  "v2_pause_after_forced_cut_stream_200ms": 55,
  "v2_in_b019_for_reference": 0,
  "ws_peak_mb": 1669.7,
  "commit_peak_mb": 3493.7,
  "rss_peak_mb_bench_sampler": 1674.6,
  "priority_seen": [
   "Normal"
  ],
  "ended_reason": "source_ended",
  "error_code": null,
  "chunks_dropped": 0
 },
 "ru": {
  "audio_min": 42.8,
  "punct_applied_n": 3157,
  "punct_applied_p50_ms": 16.0,
  "punct_applied_p95_ms": 32.0,
  "commit_reasons": {
   "reason=model": 192,
   "reason=pause": 242
  },
  "forced_cut_n": 164,
  "v2_pause_after_forced_cut_stream_200ms": 70,
  "v2_in_b019_for_reference": 0,
  "ws_peak_mb": 1029.7,
  "commit_peak_mb": 1865.8,
  "rss_peak_mb_bench_sampler": 1034.6,
  "priority_seen": [
   "Normal"
  ],
  "ended_reason": "source_ended",
  "error_code": null,
  "chunks_dropped": 0
 },
 "en-l2vi": {
  "audio_min": 43.8,
  "punct_applied_n": 1902,
  "punct_applied_p50_ms": 16.0,
  "punct_applied_p95_ms": 31.0,
  "commit_reasons": {
   "reason=pause": 333,
   "reason=model": 280
  },
  "forced_cut_n": 79,
  "v2_pause_after_forced_cut_stream_200ms": 33,
  "v2_in_b019_for_reference": 0,
  "ws_peak_mb": 1674.1,
  "commit_peak_mb": 3498.2,
  "rss_peak_mb_bench_sampler": 1674.1,
  "priority_seen": [
   "Normal"
  ],
  "ended_reason": "source_ended",
  "error_code": null,
  "chunks_dropped": 0
 }
}
```
