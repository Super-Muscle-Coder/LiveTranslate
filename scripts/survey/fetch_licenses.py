"""Snapshot original license texts (S-001 Viec 3) into results/survey/licenses/<component>/<date>/.

Each saved file is listed in meta.json with URL, HTTP status, bytes, sha256, fetch time.
No legal conclusion is drawn here; see s001_license_check.md for the match table.
"""
import datetime
import hashlib
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "results" / "survey" / "licenses"
TODAY = datetime.date.today().isoformat()
GH = "https://raw.githubusercontent.com/"
HF = "https://huggingface.co/"
SRC = {
    "sherpa-onnx": {"LICENSE": GH + "k2-fsa/sherpa-onnx/v1.13.8/LICENSE"},
    "ctranslate2": {"LICENSE": GH + "OpenNMT/CTranslate2/v4.8.3/LICENSE"},
    "silero-vad": {"LICENSE": GH + "snakers4/silero-vad/master/LICENSE"},
    "zipformer-vi": {"README.md": HF + "zzasdf/viet_iter3_pseudo_label/raw/e827965a37aab92a4455566fac49c0e80a23afef/README.md",
                     "apache-2.0.txt": "https://www.apache.org/licenses/LICENSE-2.0.txt"},
    "parakeet-tdt-0.6b-v2": {"README_nvidia.md": HF + "nvidia/parakeet-tdt-0.6b-v2/raw/ae9ad07059c7c739ffaf932226a8fe64ae2620b0/README.md",
                             "README_sherpa_conversion.md": HF + "csukuangfj/sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8/raw/1ab9323565ddb038682214b292f588070a538ce2/README.md",
                             "cc-by-4.0-legalcode.txt": "https://creativecommons.org/licenses/by/4.0/legalcode.txt"},
    "envit5-translation": {"README.md": HF + "VietAI/envit5-translation/raw/840bc88104d5a4277af740eaedb024df8c3093e7/README.md"},
    "phowhisper-small": {"README.md": HF + "vinai/PhoWhisper-small/raw/a86b604c346caf7148c37512eafe783a16420adb/README.md",
                         "LICENSE_github": GH + "VinAIResearch/PhoWhisper/main/LICENSE"},
    "opus-mt-en-vi": {"README.md": HF + "Helsinki-NLP/opus-mt-en-vi/raw/989c9fb9ec63987901022baf0182dcec3e149be6/README.md",
                      "apache-2.0.txt": "https://www.apache.org/licenses/LICENSE-2.0.txt"},
    "opus-mt-vi-en": {"README.md": HF + "Helsinki-NLP/opus-mt-vi-en/raw/c8d2853e77f5fae31124d993e0b35176b1c8914e/README.md",
                      "apache-2.0.txt": "https://www.apache.org/licenses/LICENSE-2.0.txt"},
}
EXTRA = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {}  # {"component": {"file": "url"}}


def main():
    for comp, files in {**SRC, **EXTRA}.items():
        d = BASE / comp / TODAY
        d.mkdir(parents=True, exist_ok=True)
        meta = []
        for fname, url in files.items():
            rec = {"file": fname, "url": url, "fetched_at": datetime.datetime.now().astimezone().isoformat()}
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "livetranslate-survey"})
                with urllib.request.urlopen(req, timeout=60) as r:
                    data = r.read()
                    rec["http_status"] = r.status
                (d / fname).write_bytes(data)
                rec.update(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
            except (urllib.error.URLError, OSError) as e:
                rec.update(http_status=getattr(e, "code", None), error=str(e))
            meta.append(rec)
            print(comp, fname, rec.get("http_status"), rec.get("bytes"), rec.get("error", ""))
        (d / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
