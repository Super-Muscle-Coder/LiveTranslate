# ===WCA-CHECKPOINT-START===
# workflow: survey
# clause: none
# component: s006_fetch
# last_updated_by: coding-agent@2026-10-31#009
# last_updated_at: 2026-10-31T10:40:00+07:00
#
# EXPERIENCES:
#   - id: survey-EXP-S006-002
#     content: >
#       Nguồn duy nhất: OpenSLR SLR12 (trang, test-clean.tar.gz, md5sum.txt) và thẻ mô hình Parakeet đã ghim commit.
#       MD5 không khớp thì dừng, không giải nén. Giải nén bằng tarfile filter="data" vào thư mục ngoài kho.
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE: []
#
# NOTES: []
# ===WCA-CHECKPOINT-END===
"""S-006 Viec 1: download test-clean + md5sum.txt from OpenSLR SLR12, verify MD5, extract, count, write s006_data.json.

  python s006_fetch.py            # resumable: skips a verified archive, skips extraction when already extracted
Stops (exit 2) when the MD5 does not match or a page asks for a login.
"""
import datetime
import hashlib
import json
import sys
import tarfile
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import s002_common as C  # noqa: E402
import s006_common as S  # noqa: E402


def http_get_text_or_bytes(url: str) -> tuple:
    request = urllib.request.Request(url, headers={"User-Agent": S.USER_AGENT})
    with urllib.request.urlopen(request, timeout=S.HTTP_TIMEOUT_S) as response:
        return response.status, response.read()


def download_file(url: str, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_suffix(target.suffix + ".part")
    request = urllib.request.Request(url, headers={"User-Agent": S.USER_AGENT})
    with urllib.request.urlopen(request, timeout=S.HTTP_TIMEOUT_S) as response, open(temp, "wb") as handle:
        while True:
            block = response.read(S.DOWNLOAD_CHUNK)
            if not block:
                break
            handle.write(block)
    temp.replace(target)


def snapshot(url: str, name: str, meta: list) -> bytes:
    status, data = http_get_text_or_bytes(url)
    S.LICENSE_DIR.mkdir(parents=True, exist_ok=True)
    (S.LICENSE_DIR / name).write_bytes(data)
    meta.append({"file": name, "url": url, "http_status": status, "bytes": len(data),
                 "sha256": hashlib.sha256(data).hexdigest(), "fetched_at": C.now_iso()})
    return data


def safe_extract(archive: Path, destination: Path) -> None:
    with tarfile.open(archive, "r:gz") as tar:
        tar.extractall(destination, filter="data")


def count_corpus(items: list) -> dict:
    import soundfile as sf
    seconds = 0.0
    rates = set()
    for _, _, _, _, flac in items:
        info = sf.info(flac)
        seconds += info.frames / info.samplerate
        rates.add(info.samplerate)
    return {"utterances": len(items), "hours": round(seconds / 3600, 4), "seconds": round(seconds, 2),
            "speakers": len({item[1] for item in items}), "sample_rates": sorted(rates)}


def main() -> int:
    meta = []
    page = snapshot(S.OPENSLR_PAGE, "openslr_slr12_page.html", meta)
    page_text = page.decode("utf-8", errors="replace")
    if "login" in page_text.lower() and "password" in page_text.lower():
        print("S-006: STOP - the source page asks for a login")
        return 2
    license_mentioned = "CC BY 4.0" in page_text or "Creative Commons" in page_text
    md5_text = snapshot(S.OPENSLR_BASE + S.MD5_NAME, S.MD5_NAME, meta).decode("utf-8")
    card = snapshot(S.MODEL_CARD_URL, S.MODEL_CARD_NAME, meta).decode("utf-8")
    published = S.parse_published_wer(card)
    (S.LICENSE_DIR / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

    archive = S.DOWNLOAD_DIR / S.ARCHIVE_NAME
    if not archive.exists() or not S.verify_md5(archive, md5_text)["match"]:
        print("downloading", S.OPENSLR_BASE + S.ARCHIVE_NAME, flush=True)
        download_file(S.OPENSLR_BASE + S.ARCHIVE_NAME, archive)
    check = S.verify_md5(archive, md5_text)
    print("md5", check, flush=True)
    if not check["match"]:
        print("S-006: STOP - MD5 does not match md5sum.txt")
        return 2
    if not S.SUBSET_DIR.exists():
        safe_extract(archive, S.DATA_ROOT)
    items = S.read_transcripts(S.SUBSET_DIR)
    counted = count_corpus(items)
    record = {"session": S.SESSION, "source_page": S.OPENSLR_PAGE, "archive_url": S.OPENSLR_BASE + S.ARCHIVE_NAME,
              "md5sum_url": S.OPENSLR_BASE + S.MD5_NAME, "license": "CC BY 4.0", "license_text_on_page": license_mentioned,
              "md5_expected": check["expected"], "md5_actual": check["actual"], "md5_match": check["match"],
              "archive_bytes": archive.stat().st_size, "local_dir": str(S.SUBSET_DIR), **counted,
              "model_card_url": S.MODEL_CARD_URL, "published_wer_percent_librispeech_clean": published,
              "downloaded_at": C.now_iso(), "date": datetime.date.today().isoformat()}
    S.DATA_JSON.write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(record, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
