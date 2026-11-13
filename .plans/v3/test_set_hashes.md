# v3 test set — frozen hashes (Orchestrator record; content never seen by the Orchestrator)

Frozen 13/11/2026 by the owner with `v3_script_tool.py hash`. Location outside the repo: `E:\LiveTranslate_work\script_test\` (file `SHA256SUMS.txt` there). `build` refuses if a file changes.

| file | SHA-256 |
|---|---|
| topic5.md | `9810c1d48dc8fe767406a6cd9c3ae576f05bfe62c40a4db7f88f9afd79daa5ef` |
| topic6.md | `62b52ec11db1260e62d573b179afd83c7db050d7093ce4a05c7858adfc6fcc7e` |

Counts (from `check`): topic 5 — en 40, vi 39; topic 6 — en 40, vi 34. Per direction: en-source 80, vi-source 73 (minimum 60 met). `||*` lines: 0. Genres: t5 conversation, t6 lecture (tool `GENRE`).

Incident 13/11: the two files were first saved under `.plans/owner/v3_dev/` (inside the repo); moved out before any `git add`; `git status` confirmed nothing staged; the dev set still verifies (`hashes OK (4 files)`, 344 sentences). The Orchestrator did not open either file.

Use: recorded 13/11 evening; used **once** at S5 after Lock B is locked.
