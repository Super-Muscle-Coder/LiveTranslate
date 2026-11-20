"""S-020: số đếm, băm của các bộ A0. Không in chữ."""
import collections, hashlib, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import a0_build as b
cfg = b.load_config(); root = Path(cfg["datasets_root"])
names = [f"v5{s}-{l}-longform" for l in ("vi", "en", "ru") for s in ("dev", "test")] + [cfg["l2_dataset_id"]]
texts = {}
print("| bộ | đoạn | câu | nhóm nói | thời lượng (s) | min–max đoạn (s) | khoảng lặng ms (150/250/350/600/900) | lặng từ bản ghi / tổng hợp | sha256 manifest | sha256 answer_key |")
print("|---|---|---|---|---|---|---|---|---|---|")
for n in names:
    d = root / n; m = json.loads((d / "dataset_manifest.json").read_text(encoding="utf-8")); k = json.loads((d / "answer_key.json").read_text(encoding="utf-8"))
    durs = [c["duration_ms"] / 1000 for c in m["clips"]]
    utts = [u for c in k["clips"] for u in c["utterances"]]
    gaps = collections.Counter(u["gap_before_ms"] for u in utts if u["index"])
    ns = collections.Counter(u["noise_source"] for u in utts if u["index"])
    groups = collections.Counter(c.get("gender") or c.get("speaker") for c in k["clips"])
    texts[n] = {" ".join(u["reference_text"].lower().split()) for u in utts}
    print(f"| {n} | {len(durs)} | {len(utts)} | {dict(groups)} | {sum(durs):.0f} | {min(durs):.0f}–{max(durs):.0f} | "
          + "/".join(str(gaps[g]) for g in cfg["gap_choices_ms"]) + f" | {ns['own_silence']}/{ns['synthetic']} | `{b.sha256_file(d/'dataset_manifest.json')}` | `{b.sha256_file(d/'answer_key.json')}` |")
print()
for l in ("vi", "en", "ru"):
    print(f"trùng câu dev∩test ({l}, theo chữ chuẩn hóa): {len(texts[f'v5dev-{l}-longform'] & texts[f'v5test-{l}-longform'])}")
