# ===WCA-CHECKPOINT-START===
# workflow: packaging
# clause: clause_b_engine
# component: cross_cutting
# last_updated_by: coding-agent@2026-10-31#P001a
# last_updated_at: 2026-10-31T10:00:00+07:00
#
# EXPERIENCES: []
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE: []
#
# NOTES:
#   - content: >
#       Script dựng bản chạy di động (P-001a Việc 3). Chạy bằng Python hệ thống 3.11, chỉ thư viện chuẩn. Bảy bước: nguồn từ git ls-files
#       (cảnh báo tệp chưa theo dõi, cờ cây bẩn), venv dựng sạch (pip của Python hệ thống, quy ước 16), ui\dist, PyInstaller onedir từ
#       packaging\engine.spec, sau dựng (ui\dist cạnh engine.exe, data rỗng, bộ chạy thử, bỏ PortAudio không dùng nếu /audio/devices vẫn
#       200), kiểm sạch (không torch/whisper/nvidia/cuda, đúng một onnxruntime.dll, đủ 3 DLL VC++), zip. Mọi đầu ra ở --out (ngoài kho).
#       engine\calibration\*.wav bị .gitignore nên được chép từ cây làm việc (bắt buộc có). Không git add/commit.
#     written_at: 2026-10-31
# ===WCA-CHECKPOINT-END===
"""Dựng bản chạy di động của engine.

    py -3.11 packaging\\build_portable.py [--out E:\\LiveTranslate_build\\p001a] [--clean]
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
import smoke_portable  # noqa: E402  (dùng lại web_session để kiểm /audio/devices sau khi xóa PortAudio)

DEFAULT_OUT = Path(r"E:\LiveTranslate_build\p001a")
PYINSTALLER_VERSION = "6.22.3"
EXCLUDED_PREFIXES = ("engine/tests/",)
EXCLUDED_FILES = ("engine/engine.py", "engine/engine.pyproj", "engine/pytest.ini", "engine/requirements-dev.txt")
CALIBRATION_WAVS = ("cal_vi.wav", "cal_en.wav")
KIT_FILES = ("run_web.cmd", "import_packs.cmd", "README_TESTMACHINE.md")
PORTAUDIO_KEEP = ("libportaudio64bit.dll", "README.md")
FORBIDDEN = re.compile(r"(^|[^a-z0-9])(torch|faster_whisper|faster-whisper|whisper|nvidia|cuda|onnxruntime[-_]gpu)", re.I)
VC_DLLS = ("msvcp140.dll", "vcruntime140.dll", "vcruntime140_1.dll")
UI_SOURCE_PATHS = ("src", "index.html", "package.json", "package-lock.json", "vite.config.ts", "tsconfig.json")
STEPS = 7


def step(n: int, text: str) -> None:
    print(f"[{n}/{STEPS}] {text}", flush=True)


def die(text: str) -> None:
    print(f"STOP: {text}", file=sys.stderr, flush=True)
    sys.exit(1)


def run(cmd: list[str], cwd: Path | None = None, env: dict | None = None, what: str = "") -> str:
    r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        die(f"{what or cmd[0]} failed (exit {r.returncode})\n{r.stdout[-2000:]}\n{r.stderr[-3000:]}")
    return r.stdout


def git(*args: str) -> str:
    return run(["git", *args], cwd=REPO, what="git " + args[0])


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def tree_manifest(root: Path) -> dict[str, int]:
    return {p.relative_to(root).as_posix(): p.stat().st_size for p in sorted(root.rglob("*")) if p.is_file()}


# ── 1. nguồn ────────────────────────────────────────────────────────────────
def step_source(out: Path) -> dict:
    step(1, "source: engine/ from git ls-files")
    tracked = [x for x in git("ls-files", "-z", "--", "engine").split("\0") if x]
    untracked = [x for x in git("ls-files", "-z", "--others", "--exclude-standard", "--", "engine").split("\0") if x]
    untracked_relevant = [x for x in untracked if not x.startswith(EXCLUDED_PREFIXES) and x not in EXCLUDED_FILES]
    if untracked_relevant:
        print("WARNING: untracked files in engine/ are NOT in the build (not git-added by this script):", flush=True)
        for x in untracked_relevant:
            print(f"  ? {x}", flush=True)
    dirty = bool(git("status", "--porcelain", "--", "engine").strip())
    src = out / "src"
    if src.exists():
        shutil.rmtree(src)
    count = 0
    for rel in tracked:
        if rel.startswith(EXCLUDED_PREFIXES) or rel in EXCLUDED_FILES:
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
    for name in CALIBRATION_WAVS:
        wav = REPO / "engine" / "calibration" / name
        if not wav.is_file():
            die(f"missing {wav} (not in git by design; needed by the machine assessment)")
        shutil.copy2(wav, calib / name)
    print(f"      {count} files copied (+{len(CALIBRATION_WAVS)} calibration wavs from the working tree); dirty_tree={dirty}", flush=True)
    return {"git_head": git("rev-parse", "HEAD").strip(), "dirty_tree": dirty, "untracked_in_engine": untracked_relevant, "source_files": count}


# ── 2. venv dựng ───────────────────────────────────────────────────────────
def step_venv(out: Path) -> Path:
    step(2, "build venv + pip install (system pip -> venv, no --trusted-host)")
    venv = out / "venv"
    py = venv / "Scripts" / "python.exe"
    if not py.is_file():
        run(["py", "-3.11", "-m", "venv", str(venv)], what="venv create")
    run(["py", "-3.11", "-m", "pip", "--python", str(py), "install", "-r", str(REPO / "engine" / "requirements.txt"),
         "-r", str(HERE / "requirements-build.txt")], what="pip install")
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


def step_ui() -> dict:
    step(3, "ui: ui/dist (npm run build unless dist is newer than the sources)")
    ui = REPO / "ui"
    dist_index = ui / "dist" / "index.html"
    before = git("status", "--porcelain", "--", "ui")
    sources = newest_mtime([ui / s for s in UI_SOURCE_PATHS])
    how = "reused existing ui/dist (newer than sources)"
    if not dist_index.is_file() or dist_index.stat().st_mtime < sources:
        npm = shutil.which("npm.cmd") or shutil.which("npm")
        if not npm:
            die("npm not found")
        run([npm, "run", "build"], cwd=ui, what="npm run build")
        how = "npm run build"
    after = git("status", "--porcelain", "--", "ui")
    if after != before:
        die(f"npm run build changed git-tracked files in ui/:\n{after}")
    if not dist_index.is_file():
        die("ui/dist/index.html missing after build")
    print(f"      {how}", flush=True)
    return {"ui_dist": how}


# ── 4. PyInstaller ──────────────────────────────────────────────────────────
def step_pyinstaller(out: Path, py: Path) -> None:
    step(4, f"PyInstaller {PYINSTALLER_VERSION} onedir from packaging/engine.spec")
    dist, work = out / "dist", out / "work"
    for d in (dist, work):
        if d.exists():
            shutil.rmtree(d)
    env = dict(os.environ, LT_ENGINE_SRC=str(out / "src" / "engine"))
    run([str(py), "-m", "PyInstaller", "--noconfirm", "--clean", "--distpath", str(dist), "--workpath", str(work), str(HERE / "engine.spec")],
        cwd=out, env=env, what="PyInstaller")
    if not (dist / "engine" / "engine.exe").is_file():
        die("PyInstaller finished but engine.exe is missing")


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
        if backup.exists():
            shutil.rmtree(backup)
        backup.mkdir()
        candidates = [f for f in pa_dir.iterdir() if f.is_file() and f.name not in PORTAUDIO_KEEP]
        for f in candidates:
            shutil.move(str(f), backup / f.name)
        probe_root = out / "run" / "probe_data"
        shutil.rmtree(probe_root, ignore_errors=True)
        status = smoke_portable.probe_audio_devices(eng / "engine.exe", probe_root)
        shutil.rmtree(probe_root, ignore_errors=True)
        if status == 200:
            removed = sorted(f.name for f in candidates)
            note = f"removed {len(removed)} unused PortAudio files; GET /audio/devices still 200"
        else:
            for f in backup.iterdir():
                shutil.move(str(f), pa_dir / f.name)
            note = f"kept PortAudio files: GET /audio/devices returned {status} after removal"
        shutil.rmtree(backup, ignore_errors=True)
    print(f"      {note}", flush=True)
    return {"portaudio_removed": removed, "portaudio_note": note}


# ── 6. kiểm sạch ────────────────────────────────────────────────────────────
def step_clean_check(out: Path) -> dict:
    step(6, "clean check: no torch/whisper/nvidia/cuda, one onnxruntime.dll, VC++ DLLs present")
    eng = out / "dist" / "engine"
    bad = [p.relative_to(eng).as_posix() for p in eng.rglob("*") if FORBIDDEN.search(p.relative_to(eng).as_posix())]
    pyz_toc = next((out / "work").rglob("PYZ-00.toc"), None)
    bad_pyz: list[str] = []
    if pyz_toc is None:
        die("PYZ-00.toc not found under work/")
    for m in re.finditer(r"\(\s*'([^']+)'\s*,", pyz_toc.read_text(encoding="utf-8", errors="replace")):
        if FORBIDDEN.search(m.group(1)):
            bad_pyz.append(m.group(1))
    names = [p.name.lower() for p in eng.rglob("*") if p.is_file()]
    onnx = sum(1 for n in names if n == "onnxruntime.dll")
    vc_missing = [d for d in VC_DLLS if d not in names]
    problems = []
    if bad:
        problems.append(f"forbidden file names: {bad[:10]}")
    if bad_pyz:
        problems.append(f"forbidden modules in PYZ: {bad_pyz[:10]}")
    if onnx != 1:
        problems.append(f"onnxruntime.dll count = {onnx} (expected 1)")
    if vc_missing:
        problems.append(f"missing VC++ DLLs: {vc_missing}")
    if problems:
        die("clean check failed (no zip made):\n  " + "\n  ".join(problems))
    print(f"      clean: 0 forbidden, onnxruntime.dll x1, VC++ DLLs x{len(VC_DLLS)}, PYZ modules scanned", flush=True)
    return {"forbidden_found": 0, "onnxruntime_dll_count": onnx, "vc_dlls": list(VC_DLLS)}


# ── 7. zip ──────────────────────────────────────────────────────────────────
def step_zip(out: Path, info: dict) -> Path:
    step(7, "zip")
    eng = out / "dist" / "engine"
    exe = eng / "engine.exe"
    manifest = tree_manifest(eng)
    info.update({
        "built_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "python": platform.python_version(),
        "pyinstaller": PYINSTALLER_VERSION,
        "engine_exe_sha256": sha256(exe),
        "engine_exe_bytes": exe.stat().st_size,
        "dist_files": len(manifest),
        "dist_bytes": sum(manifest.values()),
    })
    (eng / "BUILD_INFO.json").write_text(json.dumps(info, indent=1, ensure_ascii=False), encoding="utf-8")
    stamp = dt.date.today().strftime("%Y%m%d")
    zip_path = out / f"LiveTranslate-portable-{info['git_head'][:7]}-{stamp}.zip"
    if zip_path.exists():
        zip_path.unlink()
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
    (out / "BUILD_INFO.json").write_text(json.dumps(info, indent=1, ensure_ascii=False), encoding="utf-8")
    return zip_path


def freeze_versions(py: Path) -> dict:
    out = run([str(py), "-m", "pip", "freeze"], what="pip freeze")
    return {line.split("==")[0]: line.split("==")[1] for line in out.splitlines() if "==" in line}


def compare_with_previous(out: Path) -> None:
    eng = out / "dist" / "engine"
    current = tree_manifest(eng)
    cur_file, prev_file = out / "dist_manifest.json", out / "dist_manifest.prev.json"
    if cur_file.is_file():
        shutil.copy2(cur_file, prev_file)
    cur_file.write_text(json.dumps(current, indent=0, sort_keys=True), encoding="utf-8")
    if not prev_file.is_file():
        return
    prev = json.loads(prev_file.read_text(encoding="utf-8"))
    only_prev = sorted(set(prev) - set(current))
    only_cur = sorted(set(current) - set(prev))
    changed = sorted(k for k in set(prev) & set(current) if prev[k] != current[k])
    report = {"only_in_previous": only_prev, "only_in_current": only_cur, "size_changed": [(k, prev[k], current[k]) for k in changed]}
    (out / "build_diff.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"      vs previous build: {len(only_prev)} removed, {len(only_cur)} added, {len(changed)} size changed (build_diff.json)", flush=True)


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(Exception):
            stream.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--clean", action="store_true", help="xóa cả venv dựng trước khi dựng (trạng thái sạch hoàn toàn)")
    args = ap.parse_args(argv)
    out: Path = args.out.resolve()
    if REPO in out.parents or out == REPO:
        die(f"--out must be outside the repository ({REPO})")
    if args.clean and out.exists():
        for child in out.iterdir():
            if child.name.startswith("dist_manifest"):
                continue
            shutil.rmtree(child) if child.is_dir() else child.unlink()
    out.mkdir(parents=True, exist_ok=True)

    info = step_source(out)
    py = step_venv(out)
    info["libraries"] = freeze_versions(py)
    info.update(step_ui())
    step_pyinstaller(out, py)
    info.update(step_post(out))
    info.update(step_clean_check(out))
    zip_path = step_zip(out, info)
    compare_with_previous(out)
    print(f"DONE: {zip_path}  {info['zip_bytes'] / 1e6:.1f} MB  sha256={info['zip_sha256']}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
