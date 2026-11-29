# ===WCA-CHECKPOINT-START===
# workflow: packaging
# clause: clause_b_engine
# component: cross_cutting
# last_updated_by: coding-agent@2026-11-25#P009
# last_updated_at: 2026-11-25T17:00:00+07:00
#
# EXPERIENCES: []
#
# UNSOLVED_PROBLEMS:
#   - id: packaging-PROB-002
#     description: >
#       Lần chạy đầu của bộ cài exe mới hỏng ở cả bốn bộ cài P-003, P-004, P-006, P-007; chạy lại thì sạch (smoke: nhiều unins*.exe, .dat 0 B).
#     attempts:
#       - attempt: 1
#         agent: coding-agent@2026-11-20#C003
#         tried: Chỉ ghi nhận từ mục Tồn đọng của CLAUDE.md; chưa điều tra.
#         result: Chưa giải quyết.
#       - attempt: 2
#         agent: coding-agent@2026-11-25#P009
#         tried: Bộ cài thử 5.0 chạy smoke 5 lần liên tiếp ngay sau khi dựng; đọc lại nhật ký Inno P-006/P-007; thêm chốt chặn smoke.
#         result: 5/5 sạch, không tái hiện. Bằng chứng cũ cho thấy ba lần Setup chồng nhau cách ~25-30 s vào cùng thư mục (unins000/001 .dat 0 B,
#                 unins002 thật). Smoke nay từ chối chạy khi còn tiến trình Setup (/SL5=) và kiểm .dat rỗng. Nguyên nhân gốc chưa chứng minh; xem p009_report.md.
#     next_suggested: >
#       Nếu lần đầu hỏng lại xuất hiện, smoke sẽ dừng với thông báo Setup còn chạy hoặc .dat rỗng: giữ nhật ký Inno và p009_smoke_*.json.
#
# EVIDENCE:
#   - id: packaging-EVID-P009-001
#     content: PROB-001 (ui/dist theo mtime) đã sửa ở P-009: --release luôn npm ci + npm run build, băm cây ui/dist và commit nguồn vào BUILD_INFO; test p009.

#
# NOTES:
#   - content: >
#       Script dựng bộ cài LiveTranslate-Setup-*.exe (P-002 Việc 7). Nhập lại các bước của build_portable.py (không sao chép mã): nguồn,
#       venv, ui/dist, PyInstaller (hai tệp chạy: LiveTranslate.exe và engine.exe), sau dựng, nguồn DLL VC++, kiểm sạch; rồi THIRD_PARTY_NOTICES,
#       WebView2 bootstrapper (tải từ link chính thức của Microsoft, kiểm chữ ký, ghi SHA-256), generated.inc, ISCC.exe. Gói mô hình lấy từ
#       --packs-dir (không vào kho), đọc manifest từng zip; thiếu bộ hay SHA-256 lệch lần dựng trước thì dừng. --release: chỉ cây git sạch,
#       không --from-head. Mọi xóa đi qua build_guard.safe_remove (thư mục stage nằm trong CLEAN_DIRS). Có thêm --reuse-ui-dist (bản thử,
#       cấm cùng --release). DEFAULT_PACKS là bộ gói phát hành 5.0.0 (packs_release_v5, mười một gói; ngôn ngữ bắt buộc đọc từ packaging/pack_set.toml).
#     written_at: 2026-10-31
# ===WCA-CHECKPOINT-END===
"""Dựng bộ cài Live Translate.

    py -3.11 packaging\\build_installer.py [--out E:\\LiveTranslate_build\\p002] [--packs-dir E:\\LiveTranslate_models\\packs]
                                            [--calibration-dir DIR] [--iscc PATH] [--clean] [--from-head] [--release]

--out             Thư mục dựng ngoài kho (cùng luật an toàn với build_portable.py: tệp đánh dấu .lt_build_root).
--packs-dir       Thư mục chứa các gói *.zip đi cùng bộ cài. Bắt buộc đủ: một vad, asr phủ mọi ngôn ngữ bắt buộc (packaging/pack_set.toml), mỗi cặp tới được trực tiếp hoặc qua tiếng Anh một lần.
--calibration-dir Thư mục nguồn của các đoạn mẫu hiệu chuẩn (mặc định engine\\calibration). Đổi giọng = thay tệp ở đây rồi dựng lại.
--iscc            Đường dẫn ISCC.exe (mặc định: C:\\Program Files\\Inno Setup 7, rồi Inno Setup 6, rồi PATH).
--release         Bộ cài chính thức: từ chối nếu cây git bẩn hoặc dùng --from-head; luôn npm ci + npm run build (băm ui/dist vào BUILD_INFO).
--from-head       engine/ lấy từ commit HEAD (chỉ để thử, khi cây làm việc đang sửa dở).
--clean           Xóa các thư mục con script biết (venv, work, dist, src, run, stage...) rồi dựng lại. Không đụng bộ cài, BUILD_INFO, index.jsonl, cache.

Đầu ra trong --out: LiveTranslate-Setup-<sha7>[-dirty]-<ngày>.exe, <bộ cài>.BUILD_INFO.json, index.jsonl (chỉ thêm), BUILD_INFO.json (lần mới nhất).
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import json
import platform
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
ICON_FILE = HERE / "installer" / "livetranslate.ico"  # logo (P-011): SetupIconFile của .iss và icon= của engine.spec
WIZARD_DIR = HERE / "installer" / "wizard"  # ảnh logo của trình cài (P-014, D20): WizardImageFile / WizardSmallImageFile, tính từ thư mục chứa .iss
sys.path.insert(0, str(HERE))
import build_guard  # noqa: E402
import build_portable as bp  # noqa: E402
import installer_logic as il  # noqa: E402

DEFAULT_OUT = Path(r"E:\LiveTranslate_build\p002")
DEFAULT_PACKS = Path(r"E:\LiveTranslate_models\packs_release_v5")  # bộ gói phát hành 5.0.0 (P-009): 7 gói v4 + 3 gói tiếng Đức + punct
ISCC_CANDIDATES = (r"C:\Program Files\Inno Setup 7\ISCC.exe", r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe")
WEBVIEW2_BOOTSTRAPPER_URL = "https://go.microsoft.com/fwlink/p/?LinkId=2124703"  # Evergreen Bootstrapper, trang tải chính thức của Microsoft
WEBVIEW2_BOOTSTRAPPER_NAME = "MicrosoftEdgeWebview2Setup.exe"
KIT_EXCLUDED = ("run_web.cmd", "import_packs.cmd", "README_TESTMACHINE.md")
STEPS = 5


def step(n: int, text: str) -> None:
    print(f"[installer {n}/{STEPS}] {text}", flush=True)


def find_iscc(explicit: Path | None) -> Path:
    """Thứ tự: --iscc, Inno Setup 7, Inno Setup 6, PATH. Thiếu thì dừng nói rõ (không cài giúp)."""
    candidates: list[Path] = [explicit] if explicit else []
    candidates += [Path(c) for c in ISCC_CANDIDATES]
    on_path = shutil.which("ISCC.exe")
    if on_path:
        candidates.append(Path(on_path))
    for c in candidates:
        if c.is_file():
            return c.resolve()
    bp.die("ISCC.exe not found (tried --iscc, C:\\Program Files\\Inno Setup 7, C:\\Program Files (x86)\\Inno Setup 6, PATH). "
           "Install Inno Setup and rerun; this script does not install it.")
    raise SystemExit(1)


def read_app_version(src_engine: Path) -> str:
    import tomllib

    toml = tomllib.loads((src_engine / "configs" / "engine.toml").read_text(encoding="utf-8"))
    return str(toml["environment_config"]["app_version"])


def reuse_ui_dist() -> dict:
    """Bản thử: lấy ui/dist đang có, không npm/vite (làn ui có thể đang sửa dở). Dấu vân tay vào BUILD_INFO để biết đã dùng bản nào."""
    bp.step(3, "ui: --reuse-ui-dist (ui/dist used as it is, NOT rebuilt)")
    dist = REPO / "ui" / "dist"
    if not (dist / "index.html").is_file():
        bp.die("--reuse-ui-dist but ui/dist/index.html is missing")
    node = bp.run([bp.TOOLS["node"], "--version"], what="node --version").strip()
    return {"ui_dist": "reused existing ui/dist as is (--reuse-ui-dist, trial build)", "node": node, "npm": None,
            "ui_source_commit": bp.git("log", "-1", "--format=%H", "--", "ui").strip(), "ui_release_rebuild": False, **bp.dist_fingerprint(dist)}


# ── notices ──────────────────────────────────────────────────────────────────
def collect_pip(py: Path, requirements: list[Path]) -> list[dict]:
    out = bp.run([str(py), "-I", str(HERE / "pip_license_dump.py"), *map(str, requirements)], what="pip license dump")
    return json.loads(out)["packages"]


def collect_node(ui: Path) -> list[dict]:
    """Phụ thuộc chạy của giao diện (không dev) theo package-lock.json; giấy phép đọc từ package.json đã cài trong node_modules."""
    lock = json.loads((ui / "package-lock.json").read_text(encoding="utf-8")).get("packages", {})
    rows = []
    for key, meta in sorted(lock.items()):
        if not key.startswith("node_modules/") or meta.get("dev"):
            continue
        name = key.split("node_modules/")[-1]
        row = {"name": name, "version": meta.get("version"), "license": meta.get("license"), "homepage": None}
        installed = ui / key / "package.json"
        if installed.is_file():
            try:
                pkg = json.loads(installed.read_text(encoding="utf-8"))
                lic = pkg.get("license")
                if isinstance(lic, dict):
                    lic = lic.get("type")
                row["license"] = row["license"] or lic
                row["homepage"] = pkg.get("homepage")
            except (OSError, ValueError):
                pass
        rows.append(row)
    return rows


def step_notices(out: Path, py: Path, info: dict, packs: list[dict], inno_version: str | None) -> Path:
    src_engine = out / "src" / "engine"
    pip_packages = collect_pip(py, [src_engine / "requirements.txt", src_engine / bp.NODEPS_REQUIREMENTS])
    node_packages = collect_node(REPO / "ui")
    unresolved: list[str] = []
    components = il.runtime_components(python_version=platform.python_version(), pyinstaller_version=bp.PYINSTALLER_VERSION,
                                       vc_dlls=info["vc_dll_sources"], inno_version=inno_version)
    text = il.render_notices(app_name="Live Translate", app_version=info["app_version"], pip_packages=pip_packages, node_packages=node_packages,
                             packs=packs, components=components, unresolved=unresolved)
    path = out / "stage" / "app" / "THIRD_PARTY_NOTICES.txt"
    path.write_text(text, encoding="utf-8-sig", newline="\r\n")
    info["notices"] = {"pip_packages": len(pip_packages), "npm_packages": len(node_packages), "unresolved": unresolved,
                       "pip_names": sorted(f"{p['name']} {p['version']}" for p in pip_packages)}
    print(f"      THIRD_PARTY_NOTICES: {len(pip_packages)} pip, {len(node_packages)} npm, {len(packs)} packs; unresolved: {len(unresolved)}", flush=True)
    for u in unresolved:
        print(f"        not found: {u}", flush=True)
    if unresolved:
        bp.die("THIRD_PARTY_NOTICES has unresolved entries (see above); licenses must come from pack manifests or installed metadata, never guessed")
    return path


# ── WebView2 bootstrapper ─────────────────────────────────────────────────────
def fetch_bootstrapper(out: Path) -> dict:
    """Tải Evergreen Bootstrapper từ link chính thức vào out\\cache (dùng lại nếu đã có), kiểm chữ ký Microsoft, ghi SHA-256."""
    cache = out / "cache"
    cache.mkdir(exist_ok=True)
    target = cache / WEBVIEW2_BOOTSTRAPPER_NAME
    if not target.is_file():
        try:
            tmp = target.with_suffix(".part")
            with urllib.request.urlopen(WEBVIEW2_BOOTSTRAPPER_URL, timeout=120) as r, tmp.open("wb") as f:
                shutil.copyfileobj(r, f)
            tmp.replace(target)
        except OSError as e:
            bp.die(f"cannot download the WebView2 bootstrapper from {WEBVIEW2_BOOTSTRAPPER_URL}: {e}. "
                   f"Put the official file at {target} and rerun.")
    meta = bp.powershell_file_info([str(target)]).get(str(target), {})
    signer = (meta.get("signer") or "")
    if meta.get("signature") != "Valid" or "Microsoft" not in signer:
        bp.die(f"WebView2 bootstrapper signature is not a valid Microsoft one: {meta.get('signature')} / {signer}")
    return {"url": WEBVIEW2_BOOTSTRAPPER_URL, "path": str(target), "sha256": il.sha256_file(target), "bytes": target.stat().st_size,
            "file_version": meta.get("file_version"), "signature": meta.get("signature"), "signer": signer}


# ── stage + ISCC ─────────────────────────────────────────────────────────────
def stage_app(out: Path) -> int:
    """dist\\engine -> stage\\app, bỏ bộ chạy thử (cmd, README) và thư mục data rỗng; trả tổng byte."""
    src, dest = out / "dist" / "engine", out / "stage" / "app"
    build_guard.safe_remove(out / "stage", out)
    dest.parent.mkdir(parents=True)

    def ignore(directory: str, names: list[str]) -> list[str]:
        if Path(directory) == src:
            return [n for n in names if n in KIT_EXCLUDED or n == "data"]
        return []

    shutil.copytree(src, dest, ignore=ignore)
    return sum(p.stat().st_size for p in dest.rglob("*") if p.is_file())


def run_iscc(iscc: Path, iss: Path) -> tuple[float, str]:
    t = time.perf_counter()
    r = subprocess.run([str(iscc), "/Q", str(iss)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        bp.die(f"ISCC failed (exit {r.returncode})\n{r.stdout[-3000:]}\n{r.stderr[-3000:]}")
    return time.perf_counter() - t, r.stdout


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(Exception):
            stream.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--packs-dir", type=Path, default=DEFAULT_PACKS)
    ap.add_argument("--calibration-dir", type=Path, default=None)
    ap.add_argument("--iscc", type=Path, default=None)
    ap.add_argument("--clean", action="store_true")
    ap.add_argument("--from-head", action="store_true")
    ap.add_argument("--release", action="store_true")
    ap.add_argument("--reuse-ui-dist", action="store_true",
                    help="dùng ui/dist có sẵn, không dựng lại (khi làn ui đang sửa dở); chỉ để thử, không dùng với --release")
    args = ap.parse_args(argv)
    t_start = time.perf_counter()

    if args.release and (args.from_head or args.reuse_ui_dist):
        bp.die("--release does not allow --from-head or --reuse-ui-dist (the official installer is built from the clean working tree)")
    try:
        out = build_guard.check_out_dir(args.out, REPO, Path.home())
    except build_guard.BuildRootError as e:
        bp.die(f"refused --out: {e}")
    if not ICON_FILE.is_file():
        bp.die(f"icon file missing: {ICON_FILE}")
    if not WIZARD_DIR.is_dir() or not any(WIZARD_DIR.glob("*.bmp")):
        bp.die(f"wizard image folder missing or empty: {WIZARD_DIR}")
    # Mọi kiểm tra rẻ trước khi dựng lâu: công cụ, bộ gói, SHA-256 lệch lần trước.
    bp.resolve_tools()
    iscc = find_iscc(args.iscc)
    try:
        packs = il.scan_packs_dir(args.packs_dir)
    except il.PackSetError as e:
        bp.die(f"pack folder not usable: {e}")
    try:
        welcome_languages = il.welcome_languages(packs)  # dừng sớm nếu có mã ngôn ngữ chưa có tên (D21)
    except il.PackSetError as e:
        bp.die(f"installer welcome text: {e}")
    build_guard.ensure_marker(out, REPO)
    previous = il.previous_pack_hashes(build_guard.read_index(out)[0])
    drift = il.compare_pack_hashes(packs, previous)
    if drift:
        bp.die("pack SHA-256 differs from the previous installer build (will not guess which is right):\n  " + "\n  ".join(drift))
    for p in packs:
        print(f"      pack {p['file']}  {p['zip_bytes'] / 1e6:.1f} MB  sha256={p['sha256']}", flush=True)
    if args.clean:
        removed = build_guard.clean(out)
        print(f"--clean removed: {[t.name for t in removed] or 'nothing'}", flush=True)

    step(1, "app: source -> venv -> ui/dist -> PyInstaller (LiveTranslate.exe + engine.exe) -> post-build -> VC++ provenance -> clean check")
    info = bp.step_source(out, args.from_head, args.calibration_dir)
    try:
        il.check_release(release=args.release, dirty_tree=info["dirty_tree"], source_mode=info["source_mode"])
    except il.ReleaseError as e:
        bp.die(str(e))
    py = bp.step_venv(out)
    info["libraries"] = bp.freeze_versions(py)
    info.update(reuse_ui_dist() if args.reuse_ui_dist else bp.step_ui(release=args.release))
    info.update(bp.step_pyinstaller(out, py))
    info.update(bp.step_post(out))
    info.update(bp.step_vc_provenance(out, py))
    info.update(bp.step_clean_check(out))
    eng = out / "dist" / "engine"
    for exe in ("LiveTranslate.exe", "engine.exe"):
        if not (eng / exe).is_file():
            bp.die(f"{exe} missing from the PyInstaller output")
    info["app_version"] = read_app_version(out / "src" / "engine")
    info["exe_sha256"] = {n: il.sha256_file(eng / n) for n in ("LiveTranslate.exe", "engine.exe")}

    step(2, "stage install tree + THIRD_PARTY_NOTICES")
    app_bytes = stage_app(out)
    iscc_meta = bp.powershell_file_info([str(iscc)]).get(str(iscc), {})
    help_version, help_line = il.parse_iscc_version(subprocess.run([str(iscc), "/?"], capture_output=True, text=True, encoding="utf-8",
                                                                   errors="replace", timeout=60).stdout)
    inno_version = il.pick_iscc_version(iscc_meta.get("file_version"), help_version)
    info["iscc_help_first_line"] = help_line
    step_notices(out, py, info, packs, inno_version)
    app_bytes = sum(p.stat().st_size for p in (out / "stage" / "app").rglob("*") if p.is_file())

    step(3, "WebView2 Evergreen Bootstrapper (official Microsoft link, signature checked)")
    boot = fetch_bootstrapper(out)
    print(f"      {boot['bytes']} bytes sha256={boot['sha256']} {boot['signature']} ({boot['signer'][:60]})", flush=True)

    step(4, f"ISCC ({iscc}, version {inno_version}; '{help_line}')")
    now = dt.datetime.now().astimezone()
    existing = {p.name for p in out.glob("LiveTranslate-Setup-*.exe")}
    name = il.installer_name(info["git_head"], info["dirty_tree"], now.strftime("%Y%m%d"), existing)
    stem = name[:-4]
    need = il.space_needed_mb(app_bytes, packs)
    stage = out / "stage"
    info.update({"kind": "installer", "built_at": now.isoformat(timespec="seconds"), "iscc_file_version": inno_version,
                 "packs": [{k: p[k] for k in ("file", "pack_id", "version", "sha256")} for p in packs], "webview2_bootstrapper_sha256": boot["sha256"]})
    (stage / "app" / "BUILD_INFO.json").write_text(json.dumps(info, indent=1, ensure_ascii=False), encoding="utf-8")  # sha của chính bộ cài chỉ có ở tệp cạnh nó
    inc = il.render_generated_inc(
        app_version=info["app_version"], source_dir=str(stage / "app"), packs_dir=str(args.packs_dir.resolve()), out_dir=str(out), out_name=stem,
        packs=packs, need=need, build_stamp=f"{info['git_head'][:7]}{'-dirty' if info['dirty_tree'] else ''} {now.isoformat(timespec='seconds')}",
        webview2_bootstrapper=boot["path"], welcome_languages=welcome_languages)
    (stage / "generated.inc").write_text(inc, encoding="utf-8")
    shutil.copy2(HERE / "installer" / "LiveTranslate.iss", stage / "LiveTranslate.iss")
    shutil.copy2(ICON_FILE, stage / ICON_FILE.name)  # SetupIconFile tính từ thư mục chứa .iss
    shutil.copytree(WIZARD_DIR, stage / WIZARD_DIR.name, dirs_exist_ok=True)  # ảnh trình cài, cạnh .iss
    seconds, _log = run_iscc(iscc, stage / "LiveTranslate.iss")
    installer = out / name
    if not installer.is_file():
        bp.die(f"ISCC finished but {installer} is missing")

    step(5, "BUILD_INFO + index.jsonl")
    info.update({
        "kind": "installer", "installer": name, "installer_bytes": installer.stat().st_size, "installer_sha256": il.sha256_file(installer),
        "built_at": now.isoformat(timespec="seconds"), "build_script_version": build_guard.SCRIPT_VERSION, "python": platform.python_version(),
        "pyinstaller": bp.PYINSTALLER_VERSION, "iscc": str(iscc), "iscc_file_version": inno_version, "iscc_seconds": round(seconds, 1),
        "total_build_seconds": round(time.perf_counter() - t_start, 1), "space_need_mb": need, "app_bytes": app_bytes, "webview2_bootstrapper": boot,
        "packs": [{k: p[k] for k in ("file", "pack_id", "version", "kind", "sha256", "zip_bytes", "unpacked_bytes")} for p in packs],
        "release": bool(args.release),
    })
    text = json.dumps(info, indent=1, ensure_ascii=False)
    (out / f"{name}.BUILD_INFO.json").write_text(text, encoding="utf-8")
    (out / "BUILD_INFO.json").write_text(text, encoding="utf-8")
    build_guard.append_index(out, {
        "kind": "installer", "installer": name, "installer_sha256": info["installer_sha256"], "installer_bytes": info["installer_bytes"],
        "git_head": info["git_head"], "dirty_tree": info["dirty_tree"], "source_mode": info["source_mode"], "built_at": info["built_at"],
        "iscc_file_version": inno_version, "packs": info["packs"], "build_script_version": build_guard.SCRIPT_VERSION,
    })
    print(f"DONE: {installer}  {info['installer_bytes'] / 1e6:.1f} MB  sha256={info['installer_sha256']}  ({info['total_build_seconds']} s)", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
