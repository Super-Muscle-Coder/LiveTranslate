# ===WCA-CHECKPOINT-START===
# workflow: packaging
# clause: clause_b_engine
# component: cross_cutting
# last_updated_by: coding-agent@2026-11-20#C003
# last_updated_at: 2026-11-20T12:00:00+07:00
#
# EXPERIENCES: []
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE: []
#
# NOTES:
#   - content: >
#       Logic thuần của build_installer.py (P-002), tách ra để unittest: (1) quét thư mục gói --packs-dir, đọc manifest.json trong từng
#       zip, kiểm bộ gói đủ (một vad, asr phủ mọi ngôn ngữ trong các ngôn ngữ bắt buộc đọc từ pack_set.toml; mt phủ mọi cặp, trực tiếp hoặc qua
#       tiếng Anh một lần) và tính SHA-256/cỡ giải nén, KHÔNG đoán tên gói;
#       (2) sinh generated.inc cho Inno (ISPP) và tính dung lượng cần; (3) sinh THIRD_PARTY_NOTICES từ dữ liệu có cấu trúc (không đoán,
#       mục không tra được ghi "không tra được"); (4) quy tắc chế độ phát hành. Chỉ thư viện chuẩn, không mạng, không chạy tiến trình.
#       Bản 4.0.x kèm bảy gói (vad-silero, asr vi/en/ru, mt envit5, mt opus en-ru và ru-en); gói vad là bắt buộc vì engine cần để chạy.
#     written_at: 2026-10-31
# ===WCA-CHECKPOINT-END===
"""Logic thuần của script dựng bộ cài."""
from __future__ import annotations

import hashlib
import json
import re
import tomllib
import zipfile
from pathlib import Path

NOT_FOUND = "not found"
# Ranh giới nội dung bộ cài (R5-019): bản 4.0.0 kèm gói cho ba ngôn ngữ này; ru đã chủ dự án chốt kèm sẵn ngày 18/11/2026 (v4 nhóm B).
PACK_SET_CONFIG = Path(__file__).resolve().parent / "pack_set.toml"


def load_pack_set_config(path: Path = PACK_SET_CONFIG) -> dict:
    """Đọc pack_set.toml (ngôn ngữ bắt buộc, ngôn ngữ trung gian, loại gói tùy chọn). Thiếu khóa -> PackSetError, không có giá trị mặc định ngầm."""
    try:
        cfg = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as e:
        raise PackSetError(f"cannot read pack set config {path}: {e}") from e
    for key in ("required_languages", "pivot_language", "optional_kinds"):
        if key not in cfg:
            raise PackSetError(f"{path.name}: missing '{key}'")
    if not cfg["required_languages"] or cfg["pivot_language"] not in cfg["required_languages"]:
        raise PackSetError(f"{path.name}: required_languages must be non-empty and contain pivot_language")
    return {"required_languages": tuple(cfg["required_languages"]), "pivot_language": str(cfg["pivot_language"]),
            "optional_kinds": tuple(cfg["optional_kinds"])}
MANIFEST_NAME = "manifest.json"
PACK_FILE_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*\.zip$")
MB = 1024 * 1024
APP_HEADROOM_MB = 300  # chỗ cho nhật ký, hồ sơ máy, WebView2 (dữ liệu trình duyệt nhúng) và sai số làm tròn


class PackSetError(Exception):
    """Thư mục gói không dùng được (thiếu, hỏng, SHA-256 lệch)."""


class ReleaseError(Exception):
    """Bộ cài chính thức bị từ chối (cây bẩn, --from-head...)."""


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ── 1. gói ──────────────────────────────────────────────────────────────────
def read_pack_zip(path: Path) -> dict:
    """Đọc manifest.json trong zip gói: trả bản ghi mô tả. Lỗi cấu trúc -> PackSetError (không đoán)."""
    try:
        with zipfile.ZipFile(path) as z:
            roots = {n.split("/", 1)[0] for n in z.namelist() if n and not n.startswith("/")}
            if len(roots) != 1:
                raise PackSetError(f"{path.name}: expected one top-level folder, found {sorted(roots)[:5]}")
            root = next(iter(roots))
            try:
                raw = z.read(f"{root}/{MANIFEST_NAME}")
            except KeyError:
                raise PackSetError(f"{path.name}: {root}/{MANIFEST_NAME} missing") from None
            manifest = json.loads(raw.decode("utf-8-sig"))
            license_text = None
            lic = manifest.get("license", {})
            lic_file = lic.get("license_text_file") if isinstance(lic, dict) else None
            if lic_file:
                try:
                    license_text = z.read(f"{root}/{lic_file}").decode("utf-8-sig", errors="replace")
                except KeyError:
                    license_text = None
    except (zipfile.BadZipFile, OSError, ValueError) as e:
        raise PackSetError(f"{path.name}: unreadable pack zip ({e})") from e
    for key in ("pack_id", "version", "kind", "files"):
        if key not in manifest:
            raise PackSetError(f"{path.name}: manifest has no '{key}'")
    if root != f"{manifest['pack_id']}-{manifest['version']}":
        raise PackSetError(f"{path.name}: folder '{root}' does not match manifest pack_id-version")
    if path.name != f"{root}.zip":
        raise PackSetError(f"{path.name}: file name does not match '{root}.zip'")
    return {
        "file": path.name, "pack_id": manifest["pack_id"], "version": manifest["version"], "kind": manifest["kind"],
        "languages": list(manifest.get("languages", [])),
        "directions": [(d["source_lang"], d["target_lang"]) for d in manifest.get("directions", [])],
        "license": manifest.get("license", {}), "license_text": license_text,
        "unpacked_bytes": sum(int(f["size_bytes"]) for f in manifest["files"]),
        "zip_bytes": path.stat().st_size,
    }


def check_pack_coverage(records: list[dict], config: dict | None = None) -> list[str]:
    """Danh sách điều thiếu (rỗng = đủ): một vad, asr phủ mọi ngôn ngữ bắt buộc của pack_set.toml, mọi cặp nguồn/đích tới được trực tiếp hoặc
    qua ngôn ngữ trung gian một lần. Gói loại tùy chọn (punct) không bắt buộc; nếu có thì phải khai ít nhất một ngôn ngữ và chỉ khai ngôn ngữ có asr."""
    cfg = config or load_pack_set_config()
    required, pivot = cfg["required_languages"], cfg["pivot_language"]
    problems: list[str] = []
    if not any(r["kind"] == "vad" for r in records):
        problems.append("no 'vad' pack")
    asr_langs = {lang for r in records if r["kind"] == "asr" for lang in r["languages"]}
    for lang in required:
        if lang not in asr_langs:
            problems.append(f"no 'asr' pack for language '{lang}'")
    directions = {d for r in records if r["kind"] == "mt" for d in r["directions"]}
    for a in required:
        for b in required:
            if a == b or (a, b) in directions:
                continue
            if (a, pivot) in directions and (pivot, b) in directions:
                continue  # đi qua tiếng Anh một lần
            problems.append(f"no 'mt' route for direction {a}->{b} (direct or through '{pivot}')")
    for r in records:
        if r["kind"] in cfg["optional_kinds"]:
            if not r["languages"]:
                problems.append(f"{r['file']}: optional '{r['kind']}' pack declares no language")
            uncovered = [lang for lang in r["languages"] if lang not in asr_langs]
            if uncovered:
                problems.append(f"{r['file']}: optional '{r['kind']}' pack declares {uncovered} but no 'asr' pack covers them")
    seen: dict[str, str] = {}
    for r in records:
        if r["pack_id"] in seen:
            problems.append(f"pack_id '{r['pack_id']}' appears in {seen[r['pack_id']]} and {r['file']}")
        seen[r["pack_id"]] = r["file"]
    return problems


def scan_packs_dir(packs_dir: Path, config: dict | None = None) -> list[dict]:
    """Quét *.zip trong packs_dir, đọc manifest từng zip, kiểm bộ đủ, thêm SHA-256. Thiếu hoặc hỏng -> PackSetError."""
    if not packs_dir.is_dir():
        raise PackSetError(f"packs dir not found: {packs_dir}")
    files = sorted(p for p in packs_dir.iterdir() if p.is_file() and p.suffix.lower() == ".zip")
    if not files:
        raise PackSetError(f"no *.zip packs in {packs_dir}")
    records = []
    for p in files:
        if not PACK_FILE_RE.match(p.name):
            raise PackSetError(f"unexpected pack file name: {p.name}")
        records.append(read_pack_zip(p))
    problems = check_pack_coverage(records, config)
    if problems:
        raise PackSetError("pack set incomplete: " + "; ".join(problems))
    for r in records:
        r["sha256"] = sha256_file(packs_dir / r["file"])
    return records


def compare_pack_hashes(records: list[dict], previous: list[dict]) -> list[str]:
    """Cùng tên gói (file) nhưng SHA-256 khác giữa hai lần dựng -> danh sách lệch (dừng, không đoán)."""
    before = {r["file"]: r["sha256"] for r in previous}
    return [f"{r['file']}: {before[r['file']][:12]} -> {r['sha256'][:12]}" for r in records if r["file"] in before and before[r["file"]] != r["sha256"]]


def previous_pack_hashes(index_records: list[dict]) -> list[dict]:
    """Bản ghi gói của lần dựng bộ cài liền trước trong index.jsonl (rỗng nếu chưa có)."""
    for rec in reversed(index_records):
        if rec.get("kind") == "installer" and isinstance(rec.get("packs"), list):
            return rec["packs"]
    return []


# ── 2. generated.inc ────────────────────────────────────────────────────────
def space_needed_mb(app_bytes: int, packs: list[dict]) -> dict[str, int]:
    """MB cần trên từng vị trí: app (ổ cài), temp (zip gói giải ra {tmp}), data (gói đã nạp + dự phòng)."""
    to_mb = lambda b: -(-int(b) // MB)  # noqa: E731 - làm tròn lên
    return {
        "app": to_mb(app_bytes) + 50,
        "temp": to_mb(sum(p["zip_bytes"] for p in packs)) + 50,
        "data": to_mb(sum(p["unpacked_bytes"] for p in packs)) + APP_HEADROOM_MB,
    }


# Mã ngôn ngữ -> tên tiếng Anh cho câu chào của trình cài (P-014, D21). Mã không có ở đây làm dừng dựng, không đoán tên.
LANGUAGE_NAMES = {"vi": "Vietnamese", "en": "English", "ru": "Russian", "de": "German"}


def welcome_languages(packs: list[dict], config: dict | None = None) -> str:
    """Danh sách ngôn ngữ nhận dạng của bộ gói, tên tiếng Anh, 'A, B and C'; thứ tự theo required_languages của pack_set.toml, rồi các mã còn lại.
    Mã lạ -> PackSetError (dừng dựng). Không có gói asr nào -> PackSetError."""
    cfg = config or load_pack_set_config()
    present = {lang for p in packs if p.get("kind") == "asr" for lang in p.get("languages", [])}
    if not present:
        raise PackSetError("no 'asr' pack declares a language: cannot write the installer welcome text")
    unknown = sorted(lang for lang in present if lang not in LANGUAGE_NAMES)
    if unknown:
        raise PackSetError(f"language code(s) {unknown} have no English name in installer_logic.LANGUAGE_NAMES: add them there")
    ordered = [lang for lang in cfg["required_languages"] if lang in present] + sorted(present - set(cfg["required_languages"]))
    names = [LANGUAGE_NAMES[lang] for lang in ordered]
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def _q(value: str) -> str:
    """Chuỗi ISPP/Inno trong ngoặc kép: gấp đôi dấu nháy kép."""
    return '"' + value.replace('"', '""') + '"'


def render_generated_inc(*, app_version: str, source_dir: str, packs_dir: str, out_dir: str, out_name: str, packs: list[dict],
                         need: dict[str, int], build_stamp: str, webview2_bootstrapper: str | None, welcome_languages: str) -> str:
    """Nội dung generated.inc: toàn bộ giá trị biến đổi đưa vào .iss. Đường dẫn đưa vào [Files] không chứa dấu nháy kép."""
    for value in (source_dir, packs_dir, out_dir):
        if '"' in value:
            raise ValueError(f"path with a double quote cannot go to the .iss: {value}")
    lines = [
        "; generated by packaging/build_installer.py - do not edit",
        f"#define AppVersion {_q(app_version)}",
        f"#define SourceDir {_q(source_dir)}",
        f"#define OutDir {_q(out_dir)}",
        f"#define OutName {_q(out_name)}",
        f"#define BuildStamp {_q(build_stamp)}",
        f"#define WelcomeLanguages {_q(welcome_languages)}",
        f"#define NeedAppMB {need['app']}",
        f"#define NeedTempMB {need['temp']}",
        f"#define NeedDataMB {need['data']}",
        f"#define PackList {_q('|'.join(p['file'] + ';' + p['pack_id'] + ';' + p['version'] for p in packs))}",
        f"#define WebView2Bootstrapper {_q(webview2_bootstrapper or '')}",
        "",
        "[Files]",
    ]
    for p in packs:
        lines.append(f'Source: "{packs_dir}\\{p["file"]}"; DestDir: "{{tmp}}\\packs"; Flags: deleteafterinstall nocompression')
    if webview2_bootstrapper:
        lines.append(f'Source: "{webview2_bootstrapper}"; DestDir: "{{tmp}}"; DestName: "MicrosoftEdgeWebview2Setup.exe"; Flags: deleteafterinstall')
    return "\n".join(lines) + "\n"


# ── 3. THIRD_PARTY_NOTICES ──────────────────────────────────────────────────
def _license_label(entry: dict) -> str:
    return entry.get("license_expression") or entry.get("license") or NOT_FOUND


def render_notices(*, app_name: str, app_version: str, pip_packages: list[dict], node_packages: list[dict], packs: list[dict],
                   components: list[dict], unresolved: list[str]) -> str:
    """Tạo THIRD_PARTY_NOTICES. Mọi dòng đến từ dữ liệu truyền vào; thiếu giấy phép -> 'không tra được' và vào `unresolved`."""
    out: list[str] = []
    w = out.append
    w(f"{app_name} {app_version} - THIRD_PARTY_NOTICES")
    w("=" * 78)
    w("Live Translate runs entirely on your computer: no audio or text is sent anywhere. This file lists the third-party components shipped with this install,")
    w("taken from installed metadata and from the pack manifests; anything that could not be determined is marked 'not found'.")
    w("")
    w("1. LANGUAGE PACKS AND MODELS (shipped with the installer; licenses quoted verbatim from each pack manifest)")
    w("-" * 78)
    for p in packs:
        lic = p.get("license") or {}
        w(f"* {p['pack_id']} {p['version']} (kind: {p['kind']})")
        for label, key in (("License", "name"), ("Attribution", "attribution_text"), ("Source", "upstream_url"), ("Source archive", "upstream_revision")):
            value = lic.get(key)
            if not value:
                value = NOT_FOUND
                unresolved.append(f"pack {p['pack_id']}: license.{key}")
            w(f"    {label}: {value}")
        if p.get("license_text"):
            w("    License text (verbatim from the pack):")
            for line in p["license_text"].splitlines():
                w(f"      | {line}")
        else:
            w(f"    License text: {NOT_FOUND}")
            unresolved.append(f"pack {p['pack_id']}: license text file")
        w("")
    w("2. RUNTIME COMPONENTS")
    w("-" * 78)
    for c in components:
        w(f"* {c['name']} {c.get('version') or ''}".rstrip())
        w(f"    License: {c.get('license') or NOT_FOUND}")
        if c.get("note"):
            w(f"    Note: {c['note']}")
        if not c.get("license"):
            unresolved.append(f"component {c['name']}: license")
    w("")
    w("3. PYTHON LIBRARIES (metadata installed in the build environment; only engine/requirements.txt packages and their dependencies)")
    w("-" * 78)
    for pkg in pip_packages:
        label = _license_label(pkg)
        if label == NOT_FOUND:
            unresolved.append(f"pip {pkg['name']}: license")
        w(f"* {pkg['name']} {pkg['version']}")
        w(f"    License: {label}")
        w(f"    Home page: {pkg.get('home_page') or NOT_FOUND}")
        for text_name, text in pkg.get("license_files", []):
            w(f"    License file {text_name}:")
            for line in text.splitlines():
                w(f"      | {line}")
        if not pkg.get("license_files"):
            w("    License file: not present in the installed metadata")
    w("")
    w("4. USER INTERFACE LIBRARIES (JavaScript, compiled into ui/dist; runtime dependencies only, no build tools)")
    w("-" * 78)
    for pkg in node_packages:
        label = pkg.get("license") or NOT_FOUND
        if label == NOT_FOUND:
            unresolved.append(f"npm {pkg['name']}: license")
        w(f"* {pkg['name']} {pkg.get('version') or NOT_FOUND}")
        w(f"    License: {label}")
        if pkg.get("homepage"):
            w(f"    Home page: {pkg['homepage']}")
    w("")
    return "\n".join(out) + "\n"


def runtime_components(*, python_version: str, pyinstaller_version: str, vc_dlls: list[dict], inno_version: str | None) -> list[dict]:
    """Thành phần không có trong pip: nêu giấy phép chỉ khi nguồn là thông tin công khai đã biết chắc, ngược lại để trống (-> không tra được)."""
    vc = ", ".join(sorted({f"{r['name']} {r.get('file_version') or ''}".strip() for r in vc_dlls})) or NOT_FOUND
    return [
        {"name": "Python (CPython)", "version": python_version, "license": "Python Software Foundation License (PSF-2.0)",
         "note": "The Python build used; its standard library ships with this install."},
        {"name": "PyInstaller (bootloader)", "version": pyinstaller_version, "license": "GPL-2.0-or-later with the bootloader exception (allows bundling any software)",
         "note": "Per the official PyInstaller page; the bootloader is part of LiveTranslate.exe and engine.exe."},
        {"name": "Microsoft Visual C++ Runtime", "version": vc, "license": "Microsoft Software License Terms (redistributable files)",
         "note": "DLLs from System32 and the Python build folder, signed by Microsoft (see BUILD_INFO)."},
        {"name": "Microsoft Edge WebView2 Runtime", "version": None, "license": "Microsoft Software License Terms",
         "note": "Not included in the install: uses the Windows component; if missing, the installer runs the Evergreen Bootstrapper provided by Microsoft."},
    ]


# ── 4. chế độ phát hành ─────────────────────────────────────────────────────
def check_release(*, release: bool, dirty_tree: bool, source_mode: str) -> None:
    """--release: chỉ dựng từ cây git sạch, từ cây làm việc (không --from-head). Vi phạm -> ReleaseError."""
    if not release:
        return
    if dirty_tree:
        raise ReleaseError("--release needs a clean git tree (dirty_tree is true); commit or stash first")
    if source_mode != "worktree":
        raise ReleaseError(f"--release needs source_mode 'worktree', got '{source_mode}' (no --from-head)")


def parse_iscc_version(help_text: str) -> tuple[str | None, str | None]:
    """Dòng đầu của `ISCC.exe /?` ('Inno Setup 7 Command-Line Compiler') -> (phiên bản, dòng đầu nguyên văn). Không nhận ra -> (None, dòng đầu)."""
    first = next((ln.strip() for ln in help_text.splitlines() if ln.strip()), None)
    m = re.match(r"^Inno Setup\s+(\d+(?:\.\d+)*)\b", first or "")
    return (m.group(1) if m else None), first


def pick_iscc_version(file_version: str | None, help_version: str | None) -> str | None:
    """File version của ISCC.exe hay là '0.0.0.0' (không có tài nguyên phiên bản) -> bỏ; khi đó dùng phiên bản ở dòng đầu /?."""
    if file_version and file_version.strip() and not re.fullmatch(r"0(\.0)*", file_version.strip().split()[0]):
        return file_version.strip()
    return help_version


def installer_name(git_head: str, dirty: bool, date: str, existing: set[str]) -> str:
    """LiveTranslate-Setup-<sha7>[-dirty]-<ngày>.exe; không bao giờ ghi đè tên đã có."""
    base = f"LiveTranslate-Setup-{git_head[:7]}{'-dirty' if dirty else ''}-{date}"
    name, n = f"{base}.exe", 1
    while name in existing:
        n += 1
        name = f"{base}-{n}.exe"
    return name
