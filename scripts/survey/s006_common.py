# ===WCA-CHECKPOINT-START===
# workflow: survey
# clause: none
# component: s006_common
# last_updated_by: coding-agent@2026-10-31#009
# last_updated_at: 2026-10-31T10:35:00+07:00
#
# EXPERIENCES:
#   - id: survey-EXP-S006-001
#     content: >
#       s006_* dùng lại s002_common (chuẩn hóa S3, đếm lỗi, bootstrap) và s002_asr (nạp Parakeet) bằng import,
#       không sửa tệp S-002. Dạng rút gọn chỉ là số chẩn đoán phụ, áp đối xứng cả hai phía sau chuẩn hóa S3.
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE: []
#
# NOTES: []
# ===WCA-CHECKPOINT-END===
"""S-006 shared code: configs (every number has a name), MD5 check, LibriSpeech reading, contraction expansion
(diagnostic only), resumable bookkeeping. Torch-free."""
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import s002_common as C  # noqa: E402

# ------------------------------------------------------------------------------------------------ configs
SESSION = "S-006"
RESULTS = C.RESULTS
LICENSE_DIR = RESULTS / "s006_license"
DATA_JSON = RESULTS / "s006_data.json"
ASR_OUT = RESULTS / "s006_asr.jsonl"
REPORT_OUT = RESULTS / "s006_report.md"
SUMMARY_OUT = RESULTS / "s006_summary.json"

DATA_ROOT = Path(r"E:\LiveTranslateData\public\librispeech")
DOWNLOAD_DIR = DATA_ROOT / "_download"
SUBSET = "test-clean"
SUBSET_DIR = DATA_ROOT / "LibriSpeech" / SUBSET

OPENSLR_PAGE = "https://www.openslr.org/12/"
OPENSLR_BASE = "https://www.openslr.org/resources/12/"
ARCHIVE_NAME = f"{SUBSET}.tar.gz"
MD5_NAME = "md5sum.txt"
MODEL_CARD_URL = ("https://huggingface.co/nvidia/parakeet-tdt-0.6b-v2/raw/"
                  "ae9ad07059c7c739ffaf932226a8fe64ae2620b0/README.md")
MODEL_CARD_NAME = "parakeet_model_card_README.md"
DOWNLOAD_CHUNK = 1 << 20
HTTP_TIMEOUT_S = 120
USER_AGENT = "livetranslate-survey"

MODEL_KEY = "parakeet_tdt_0.6b_v2"
LANGUAGE = "en"
WER_LIMIT_PERCENT = 3.0             # rule fixed before the run (plan 009 Viec 3)
WER_LIMIT_VS_PUBLISHED = 2.0
GATE_LINE = "S-006: SẴN SÀNG CHẠY NẶNG"
GATE_ANSWER = "chạy"

S002_MODEL = "parakeet_tdt_0.6b_v2"
S002_DATASET = C.MAIN_DATASET
S002_OFFICIAL_PERCENT = 14.2        # S-002 report; Viec 2 must reproduce it at one decimal


# ------------------------------------------------------------------------------------------------ MD5
def md5_of_file(path: Path) -> str:
    digest = hashlib.md5()  # noqa: S324 - integrity check against the publisher's md5sum.txt, not security
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(DOWNLOAD_CHUNK), b""):
            digest.update(block)
    return digest.hexdigest()


def expected_md5(md5sum_text: str, file_name: str) -> str | None:
    """Find the line for `file_name` in an md5sum.txt ('<md5>  <name>' or '<md5> *<name>')."""
    for line in md5sum_text.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1].lstrip("*") == file_name:
            return parts[0].lower()
    return None


def verify_md5(path: Path, md5sum_text: str) -> dict:
    expected = expected_md5(md5sum_text, path.name)
    actual = md5_of_file(path)
    return {"file": path.name, "expected": expected, "actual": actual, "match": expected is not None and expected == actual}


# ------------------------------------------------------------------------------------------------ LibriSpeech
def read_transcripts(subset_dir: Path) -> list:
    """[(utt_id, speaker_id, chapter_id, text, flac_path)] sorted by utt_id; one `*.trans.txt` per chapter."""
    items = []
    for trans in sorted(subset_dir.glob("*/*/*.trans.txt")):
        for line in trans.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            utt_id, _, text = line.partition(" ")
            speaker, chapter, _ = utt_id.split("-", 2)
            items.append((utt_id, speaker, chapter, text, trans.parent / f"{utt_id}.flac"))
    items.sort(key=lambda item: item[0])
    return items


def read_flac_16k(path: Path):
    """Mono float32 at 16 kHz, in memory (same path as S-002 read_audio, no test-split concept here)."""
    import numpy as np
    import soundfile as sf
    import soxr
    data, rate = sf.read(path, dtype="float32")
    if data.ndim > 1:
        data = data.mean(axis=1)
    if rate != C.SAMPLE_RATE:
        data = soxr.resample(data, rate, C.SAMPLE_RATE, quality="HQ")
    return np.ascontiguousarray(data, dtype=np.float32), rate


# ------------------------------------------------------------------------------------------------ contractions (DIAGNOSTIC ONLY)
# Applied to already-normalised tokens (lower case, apostrophe kept inside words), on BOTH reference and hypothesis.
# Possessive 's is ambiguous and left alone; 's after the listed pronouns/words is expanded to 'is' (also stands for 'has').
IRREGULAR_CONTRACTIONS = {
    "won't": "will not", "can't": "can not", "cannot": "can not", "shan't": "shall not", "let's": "let us",
    "gonna": "going to", "wanna": "want to", "gotta": "got to",
}
SUFFIX_CONTRACTIONS = (("n't", " not"), ("'ll", " will"), ("'re", " are"), ("'ve", " have"), ("'m", " am"),
                       ("'d", " would"))
IS_HOSTS = frozenset(["it", "he", "she", "that", "there", "here", "what", "who", "where", "how", "when", "why"])
CONTRACTION_LIST_NOTE = ("irregular: " + ", ".join(f"{k}->{v}" for k, v in IRREGULAR_CONTRACTIONS.items())
                         + "; suffixes: " + ", ".join(f"{s}->{r.strip()}" for s, r in SUFFIX_CONTRACTIONS)
                         + "; 's -> is after " + ", ".join(sorted(IS_HOSTS)) + "; other 's untouched")


def expand_contractions(normalized: str) -> str:
    out = []
    for token in normalized.split():
        if token in IRREGULAR_CONTRACTIONS:
            out.extend(IRREGULAR_CONTRACTIONS[token].split())
            continue
        replaced = False
        for suffix, replacement in SUFFIX_CONTRACTIONS:
            if token.endswith(suffix) and len(token) > len(suffix):
                out.extend((token[:-len(suffix)] + replacement).split())
                replaced = True
                break
        if replaced:
            continue
        if token.endswith("'s") and token[:-2] in IS_HOSTS:
            out.extend((token[:-2], "is"))
            continue
        out.append(token)
    return " ".join(out)


def count_errors_pair(reference_text: str, hypothesis_text: str, language: str = LANGUAGE) -> dict:
    """Official (S3) counts and the diagnostic (S3 + contraction expansion on both sides) counts of one sentence."""
    ref = C.normalize_text(reference_text, language)
    hyp = C.normalize_text(hypothesis_text, language)
    official = C.count_errors(ref, hyp)
    diag = C.count_errors(expand_contractions(ref), expand_contractions(hyp))
    return {"ref_words": official["ref_words"], "errors": official["errors"],
            "ref_words_expanded": diag["ref_words"], "errors_expanded": diag["errors"]}


# ------------------------------------------------------------------------------------------------ bookkeeping
def done_utterances(path: Path = ASR_OUT) -> set:
    return {row["utt_id"] for row in C.read_jsonl(path) if row.get("kind") == "utterance"}


def pooled_percent(rows: list, errors_key: str, words_key: str, indices=None) -> float | None:
    indices = range(len(rows)) if indices is None else indices
    rate = C.pooled_rate([rows[i][errors_key] for i in indices], [rows[i][words_key] for i in indices])
    return None if rate is None else 100 * rate


def parse_published_wer(model_card_text: str, dataset_name: str = "LibriSpeech (clean)") -> float | None:
    """Read `value:` under the metadata block whose dataset name is `dataset_name` (HF model-card YAML)."""
    lines = model_card_text.splitlines()
    for index, line in enumerate(lines):
        if line.strip() == f"name: {dataset_name}":
            for follow in lines[index + 1:index + 14]:
                stripped = follow.strip()
                if stripped.startswith("value:"):
                    return float(stripped.split(":", 1)[1])
    return None
