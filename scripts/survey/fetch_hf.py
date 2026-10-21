"""Download Hugging Face repos pinned by full commit hash (S-001 Viec 2) and log them.

Only weights/tokenizer/config/license files are fetched (no tf/flax/onnx duplicates).
Appends to results/survey/s001_models.jsonl.
"""
import datetime
import hashlib
import json
import sys
from pathlib import Path

from huggingface_hub import HfApi, snapshot_download

ROOT = Path(__file__).resolve().parents[2]
MODELS = Path(r"E:\LiveTranslate_models")
OUT = ROOT / "results" / "survey" / "s001_models.jsonl"
PATTERNS = ["*.json", "*.bin", "*.safetensors", "*.model", "*.txt", "*.md", "LICENSE*", "*.spm", "*.vocab"]
# name, repo, pinned commit
ITEMS = [
    ("phowhisper_small_hf", "vinai/PhoWhisper-small", "a86b604c346caf7148c37512eafe783a16420adb"),
    ("envit5_translation_hf", "VietAI/envit5-translation", "840bc88104d5a4277af740eaedb024df8c3093e7"),
    ("opus_mt_en_vi_hf", "Helsinki-NLP/opus-mt-en-vi", "989c9fb9ec63987901022baf0182dcec3e149be6"),
    ("opus_mt_vi_en_hf", "Helsinki-NLP/opus-mt-vi-en", "c8d2853e77f5fae31124d993e0b35176b1c8914e"),
    # reference only (license text / commit cross-check); no weights downloaded
    ("zipformer_vi_source_card", "zzasdf/viet_iter3_pseudo_label", "e827965a37aab92a4455566fac49c0e80a23afef"),
    ("parakeet_hf_card", "csukuangfj/sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8", "1ab9323565ddb038682214b292f588070a538ce2"),
]
CARD_ONLY = {"zipformer_vi_source_card", "parakeet_hf_card"}


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    only = set(sys.argv[1:])
    api = HfApi()
    for name, repo, rev in ITEMS:
        if only and name not in only:
            continue
        info = api.model_info(repo, revision=rev)  # 404 -> exception -> stop and report
        d = MODELS / name
        pats = ["README.md", "LICENSE*"] if name in CARD_ONLY else PATTERNS
        snapshot_download(repo, revision=rev, local_dir=str(d), allow_patterns=pats)
        files = {str(p.relative_to(d)): {"bytes": p.stat().st_size, "sha256": sha256(p)}
                 for p in sorted(d.rglob("*")) if p.is_file() and ".cache" not in p.parts}
        rec = {"name": name, "source": "huggingface", "repo": repo, "revision": rev,
               "resolved_sha": info.sha, "revision_match": info.sha == rev,
               "license_tag": getattr(info.card_data, "license", None) if info.card_data else None,
               "dir": str(d), "weights_downloaded": name not in CARD_ONLY, "files": files,
               "downloaded_at": datetime.datetime.now().astimezone().isoformat()}
        with OUT.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(name, info.sha, rec["revision_match"], rec["license_tag"], len(files))


if __name__ == "__main__":
    main()
