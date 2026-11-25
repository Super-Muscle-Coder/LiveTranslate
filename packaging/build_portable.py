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
#       Script dựng bản chạy di động (P-001a Việc 3, làm chắc ở P-001b). Chạy bằng Python hệ thống 3.11, chỉ thư viện chuẩn. Tám bước:
#       nguồn từ git ls-files, venv dựng sạch (pip của Python hệ thống, quy ước 16), ui\dist (tự npm ci/npm run build khi cũ), PyInstaller
#       onedir với PATH tối thiểu, sau dựng, nguồn DLL VC++ (đọc COLLECT-00.toc; nguồn ngoài System32/Python dựng thì dừng), kiểm sạch, zip.
#       Logic thuần (an toàn --out, hàm xóa duy nhất, index.jsonl, phân tích .toc) ở build_guard.py có unittest (packaging\tests).
#       engine\calibration\*.wav bị .gitignore nên được chép từ cây làm việc (bắt buộc có). Không git add/commit.
#       build_installer.py dùng lại các bước step_* của tệp này; step_ui dùng lại ui/dist theo mtime (xem packaging-PROB-001 ở
#       build_installer.py).
#     written_at: 2026-10-31
# ===WCA-CHECKPOINT-END===
"""Dựng bản chạy di động của engine.

    py -3.11 packaging\\build_portable.py [--out E:\\LiveTranslate_build\\p001b] [--clean | --dry-run-clean]

--out        Thư mục đầu ra, phải nằm ngoài kho. Lần đầu phải rỗng hoặc chưa có; script ghi tệp đánh dấu `.lt_build_root`.
             Bị từ chối (không xóa gì) nếu là gốc ổ đĩa, thư mục người dùng hoặc cha của nó, kho, cha/bên trong kho, chứa `.git`,
             hoặc đã có tệp mà không có tệp đánh dấu hợp lệ.
--clean      Xóa CHỈ các thư mục con script biết (venv, work, dist, src, run, portaudio_backup) rồi dựng lại.
             Không đụng zip, `index.jsonl`, `*.BUILD_INFO.json`, `*.manifest.json`, `*.diff.json`.
--from-head  Lấy engine/ (và requirements.txt) từ commit HEAD thay vì cây làm việc. Dùng khi cây làm việc đang được sửa dở.
--dry-run-clean  In những gì --clean sẽ xóa rồi thoát (không xóa, không dựng).

Đầu ra trong --out (mỗi lần dựng một zip mới, không bao giờ ghi đè zip cũ):
  LiveTranslate-portable-<sha7>[-dirty]-<YYYYMMDD-HHMMSS>.zip
  <zip>.BUILD_INFO.json   bản BUILD_INFO của zip đó (trong zip vẫn có BUILD_INFO.json)
  <zip>.manifest.json     đường dẫn -> cỡ của dist\\engine; <zip>.diff.json: khác biệt so với lần dựng liền trước
  index.jsonl             MỖI LẦN DỰNG MỘT DÒNG JSON, chỉ thêm, không sửa: zip, zip_sha256, git_head, dirty_tree, built_at (đồng hồ
                          hệ thống), pyinstaller, manifest. Tìm "zip này dựng từ commit nào": lọc dòng theo `zip` hoặc `zip_sha256`.
  BUILD_INFO.json         bản sao BUILD_INFO của lần dựng mới nhất

BUILD_INFO ghi thêm: nguồn + SHA-256 + phiên bản + chữ ký của từng DLL VC++ (`vc_dll_sources`), phiên bản node/npm, SHA-256 của
ui\\dist\\index.html và của cả cây ui\\dist. PyInstaller chạy với PATH tối thiểu (System32, SystemRoot, Scripts của venv dựng).
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import hashlib
import io
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
import build_guard  # noqa: E402
import smoke_portable  # noqa: E402  (dùng lại web_session để kiểm /audio/devices sau khi xóa PortAudio)

DEFAULT_OUT = Path(r"E:\LiveTranslate_build\p001b")
PYINSTALLER_VERSION = "6.22.3"
EXCLUDED_PREFIXES = ("engine/tests/",)
EXCLUDED_FILES = ("engine/engine.pyproj", "engine/pytest.ini", "engine/requirements-dev.txt")
CALIBRATION_WAVS = ("cal_vi.wav", "cal_en.wav")
KIT_FILES = ("run_web.cmd", "import_packs.cmd", "README_TESTMACHINE.md")
PORTAUDIO_KEEP = ("libportaudio64bit.dll", "README.md")
FORBIDDEN = re.compile(r"(^|[^a-z0-9])(torch|faster_whisper|faster-whisper|whisper|nvidia|cuda|onnxruntime[-_]gpu)", re.I)
VC_DLLS = ("msvcp140.dll", "vcruntime140.dll", "vcruntime140_1.dll")
NODEPS_REQUIREMENTS = "requirements-nodeps.txt"  # cài sau requirements.txt, cờ --no-deps (quy ước 16)
UI_SOURCE_PATHS = ("src", "index.html", "package.json", "package-lock.json", "vite.config.ts", "tsconfig.json")
STEPS = 8
TOOLS: dict[str, str] = {}

POWERSHELL_VC_INFO = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$paths = [Console]::In.ReadToEnd() | ConvertFrom-Json
$rows = foreach ($p in $paths) {
  $i = Get-Item -LiteralPath $p
  $s = Get-AuthenticodeSignature -LiteralPath $p
  [pscustomobject]@{ path = $p; file_version = $i.VersionInfo.FileVersion; company = $i.VersionInfo.CompanyName;
                     signature = [string]$s.Status; signer = $s.SignerCertificate.Subject }
}
ConvertTo-Json -InputObject @($rows) -Compress
"""


def step(n: int, text: str) -> None:
    print(f"[{n}/{STEPS}] {text}", flush=True)


def die(text: str) -> None:
    print(f"STOP: {text}", file=sys.stderr, flush=True)
    sys.exit(1)


def resolve_tools() -> None:
    """Đường dẫn tuyệt đối của py/git/node/npm, lấy TRƯỚC khi bất kỳ lệnh nào chạy với PATH thu hẹp."""
    for name, candidates in (("py", ("py",)), ("git", ("git",)), ("node", ("node",)), ("npm", ("npm.cmd", "npm"))):
        found = next((p for p in (shutil.which(c) for c in candidates) if p), None)
        if not found:
            hint = " Install Node.js LTS (https://nodejs.org) and reopen the terminal." if name in ("node", "npm") else ""
            die(f"'{name}' not found on PATH.{hint}")
        TOOLS[name] = str(Path(found).resolve())


def run(cmd: list[str], cwd: Path | None = None, env: dict | None = None, what: str = "", input_text: str | None = None) -> str:
    r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", input=input_text)
    if r.returncode != 0:
        die(f"{what or cmd[0]} failed (exit {r.returncode})\n{r.stdout[-2000:]}\n{r.stderr[-3000:]}")
    return r.stdout


def git(*args: str) -> str:
    return run([TOOLS["git"], *args], cwd=REPO, what="git " + args[0])


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def tree_manifest(root: Path) -> dict[str, int]:
    return {p.relative_to(root).as_posix(): p.stat().st_size for p in sorted(root.rglob("*")) if p.is_file()}


def minimal_env(venv_scripts: Path) -> dict[str, str]:
    """Môi trường cho PyInstaller: PATH chỉ gồm System32, SystemRoot, Scripts của venv dựng (F5)."""
    root = os.environ.get("SystemRoot") or r"C:\Windows"
    env = {k: v for k, v in os.environ.items() if k.upper() not in ("PATH", "PYTHONPATH", "PYTHONHOME")}
    env["PATH"] = os.pathsep.join([str(Path(root) / "System32"), root, str(venv_scripts)])
    return env


# ── 1. nguồn ────────────────────────────────────────────────────────────────
def is_excluded(rel: str) -> bool:
    return rel.startswith(EXCLUDED_PREFIXES) or rel in EXCLUDED_FILES


def stage_from_head(src: Path) -> int:
    """Chép engine/ đúng như commit HEAD (git archive), không phụ thuộc cây làm việc (làn khác có thể đang sửa dở)."""
    r = subprocess.run([TOOLS["git"], "archive", "--format=tar", "HEAD", "--", "engine"], cwd=REPO, capture_output=True)
    if r.returncode != 0:
        die(f"git archive failed: {r.stderr.decode('utf-8', 'replace')[-1000:]}")
    count = 0
    with tarfile.open(fileobj=io.BytesIO(r.stdout)) as tar:
        for m in tar.getmembers():
            if not m.isfile() or is_excluded(m.name):
                continue
            dest = src / m.name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(tar.extractfile(m).read())  # type: ignore[union-attr]
            count += 1
    return count


def calibration_names(engine_src: Path) -> list[str]:
    """Tên các đoạn mẫu hiệu chuẩn, đọc từ configs.toml của translate_live (quy ước 5: không viết cứng ở đây). Rơi về mặc định cũ khi thiếu."""
    import tomllib

    toml = engine_src / "workflows" / "translate_live" / "configs.toml"
    try:
        clips = tomllib.loads(toml.read_text(encoding="utf-8")).get("calibration_clips", [])
        names = [c["file"] for c in clips]
    except (OSError, ValueError, KeyError):
        names = []
    return names or list(CALIBRATION_WAVS)


def step_source(out: Path, from_head: bool, calibration_dir: Path | None = None) -> dict:
    step(1, f"source: engine/ from {'git HEAD (git archive)' if from_head else 'git ls-files (working-tree content)'}")
    src = out / "src"
    build_guard.safe_remove(src, out)
    untracked_relevant: list[str] = []
    if from_head:
        count = stage_from_head(src)
        # engine/ đến từ HEAD; packaging/ và ui/ vẫn lấy từ cây làm việc nên chúng quyết định cờ bẩn
        dirty = bool(git("status", "--porcelain", "--", "packaging", "ui").strip())
    else:
        tracked = [x for x in git("ls-files", "-z", "--", "engine").split("\0") if x]
        untracked = [x for x in git("ls-files", "-z", "--others", "--exclude-standard", "--", "engine").split("\0") if x]
        untracked_relevant = [x for x in untracked if not is_excluded(x)]
        if untracked_relevant:
            print("WARNING: untracked files in engine/ are NOT in the build (not git-added by this script):", flush=True)
            for x in untracked_relevant:
                print(f"  ? {x}", flush=True)
        dirty = bool(git("status", "--porcelain", "--", "engine", "packaging", "ui").strip())
        count = 0
        for rel in tracked:
            if is_excluded(rel):
                continue
            source_file = REPO / rel
            if not source_file.is_file():
                print(f"WARNING: tracked but missing on disk: {rel}", flush=True)
                continue
            dest = src / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source_file, dest)
            count += 1
    calib = src / "engine" / "calibration"
    calib.mkdir(parents=True, exist_ok=True)
    clip_names = calibration_names(src / "engine")
    clip_dir = calibration_dir or (REPO / "engine" / "calibration")
    clip_hashes: dict[str, str] = {}
    for name in clip_names:
        wav = clip_dir / name
        if not wav.is_file():
            die(f"missing {wav} (not in git by design; needed by the machine assessment)")
        shutil.copy2(wav, calib / name)
        clip_hashes[name] = sha256(wav)
    print(f"      {count} files staged (+{len(clip_names)} calibration wavs from {clip_dir}); dirty_tree={dirty}", flush=True)
    return {"git_head": git("rev-parse", "HEAD").strip(), "dirty_tree": dirty, "untracked_in_engine": untracked_relevant, "source_files": count,
            "source_mode": "head" if from_head else "worktree", "calibration_dir": str(clip_dir), "calibration_sha256": clip_hashes}


# ── 2. venv dựng ───────────────────────────────────────────────────────────
def step_venv(out: Path) -> Path:
    step(2, "build venv + pip install (system pip -> venv, no --trusted-host)")
    venv = out / "venv"
    py = venv / "Scripts" / "python.exe"
    if not py.is_file():
        run([TOOLS["py"], "-3.11", "-m", "venv", str(venv)], what="venv create")
    run([TOOLS["py"], "-3.11", "-m", "pip", "--python", str(py), "install", "-r", str(out / "src" / "engine" / "requirements.txt"),
         "-r", str(HERE / "requirements-build.txt")], what="pip install")
    nodeps = out / "src" / "engine" / NODEPS_REQUIREMENTS
    if not nodeps.is_file():
        die(f"{nodeps} missing: the engine needs it (CLAUDE.md convention 16); not in the staged source")
    run([TOOLS["py"], "-3.11", "-m", "pip", "--python", str(py), "install", "--no-deps", "-r", str(nodeps)], what="pip install --no-deps")
    return py


# ── 3. giao diện ───────────────────────────────────────────────────────────
def newest_mtime(paths: list[Path]) -> float:
    best = 0.0
    for p in paths:
        if p.is_dir():
            files = [f for f in p.rglob("*") if f.is_file()]
            best = max([best] + [f.stat().st_mtime for f in files])
        elif p.is_file():
            best = max(best, p.stat().st_mtime)
    return best


def dist_fingerprint(dist: Path) -> dict:
    files = sorted(p for p in dist.rglob("*") if p.is_file())
    tree = hashlib.sha256()
    total = 0
    for p in files:
        total += p.stat().st_size
        tree.update(f"{p.relative_to(dist).as_posix()}\0{sha256(p)}\n".encode("utf-8"))
    return {"ui_dist_index_sha256": sha256(dist / "index.html"), "ui_dist_files": len(files), "ui_dist_bytes": total,
            "ui_dist_tree_sha256": tree.hexdigest()}


def plan_ui_build(*, release: bool, dist_is_fresh: bool, node_modules_match: bool) -> list[str]:
    """Các lệnh npm cần chạy. --release: LUÔN `npm ci` rồi `npm run build`, bất kể ui/dist trông mới hay node_modules khớp khóa
    (P-007: bản phát hành mang giao diện cũ). Không phát hành: giữ cách cũ (dựng khi thiếu/cũ hơn nguồn, ci khi node_modules lệch khóa)."""
    if release:
        return ["npm ci", "npm run build"]
    if dist_is_fresh:
        return []
    return ["npm run build"] if node_modules_match else ["npm ci", "npm run build"]


def step_ui(release: bool = False) -> dict:
    step(3, "ui: ui/dist (--release: always npm ci + npm run build; otherwise build only when dist is missing or older than the sources)")
    ui = REPO / "ui"
    dist_index = ui / "dist" / "index.html"
    node = run([TOOLS["node"], "--version"], what="node --version").strip()
    npm = run([TOOLS["npm"], "--version"], cwd=ui, what="npm --version").strip()
    before = git("status", "--porcelain", "--", "ui")
    sources = newest_mtime([ui / s for s in UI_SOURCE_PATHS])
    fresh = dist_index.is_file() and dist_index.stat().st_mtime >= sources
    matches, why = build_guard.node_modules_matches_lock(ui)
    commands = plan_ui_build(release=release, dist_is_fresh=fresh, node_modules_match=matches)
    started = time.time()
    for c in commands:
        run([TOOLS["npm"], *c.split()[1:]], cwd=ui, what=c)
    if "npm run build" in commands and dist_index.is_file() and dist_index.stat().st_mtime < started - 2:
        die("npm run build finished but ui/dist/index.html was not rewritten")
    how = (" + ".join(commands) + (f" (release: forced; node_modules {why})" if release else f" ({why})")) if commands else "reused existing ui/dist (newer than sources)"
    after = git("status", "--porcelain", "--", "ui")
    if after != before:
        die(f"the ui build changed git-tracked files in ui/:\n{after}")
    if not dist_index.is_file():
        die("ui/dist/index.html missing after build")
    info = {"ui_dist": how, "node": node, "npm": npm, "ui_source_commit": git("log", "-1", "--format=%H", "--", "ui").strip(),
            "ui_release_rebuild": bool(release), **dist_fingerprint(ui / "dist")}
    print(f"      {how}; node {node}, npm {npm}; ui/dist {info['ui_dist_files']} files, tree sha256 {info['ui_dist_tree_sha256'][:16]}", flush=True)
    return info


# ── 4. PyInstaller ──────────────────────────────────────────────────────────
def step_pyinstaller(out: Path, py: Path) -> dict:
    step(4, f"PyInstaller {PYINSTALLER_VERSION} onedir from packaging/engine.spec (minimal PATH)")
    dist, work = out / "dist", out / "work"
    for d in (dist, work):
        build_guard.safe_remove(d, out)
    env = minimal_env(py.parent)
    env["LT_ENGINE_SRC"] = str(out / "src" / "engine")
    run([str(py), "-m", "PyInstaller", "--noconfirm", "--clean", "--distpath", str(dist), "--workpath", str(work), str(HERE / "engine.spec")],
        cwd=out, env=env, what="PyInstaller")
    if not (dist / "engine" / "engine.exe").is_file():
        die("PyInstaller finished but engine.exe is missing")
    return {"pyinstaller_path_env": env["PATH"]}


# ── 5. sau dựng ─────────────────────────────────────────────────────────────
def step_post(out: Path) -> dict:
    step(5, "post-build: ui/dist next to engine.exe, empty data/, portable kit, unused PortAudio files")
    eng = out / "dist" / "engine"
    shutil.copytree(REPO / "ui" / "dist", eng / "ui" / "dist")
    (eng / "data").mkdir()
    for name in KIT_FILES:
        shutil.copy2(HERE / "portable_kit" / name, eng / name)
    for name in ("run_web.cmd", "import_packs.cmd"):  # cmd cần CRLF để khối ngoặc/nhãn chạy đúng
        p = eng / name
        p.write_bytes(p.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
    pa_dir = eng / "_internal" / "_sounddevice_data" / "portaudio-binaries"
    removed: list[str] = []
    note = "PortAudio dir not found"
    if pa_dir.is_dir():
        backup = out / "portaudio_backup"
        build_guard.safe_remove(backup, out)
        backup.mkdir()
        candidates = [f for f in pa_dir.iterdir() if f.is_file() and f.name not in PORTAUDIO_KEEP]
        for f in candidates:
            shutil.move(str(f), backup / f.name)
        probe_root = out / "run" / "probe_data"
        build_guard.safe_remove(probe_root, out)
        status = smoke_portable.probe_audio_devices(eng / "engine.exe", probe_root)
        build_guard.safe_remove(probe_root, out)
        if status == 200:
            removed = sorted(f.name for f in candidates)
            note = f"removed {len(removed)} unused PortAudio files; GET /audio/devices still 200"
        else:
            for f in backup.iterdir():
                shutil.move(str(f), pa_dir / f.name)
            note = f"kept PortAudio files: GET /audio/devices returned {status} after removal"
        build_guard.safe_remove(backup, out)
    print(f"      {note}", flush=True)
    return {"portaudio_removed": removed, "portaudio_note": note}


# ── 6. nguồn DLL VC++ ───────────────────────────────────────────────────────
def powershell_file_info(paths: list[str]) -> dict[str, dict]:
    """Phiên bản tệp + nhà phát hành + chữ ký bằng PowerShell có sẵn của Windows; không đọc được thì trả {} (không phải lỗi dựng)."""
    exe = Path(os.environ.get("SystemRoot") or r"C:\Windows") / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    if not exe.is_file() or not paths:
        return {}
    r = subprocess.run([str(exe), "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", POWERSHELL_VC_INFO],
                       input=json.dumps(paths), capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        return {}
    try:
        return {row["path"]: row for row in json.loads(r.stdout)}
    except (ValueError, KeyError, TypeError):
        return {}


def step_vc_provenance(out: Path, py: Path) -> dict:
    step(6, "VC++ DLL provenance: COLLECT-00.toc -> source of every msvcp/vcruntime DLL (System32 or the build Python only)")
    eng = out / "dist" / "engine"
    toc = out / "work" / "engine" / "COLLECT-00.toc"
    if not toc.is_file():
        toc = next((out / "work").rglob("COLLECT-00.toc"), toc)
    if not toc.is_file():
        die("COLLECT-00.toc not found under work/ (cannot establish where the VC++ DLLs came from)")
    try:
        entries = build_guard.parse_collect_toc(toc.read_text(encoding="utf-8", errors="replace"))
    except ValueError as e:
        die(str(e))
    base = run([str(py), "-c", "import sys; print(sys.base_prefix)"], what="base_prefix").strip()
    allowed = build_guard.allowed_vc_dirs(os.environ.get("SystemRoot") or r"C:\Windows", base)
    vc_files = [p.relative_to(eng).as_posix() for p in eng.rglob("*") if p.is_file() and build_guard.is_vc_dll(p.name)]
    records, problems = build_guard.check_vc_provenance(vc_files, entries, allowed)
    missing = [d for d in VC_DLLS if d not in [Path(r["path"]).name.lower() for r in records]]
    if missing:
        problems.append(f"missing VC++ DLLs: {missing}")
    for r in records:
        if not r["source"] or not Path(r["source"]).is_file():
            continue
        r["source_sha256"] = sha256(Path(r["source"]))
        r["built_sha256"] = sha256(eng / r["path"])
        if r["source_sha256"] != r["built_sha256"]:
            problems.append(f"{r['path']}: bytes in the build differ from its source {r['source']}")
    if problems:
        die("VC++ DLL provenance check failed (no zip made):\n  " + "\n  ".join(problems)
            + f"\n  allowed folders: {[str(a) for a in allowed]}")
    meta = powershell_file_info([r["source"] for r in records])
    for r in records:
        m = meta.get(r["source"], {})
        r.update({"file_version": m.get("file_version"), "company": m.get("company"), "signature": m.get("signature"), "signer": m.get("signer")})
    replaced = None
    consistency = build_guard.check_vc_consistency(records)
    if consistency:
        records, replaced = unify_vc_dlls(eng, records, allowed, consistency)
    for r in records:
        print(f"      {r['path']}  <-  {r['source']}  v{r.get('file_version')}  {r.get('signature')}", flush=True)
    return {"vc_dll_sources": records, "vc_allowed_folders": [str(a) for a in allowed], "vc_unified": replaced}


def unify_vc_dlls(eng: Path, records: list[dict], allowed: list[Path], why: list[str]) -> tuple[list[dict], dict]:
    """PyInstaller lấy DLL VC++ lẫn thư mục/phiên bản: thay TOÀN BỘ bằng một bộ đầy đủ, cùng phiên bản, từ một thư mục được phép
    (phiên bản mới nhất). Không thư mục nào đủ bộ -> dừng, không tạo zip/bộ cài."""
    print("      VC++ DLLs are mixed (" + "; ".join(why) + ") -> looking for one complete set in the allowed folders", flush=True)
    needed = sorted({Path(r["path"]).name for r in records})
    wanted = [str(a / n) for a in allowed for n in needed if (a / n).is_file()]
    meta = powershell_file_info(wanted)
    candidates: dict[str, dict[str, str | None]] = {}
    for a in allowed:
        have = {n.lower(): meta[str(a / n)].get("file_version") for n in needed if str(a / n) in meta}
        if have:
            candidates[str(a)] = have
    folder = build_guard.choose_vc_folder(needed, candidates)
    if folder is None:
        die("no allowed folder has the complete VC++ DLL set " + str(needed) + " at one file version; no zip/installer made.\n  problems: "
            + "; ".join(why) + "\n  found: " + json.dumps(candidates, ensure_ascii=False))
    new_records = []
    for r in records:
        name = Path(r["path"]).name
        src = Path(folder) / name
        dest = eng / r["path"]
        shutil.copy2(src, dest)
        m = meta[str(src)]
        new_records.append({"name": r["name"], "path": r["path"], "source": str(src), "allowed": True, "source_sha256": sha256(src),
                            "built_sha256": sha256(dest), "file_version": m.get("file_version"), "company": m.get("company"),
                            "signature": m.get("signature"), "signer": m.get("signer"), "replaced_from": r["source"]})
    still = build_guard.check_vc_consistency(new_records)
    bad_sig = [r["path"] for r in new_records if r.get("signature") != "Valid"]
    if still or bad_sig:
        die("VC++ DLLs still not consistent after replacement: " + "; ".join(still) + (f"; signature not Valid: {bad_sig}" if bad_sig else ""))
    summary = {"reason": why, "folder": folder, "file_version": new_records[0]["file_version"],
               "files": [{"path": r["path"], "sha256": r["built_sha256"], "was": r["replaced_from"]} for r in new_records]}
    print(f"      unified: all VC++ DLLs now from {folder} v{summary['file_version']}", flush=True)
    return new_records, summary


# ── 7. kiểm sạch ────────────────────────────────────────────────────────────
REQUIRED_ENGINE_FILES = (
    # (nhãn, regex trên đường dẫn posix tương đối dưới dist\engine) — hai onnxruntime.dll cùng sống (bài học P-008)
    ("sherpa-onnx onnxruntime.dll", r"(^|/)sherpa_onnx/lib/onnxruntime\.dll$"),
    ("onnxruntime (pip) onnxruntime.dll", r"(^|/)onnxruntime/capi/onnxruntime\.dll$"),
    ("onnxruntime (pip) providers_shared", r"(^|/)onnxruntime/capi/onnxruntime_providers_shared\.dll$"),
    ("onnxruntime (pip) pybind11 state", r"(^|/)onnxruntime/capi/onnxruntime_pybind11_state\.pyd$"),
    ("tokenizers extension", r"(^|/)tokenizers/tokenizers[^/]*\.pyd$"),
)
UNWANTED_MODULES = re.compile(r"(^|[/.])huggingface_hub([/.]|$)", re.I)  # tokenizers cài --no-deps: huggingface_hub không được lọt vào


def engine_tree_problems(files: list[str], pyz_modules: list[str]) -> list[str]:
    """Phép kiểm sạch thuần trên danh sách tệp (đường dẫn posix tương đối) và module trong PYZ. Rỗng = sạch."""
    problems: list[str] = []
    bad = [f for f in files if FORBIDDEN.search(f)]
    if bad:
        problems.append(f"forbidden file names: {bad[:10]}")
    bad_pyz = [m for m in pyz_modules if FORBIDDEN.search(m)]
    if bad_pyz:
        problems.append(f"forbidden modules in PYZ: {bad_pyz[:10]}")
    unwanted = [f for f in files + pyz_modules if UNWANTED_MODULES.search(f)]
    if unwanted:
        problems.append(f"huggingface_hub present (tokenizers must be installed with --no-deps): {unwanted[:5]}")
    for label, pattern in REQUIRED_ENGINE_FILES:
        if not any(re.search(pattern, f) for f in files):
            problems.append(f"missing {label}")
    names = [f.rsplit("/", 1)[-1].lower() for f in files]
    onnx = names.count("onnxruntime.dll")
    if onnx != 2:
        problems.append(f"onnxruntime.dll count = {onnx} (expected 2: sherpa-onnx and pip onnxruntime)")
    vc_missing = [d for d in VC_DLLS if d not in names]
    if vc_missing:
        problems.append(f"missing VC++ DLLs: {vc_missing}")
    return problems


def step_clean_check(out: Path) -> dict:
    step(7, "clean check: no torch/whisper/nvidia/cuda/huggingface_hub; onnxruntime (pip) + sherpa-onnx DLLs and tokenizers present; VC++ DLLs present")
    eng = out / "dist" / "engine"
    files = [p.relative_to(eng).as_posix() for p in eng.rglob("*") if p.is_file()]
    pyz_toc = next((out / "work").rglob("PYZ-00.toc"), None)
    if pyz_toc is None:
        die("PYZ-00.toc not found under work/")
    pyz = [m.group(1) for m in re.finditer(r"\(\s*'([^']+)'\s*,", pyz_toc.read_text(encoding="utf-8", errors="replace"))]
    all_dirs = [p.relative_to(eng).as_posix() for p in eng.rglob("*") if p.is_dir()]
    problems = engine_tree_problems(files + all_dirs, pyz)
    if problems:
        die("clean check failed (no zip made):\n  " + "\n  ".join(problems))
    onnx = sum(1 for f in files if f.rsplit("/", 1)[-1].lower() == "onnxruntime.dll")
    print(f"      clean: 0 forbidden, onnxruntime.dll x{onnx} (sherpa + pip), tokenizers present, no huggingface_hub, VC++ DLLs x{len(VC_DLLS)}, PYZ modules scanned", flush=True)
    return {"forbidden_found": 0, "onnxruntime_dll_count": onnx, "tokenizers_present": True, "vc_dlls": list(VC_DLLS),
            "pyz_modules_scanned": len(pyz)}


# ── 8. zip ──────────────────────────────────────────────────────────────────
def unique_zip_path(out: Path, info: dict, now: dt.datetime) -> Path:
    base = f"LiveTranslate-portable-{info['git_head'][:7]}{'-dirty' if info['dirty_tree'] else ''}-{now.strftime('%Y%m%d-%H%M%S')}"
    path, n = out / f"{base}.zip", 1
    while path.exists():
        n += 1
        path = out / f"{base}-{n}.zip"
    return path


def compare_with_previous(out: Path, zip_name: str, current: dict[str, int]) -> None:
    records, bad = build_guard.read_index(out)
    if bad:
        print(f"      WARNING: index.jsonl has unreadable lines {bad} (kept as is)", flush=True)
    if not records:
        return
    prev_manifest = out / str(records[-1].get("manifest", ""))
    if not prev_manifest.is_file():
        print(f"      WARNING: manifest of the previous build ({records[-1].get('zip')}) not found; no diff", flush=True)
        return
    prev = json.loads(prev_manifest.read_text(encoding="utf-8"))
    only_prev = sorted(set(prev) - set(current))
    only_cur = sorted(set(current) - set(prev))
    changed = sorted(k for k in set(prev) & set(current) if prev[k] != current[k])
    report = {"previous_zip": records[-1].get("zip"), "only_in_previous": only_prev, "only_in_current": only_cur,
              "size_changed": [(k, prev[k], current[k]) for k in changed]}
    (out / f"{zip_name}.diff.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"      vs {records[-1].get('zip')}: {len(only_prev)} removed, {len(only_cur)} added, {len(changed)} size changed ({zip_name}.diff.json)", flush=True)


def step_zip(out: Path, info: dict) -> Path:
    step(8, "zip + index.jsonl")
    eng = out / "dist" / "engine"
    exe = eng / "engine.exe"
    manifest = tree_manifest(eng)
    now = dt.datetime.now().astimezone()
    info.update({
        "built_at": now.isoformat(timespec="seconds"),
        "build_script_version": build_guard.SCRIPT_VERSION,
        "python": platform.python_version(),
        "pyinstaller": PYINSTALLER_VERSION,
        "engine_exe_sha256": sha256(exe),
        "engine_exe_bytes": exe.stat().st_size,
        "dist_files": len(manifest),
        "dist_bytes": sum(manifest.values()),
    })
    (eng / "BUILD_INFO.json").write_text(json.dumps(info, indent=1, ensure_ascii=False), encoding="utf-8")
    zip_path = unique_zip_path(out, info, now)
    top = "LiveTranslate-portable"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(eng.rglob("*")):
            arc = f"{top}/{p.relative_to(eng).as_posix()}"
            if p.is_dir():
                if not any(p.iterdir()):
                    z.writestr(arc + "/", "")
            else:
                z.write(p, arc)
    info["zip"] = zip_path.name
    info["zip_bytes"] = zip_path.stat().st_size
    info["zip_sha256"] = sha256(zip_path)
    manifest_name = f"{zip_path.name}.manifest.json"
    (out / manifest_name).write_text(json.dumps(manifest, indent=0, sort_keys=True), encoding="utf-8")
    (out / f"{zip_path.name}.BUILD_INFO.json").write_text(json.dumps(info, indent=1, ensure_ascii=False), encoding="utf-8")
    (out / "BUILD_INFO.json").write_text(json.dumps(info, indent=1, ensure_ascii=False), encoding="utf-8")
    compare_with_previous(out, zip_path.name, manifest)
    build_guard.append_index(out, {
        "zip": zip_path.name, "zip_sha256": info["zip_sha256"], "zip_bytes": info["zip_bytes"], "git_head": info["git_head"],
        "dirty_tree": info["dirty_tree"], "built_at": info["built_at"], "pyinstaller": info["libraries"].get("pyinstaller", PYINSTALLER_VERSION),
        "build_script_version": build_guard.SCRIPT_VERSION, "manifest": manifest_name,
    })
    return zip_path


def freeze_versions(py: Path) -> dict:
    out = run([str(py), "-m", "pip", "freeze"], what="pip freeze")
    return {line.split("==")[0]: line.split("==")[1] for line in out.splitlines() if "==" in line}


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(Exception):
            stream.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--from-head", action="store_true", help="engine/ lấy từ commit HEAD (git archive) thay vì cây làm việc; requirements cũng từ HEAD")
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--clean", action="store_true", help="xóa các thư mục con do script tạo (venv, work, dist, src, run) trước khi dựng")
    group.add_argument("--dry-run-clean", action="store_true", help="in những gì --clean sẽ xóa rồi thoát")
    args = ap.parse_args(argv)
    try:
        out = build_guard.check_out_dir(args.out, REPO, Path.home())
    except build_guard.BuildRootError as e:
        die(f"refused --out: {e}")
    if args.dry_run_clean:
        targets = build_guard.clean_targets(out) if out.exists() else []
        print(f"--dry-run-clean in {out}: " + ("nothing to delete" if not targets else f"would delete {len(targets)} folder(s):"))
        for t in targets:
            print(f"  - {t}")
        return 0
    resolve_tools()
    build_guard.ensure_marker(out, REPO)
    if args.clean:
        removed = build_guard.clean(out)
        print(f"--clean removed: {[t.name for t in removed] or 'nothing'}", flush=True)

    info = step_source(out, args.from_head)
    py = step_venv(out)
    info["libraries"] = freeze_versions(py)
    info.update(step_ui())
    info.update(step_pyinstaller(out, py))
    info.update(step_post(out))
    info.update(step_vc_provenance(out, py))
    info.update(step_clean_check(out))
    zip_path = step_zip(out, info)
    print(f"DONE: {zip_path}  {info['zip_bytes'] / 1e6:.1f} MB  sha256={info['zip_sha256']}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
