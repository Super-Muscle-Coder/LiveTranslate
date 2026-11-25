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
#       Kiểm khói của P-002. Hai chế độ. `app`: LiveTranslate.exe từ thư mục dựng (đường dẫn có dấu cách + tiếng Việt): cửa sổ "Live Translate"
#       hiện, GET / 200 không token, GET /settings 401, WM_CLOSE thoát mã 0 và không tiến trình nào còn nhắc data_root (cách đo của E-010 Việc 8.3);
#       engine.exe --mode cli import-pack chạy. `installer`: cài thử tự động với /DIR và /DataRoot trong thư mục tạm có dấu (KHÔNG BAO GIỜ chạy
#       với tham số mặc định: sẽ ghi vào %LOCALAPPDATA%\LiveTranslate thật), kiểm tệp, các gói (EXPECTED_PACKS, đọc từ BUILD_INFO cạnh bộ cài) đã nạp, lối tắt mở được, cài đè giữ dữ liệu,
#       gỡ giữ dữ liệu (/KEEPDATA) và gỡ xóa dữ liệu, liệt kê trước/sau. Từ chối chạy nếu máy đã có bản Live Translate cài thật
#       (khóa gỡ cài đặt của AppId). Chỉ kết thúc tiến trình do chính script mở; mọi xóa nằm dưới --work có tệp đánh dấu.
#     written_at: 2026-10-31
# ===WCA-CHECKPOINT-END===
"""Kiểm khói P-002.

    py -3.11 packaging\\smoke_installer.py app --app-dir E:\\LiveTranslate_build\\p002\\dist\\engine [--work DIR]
    py -3.11 packaging\\smoke_installer.py installer --installer E:\\LiveTranslate_build\\p002\\LiveTranslate-Setup-....exe [--work DIR]
"""
from __future__ import annotations

import argparse
import contextlib
import ctypes
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import winreg
from ctypes import wintypes
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import smoke_portable as sp  # noqa: E402  (replay, splice, dùng lại)

APP_ID = "{6D3B1C52-7A41-4E8B-9F0A-2C5E8B71D4A3}"
UNINSTALL_KEY = rf"Software\Microsoft\Windows\CurrentVersion\Uninstall\{APP_ID}_is1"
WINDOW_TITLE = "Live Translate"
WM_CLOSE = 0x0010
APPEAR_TIMEOUT_S = 90
EXIT_TIMEOUT_S = 40
INSTALL_TIMEOUT_S = 1800
UNINSTALL_WAIT_S = 120
MARKER = ".lt_smoke_root"
DEFAULT_WORK = Path(r"E:\LiveTranslate_build\p002\run_smoke")
APP_DIR_NAME = "Thư mục cài thử"
DATA_DIR_NAME = "dữ liệu thử"
EXPECTED_PACKS: tuple[str, ...] = ()  # đặt ở mode_installer từ BUILD_INFO cạnh bộ cài (expected_packs): không viết cứng danh sách gói
UNINSTALLER_GLOB = "unins*.exe"
REQUIRED_FILES = ("LiveTranslate.exe", "engine.exe", "THIRD_PARTY_NOTICES.txt", "BUILD_INFO.json", "data_root.txt",
                  "ui/dist/index.html", "_internal/calibration/cal_vi.wav", "_internal/calibration/cal_en.wav")
FORBIDDEN_IN_APP = ("run_web.cmd", "import_packs.cmd", "README_TESTMACHINE.md", "data")


def log(msg: str) -> None:
    print(msg, flush=True)


class Report:
    def __init__(self) -> None:
        self.checks: list[dict] = []
        self.info: dict = {}

    def check(self, name: str, ok: bool, detail=None) -> bool:
        self.checks.append({"name": name, "ok": bool(ok), "detail": detail})
        log(f"{'OK  ' if ok else 'FAIL'} {name}" + (f" -- {detail}" if (detail is not None and not ok) else ""))
        return bool(ok)

    @property
    def all_ok(self) -> bool:
        return all(c["ok"] for c in self.checks)


# ── an toàn xóa ────────────────────────────────────────────────────────────────
def prepare_work(work: Path) -> Path:
    work = work.resolve()
    if work.exists():
        if not (work / MARKER).is_file():
            raise SystemExit(f"STOP: {work} exists and has no {MARKER}; use an empty or new folder")
    else:
        work.mkdir(parents=True)
        (work / MARKER).write_text("smoke_installer", encoding="utf-8")
    return work


def rm_under(path: Path, work: Path) -> None:
    """Xóa CHỈ thứ nằm dưới work (đã giải quyết liên kết) và không phải chính work."""
    real, root = Path(os.path.realpath(path)), Path(os.path.realpath(work))
    if real == root or root not in real.parents:
        raise SystemExit(f"STOP: refusing to delete {real} (not under {root})")
    if real.is_dir():
        shutil.rmtree(real)
    elif real.exists():
        real.unlink()


def refuse_dirty_dirs(dirs: list[Path], work: Path, clean: bool) -> None:
    """Thư mục thử còn lại từ lần chạy bỏ dở: báo rõ và dừng, không tự xóa. Chỉ với --clean-work mới xóa, và chỉ qua rm_under (dưới work có tệp đánh dấu)."""
    dirty = [d for d in dirs if d.exists() and (not d.is_dir() or any(d.iterdir()))]
    if not dirty:
        return
    if clean:
        for d in dirty:
            rm_under(d, work)
        return
    lines = []
    for d in dirty:
        names = sorted(p.name for p in d.iterdir())[:10] if d.is_dir() else ["(not a folder)"]
        lines.append(f"  {d}: {names}")
    raise SystemExit("STOP: test folders left over from an earlier run are not empty:\n" + "\n".join(lines) +
                     f"\nInspect them, then delete them yourself or rerun with --clean-work (deletes only under {work}, which has {MARKER}).")


def find_uninstaller(app_dir: Path) -> tuple[Path | None, str]:
    """Trình gỡ Inno là unins000.exe, nhưng tìm bằng mẫu để không cứng tên. Trả (đường dẫn, "") hoặc (None, lý do)."""
    found = sorted(app_dir.glob(UNINSTALLER_GLOB)) if app_dir.is_dir() else []
    if not found:
        return None, f"no {UNINSTALLER_GLOB} in {app_dir}"
    if len(found) > 1:
        return None, f"more than one uninstaller in {app_dir}: {[p.name for p in found]}"
    return found[0], ""


# ── Win32 ─────────────────────────────────────────────────────────────────────
def windows_with_title(title: str) -> list[tuple[int, int]]:
    user32 = ctypes.windll.user32
    found: list[tuple[int, int]] = []
    proc_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def visit(hwnd, _):
        length = user32.GetWindowTextLengthW(hwnd)
        if length and user32.IsWindowVisible(hwnd):
            buf = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buf, length + 1)
            if buf.value == title:
                pid = wintypes.DWORD()
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                found.append((hwnd, pid.value))
        return True

    user32.EnumWindows(proc_type(visit), 0)
    return found


def powershell(script: str, timeout: int = 90) -> str:
    return subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", "[Console]::OutputEncoding=[System.Text.Encoding]::UTF8; " + script], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout).stdout.strip()


def listening_port(pid: int) -> int | None:
    out = powershell(f"(Get-NetTCPConnection -OwningProcess {pid} -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1).LocalPort")
    return int(out) if out.isdigit() else None


def processes_mentioning(text: str) -> list[str]:
    script = ("Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -and -not $_.CommandLine.Contains('Win32_Process') -and $_.CommandLine.Contains('"
              + text.replace("'", "''") + "') } | ForEach-Object { \"$($_.ProcessId) $($_.Name)\" }")
    return [line for line in powershell(script).splitlines() if line.strip()]


def http_status(url: str) -> int:
    try:
        with urllib.request.urlopen(url, timeout=15) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code


def lnk_info(path: Path) -> dict:
    """Đọc StringData Unicode của .lnk (WorkingDir, Arguments) thẳng từ byte: WScript.Shell làm mất ký tự ngoài bảng mã ANSI (ví dụ chữ có dấu)."""
    import struct

    data = path.read_bytes()
    flags = struct.unpack_from("<I", data, 0x14)[0]
    pos = 0x4C
    if flags & 0x1:  # có LinkTargetIDList
        pos += 2 + struct.unpack_from("<H", data, pos)[0]
    if flags & 0x2:  # có LinkInfo
        pos += struct.unpack_from("<I", data, pos)[0]
    unicode_strings = bool(flags & 0x80)
    out: dict = {}
    for bit, key in ((0x4, "name"), (0x8, "relative"), (0x10, "wd"), (0x20, "args")):
        if not flags & bit:
            continue
        count = struct.unpack_from("<H", data, pos)[0]
        pos += 2
        width = 2 if unicode_strings else 1
        raw = data[pos:pos + count * width]
        pos += count * width
        out[key] = raw.decode("utf-16-le" if unicode_strings else "mbcs")
    out["unicode"] = unicode_strings
    out["target"] = str(Path(out.get("wd", "")) / "LiveTranslate.exe")
    return out


def uninstall_key_exists() -> bool:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY):
            return True
    except OSError:
        return False


def listing(root: Path) -> dict[str, int]:
    return {p.relative_to(root).as_posix(): (p.stat().st_size if p.is_file() else -1) for p in sorted(root.rglob("*"))} if root.is_dir() else {}


def tree_digest(root: Path) -> str:
    h = hashlib.sha256()
    for rel, size in listing(root).items():
        h.update(f"{rel}\0{size}\n".encode("utf-8"))
        p = root / rel
        if p.is_file() and size < 5_000_000:
            h.update(p.read_bytes())
    return h.hexdigest()


# ── LiveTranslate.exe ─────────────────────────────────────────────────────────────
def run_window_smoke(rep: Report, exe: Path, data_root: Path, extra_args: list[str], label: str) -> None:
    """Mở LiveTranslate.exe (không console), kiểm cửa sổ + HTTP, đóng bằng WM_CLOSE, kiểm mã thoát và tiến trình mồ côi."""
    before_titles = windows_with_title(WINDOW_TITLE)
    proc = subprocess.Popen([str(exe), *extra_args], cwd=str(exe.parent), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    port = None
    exit_code = None
    try:
        deadline = time.monotonic() + APPEAR_TIMEOUT_S
        windows: list[tuple[int, int]] = []
        while time.monotonic() < deadline and proc.poll() is None:
            windows = [w for w in windows_with_title(WINDOW_TITLE) if w not in before_titles and w[1] == proc.pid]
            if windows:
                break
            time.sleep(0.5)
        if not rep.check(f"[{label}] window '{WINDOW_TITLE}' appears (own process {proc.pid})", bool(windows), f"exit={proc.poll()}"):
            return
        hwnd, pid = windows[0]
        while port is None and time.monotonic() < deadline:
            port = listening_port(pid)
            time.sleep(0.5)
        rep.check(f"[{label}] process has a listening port", bool(port))
        if port:
            base = f"http://127.0.0.1:{port}"
            rep.check(f"[{label}] GET / without token: 200", http_status(base + "/") == 200)
            rep.check(f"[{label}] GET /settings without token: 401", http_status(base + "/settings") == 401)
        rep.check(f"[{label}] WebView2 user data under data_root", (data_root / "webview2").is_dir())
        time.sleep(3)
        ctypes.windll.user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
        try:
            exit_code = proc.wait(timeout=EXIT_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            exit_code = None
        rep.check(f"[{label}] WM_CLOSE: exit code 0", exit_code == 0, exit_code)
        time.sleep(2)
        orphans = processes_mentioning(str(data_root))
        rep.check(f"[{label}] no process still mentions data_root", orphans == [], orphans)
    finally:
        if proc.poll() is None:  # chỉ tiến trình do script này mở
            proc.kill()
            proc.wait(timeout=10)


def run_cli(exe: Path, data_root: Path, *args: str) -> tuple[int, str, str]:
    r = subprocess.run([str(exe), "--mode", "cli", "--data-root", str(data_root), *args], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=900)
    return r.returncode, r.stdout, r.stderr


def replay_vi_en(rep: Report, exe: Path, data_root: Path, work: Path, label: str) -> None:
    wav = sp.splice([sp.VI_WAVS / f"{n}.wav" for n in (0, 1)], work / "vi_smoke.wav")
    request = {"source": {"kind": "file", "device_name": None, "host_api": None, "file_path": str(wav), "realtime_factor": 1.0},
               "direction": {"source_lang": "vi", "target_lang": "en"}, "log_text": True, "tuning": sp.TUNING}
    req = work / "vi_smoke_request.json"
    req.write_text(json.dumps(request), encoding="utf-8")
    rc, out, err = run_cli(exe, data_root, "replay", "--input", str(req))
    try:
        summary = json.loads(out.splitlines()[0])
    except Exception:  # noqa: BLE001
        summary = {}
    ok = rc == 0 and summary.get("ended_reason") == "source_ended" and summary.get("translated_segment_count") == 2 and summary.get("chunks_dropped") == 0
    rep.check(f"[{label}] replay vi->en on installed packs (accented data_root): 2 segments translated", ok,
              {"rc": rc, "summary": {k: summary.get(k) for k in ("ended_reason", "final_segment_count", "translated_segment_count", "chunks_dropped")}, "err": err[-200:]})


# ── chế độ app ─────────────────────────────────────────────────────────────────
def mode_app(args) -> int:
    work = prepare_work(args.work)
    rep = Report()
    target = work / "Thư mục thử có dấu và dấu cách" / "engine"
    refuse_dirty_dirs([target.parent, work / "app_data"], work, args.clean_work)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(args.app_dir, target)
    data_root = work / "app_data"
    for name in ("LiveTranslate.exe", "engine.exe"):
        rep.check(f"{name} present", (target / name).is_file())
    pack = sp.PACKS / "vad-silero-1.0.0.zip"
    rc, out, err = run_cli(target / "engine.exe", data_root, "import-pack", "--archive_path", str(pack))
    rep.check("engine.exe --mode cli import-pack (vad-silero): exit 0", rc == 0, [rc, out[:200], err[-200:]])
    run_window_smoke(rep, target / "LiveTranslate.exe", data_root, ["--data-root", str(data_root)], "LiveTranslate.exe in accented path")
    if rep.all_ok:  # xong sạch: dọn bản sao và dữ liệu thử để lần sau không dừng vì còn dư
        for leftover in (target.parent, data_root):
            if leftover.exists():
                rm_under(leftover, work)
    out_file = args.results or (work / "smoke_app_results.json")
    out_file.write_text(json.dumps({"checks": rep.checks, "ok": rep.all_ok}, indent=1, ensure_ascii=False), encoding="utf-8")
    log(f"smoke app {'PASSED' if rep.all_ok else 'FAILED'}; results: {out_file}")
    return 0 if rep.all_ok else 1


# ── chế độ installer ───────────────────────────────────────────────────────────────
def expected_packs(installer: Path) -> tuple[str, ...]:
    """pack_id của các gói trong bộ cài, đọc từ <bộ cài>.BUILD_INFO.json cạnh nó (do build_installer.py ghi). Thiếu thì dừng, không đoán."""
    info_file = installer.with_name(installer.name + ".BUILD_INFO.json")  # build_installer.py ghi <tên>.exe.BUILD_INFO.json
    if not info_file.is_file():
        raise SystemExit(f"STOP: {info_file} not found; the expected pack list comes from the installer's BUILD_INFO")
    packs = json.loads(info_file.read_text(encoding="utf-8")).get("packs")
    if not packs:
        raise SystemExit(f"STOP: {info_file} has no 'packs'")
    return tuple(p["pack_id"] for p in packs)


def installer_provenance(setup: Path) -> dict:
    """Mốc thời gian và băm của tệp bộ cài ngay trước khi chạy (điều tra N4: tệp mới ghi có đang bị quét/khóa không)."""
    st = setup.stat()
    now = time.time()
    return {"setup": str(setup), "bytes": st.st_size, "mtime_age_s": round(now - st.st_mtime, 1), "ctime_age_s": round(now - st.st_ctime, 1)}


def run_installer(rep: Report, setup: Path, app_dir: Path, data_root: Path, log_file: Path, label: str) -> float:
    cmd = [str(setup), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", f"/DIR={app_dir}", f"/DataRoot={data_root}", f"/LOG={log_file}"]
    rep.info[f"provenance[{label}]"] = installer_provenance(setup)
    t = time.perf_counter()
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=INSTALL_TIMEOUT_S)
    secs = time.perf_counter() - t
    ok = rep.check(f"[{label}] installer exit code 0 ({secs:.0f} s)", r.returncode == 0, [r.returncode, r.stderr[-300:]])
    if not ok:  # giữ đuôi nhật ký Inno của lần hỏng trong kết quả JSON
        rep.info[f"setup_log_tail[{label}]"] = log_file.read_text(encoding="utf-8", errors="replace")[-4000:] if log_file.is_file() else "(no log file written)"
    return secs


def wait_gone(path: Path, seconds: int) -> bool:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if not path.exists():
            return True
        time.sleep(1)
    return not path.exists()


def run_uninstaller(rep: Report, app_dir: Path, label: str, *extra: str) -> None:
    unins, why = find_uninstaller(app_dir)
    if not rep.check(f"[{label}] uninstaller found ({UNINSTALLER_GLOB})", unins is not None, why):
        return
    r = subprocess.run([str(unins), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", *extra], capture_output=True, text=True, timeout=300)
    rep.check(f"[{label}] uninstaller exit code 0", r.returncode == 0, [r.returncode, r.stderr[-200:]])
    rep.check(f"[{label}] install folder removed entirely", wait_gone(app_dir, UNINSTALL_WAIT_S), sorted(listing(app_dir))[:10])


def read_marker(data_root: Path) -> str:
    p = data_root / ".lt_data_root"
    return p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""


def marker_flag(data_root: Path) -> str | None:
    for line in read_marker(data_root).splitlines():
        if line.strip().startswith("created_by_installer="):
            return line.strip().split("=", 1)[1]
    return None


def c2_cases(rep: Report, setup: Path, work: Path, lnk_before: dict, lnk: dict[str, Path]) -> None:
    """P-002b Việc 2.4. Mọi thư mục nằm dưới `work` (có tệp đánh dấu của script), không bao giờ data_root mặc định thật."""
    base = work / "c2"
    base.mkdir(exist_ok=True)

    # (a) /DataRoot không rỗng, có packs\ nhưng KHÔNG có tệp đánh dấu: bị từ chối, không ghi gì
    app_a, data_a = base / "app a" / "Live Translate", base / "data a có dấu"
    (data_a / "packs" / "some-model").mkdir(parents=True)
    (data_a / "packs" / "some-model" / "weights.bin").write_bytes(b"precious model bytes")
    digest_a = tree_digest(data_a)
    r = subprocess.run([str(setup), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", f"/DIR={app_a}", f"/DataRoot={data_a}", f"/LOG={base / 'a.log'}"],
                       capture_output=True, text=True, timeout=INSTALL_TIMEOUT_S)
    rep.check("C2(a) /DataRoot with packs\\ and no marker: installer refuses (exit code != 0)", r.returncode != 0, r.returncode)
    rep.check("C2(a) nothing written: data folder byte-identical, no marker created", tree_digest(data_a) == digest_a and not (data_a / ".lt_data_root").exists())
    rep.check("C2(a) nothing written: no install folder, no uninstall entry", not app_a.exists() and not uninstall_key_exists())
    rep.check("C2(a) setup log says the data root was refused", "Refused data root" in (base / "a.log").read_text(encoding="utf-8", errors="replace")
              if (base / "a.log").is_file() else False)

    # (b) thư mục đã có dữ liệu (một tệp lạ) và tệp đánh dấu =0: gỡ im lặng giữ nguyên từng byte
    app_b, data_b = base / "app b" / "Live Translate", base / "data b có dấu"
    data_b.mkdir(parents=True)
    (data_b / "my_notes.txt").write_text("not ours; an uninstall must never delete this", encoding="utf-8")
    (data_b / ".lt_data_root").write_text("created by the Live Translate installer\ncreated_by_installer=0\n", encoding="utf-8")
    run_installer(rep, setup, app_b, data_b, base / "b.log", "C2(b) install into pre-existing data")
    rep.check("C2(b) marker keeps created_by_installer=0 after install", marker_flag(data_b) == "0", read_marker(data_b))
    rep.check("C2(b) packs were still imported", (data_b / "packs").is_dir() and len(list((data_b / "packs").iterdir())) >= len(EXPECTED_PACKS))
    digest_b = tree_digest(data_b)
    run_uninstaller(rep, app_b, "C2(b) silent uninstall")
    rep.check("C2(b) silent uninstall keeps the data folder byte-identical", tree_digest(data_b) == digest_b)
    rep.check("C2(b) user's own file intact", (data_b / "my_notes.txt").read_text(encoding="utf-8").startswith("not ours"))

    # (c) thư mục do bộ cài tạo (chưa tồn tại lúc cài): gỡ im lặng xóa sạch
    app_c, data_c = base / "app c" / "Live Translate", base / "data c có dấu"
    run_installer(rep, setup, app_c, data_c, base / "c.log", "C2(c) install into a new data folder")
    rep.check("C2(c) marker says created_by_installer=1", marker_flag(data_c) == "1", read_marker(data_c))
    run_uninstaller(rep, app_c, "C2(c) silent uninstall")
    rep.check("C2(c) silent uninstall removed the data folder", wait_gone(data_c, 60), sorted(listing(data_c))[:10])
    rep.check("C2: shortcuts and uninstall entry back to the state before", not uninstall_key_exists() and
              all(path.exists() == lnk_before[key] for key, path in lnk.items()))
    # Inno gỡ cả thư mục cha RỖNG do nó tạo ra (app b, app c): đúng ý, nên chỉ đòi base còn và dữ liệu có sẵn của người dùng còn.
    rep.check("C2: the test base folder and the pre-existing user data were left alone", base.is_dir() and (data_b / "my_notes.txt").is_file())


def shortcuts() -> dict[str, Path]:
    programs = Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
    desktop = Path(powershell("[Environment]::GetFolderPath('Desktop')"))
    return {"start_menu": programs / "Live Translate.lnk", "licenses": programs / "Live Translate - Licenses.lnk", "desktop": desktop / "Live Translate.lnk"}


def mode_installer(args) -> int:
    if sys.platform != "win32":
        raise SystemExit("STOP: Windows only")
    if uninstall_key_exists():
        raise SystemExit("STOP: a real Live Translate install exists for this user (uninstall key present); this smoke would upgrade/remove it")
    global EXPECTED_PACKS
    EXPECTED_PACKS = expected_packs(args.installer)
    stray = processes_mentioning("/SL5=")  # cờ Inno đặt cho tiến trình Setup giai đoạn hai: còn một Setup chạy dở thì hai lần cài giẫm lên nhau (P-009, N4)
    if stray:
        raise SystemExit(f"STOP: an Inno Setup process is still running ({stray}); an overlapping install writes into the same folders and leaves "
                         "extra unins*.exe with empty .dat. Wait for it or end it yourself, then rerun.")
    work = prepare_work(args.work)
    rep = Report()
    rep.info["expected_packs"] = list(EXPECTED_PACKS)
    app_dir, data_root = work / APP_DIR_NAME / "Live Translate", work / DATA_DIR_NAME / "Live Translate dữ liệu"
    refuse_dirty_dirs([app_dir.parent, data_root.parent, work / "c2", work / "tmp"], work, args.clean_work)
    app_dir.parent.mkdir(parents=True, exist_ok=True)
    data_root.parent.mkdir(parents=True, exist_ok=True)
    real_data = Path(os.environ["LOCALAPPDATA"]) / "LiveTranslate"
    real_before = listing(real_data)
    lnk = shortcuts()
    lnk_before = {k: v.exists() for k, v in lnk.items()}
    rep.info["lnk_before"] = lnk_before
    rep.info["real_data_before"] = len(real_before)
    log(f"before: app_dir exists={app_dir.exists()} data_root exists={data_root.exists()} shortcuts={lnk_before} real data entries={len(real_before)}")

    # 1. cài lần đầu
    rep.info["install1_seconds"] = round(run_installer(rep, args.installer, app_dir, data_root, work / "setup1.log", "install 1"), 1)
    for rel in REQUIRED_FILES:
        rep.check(f"installed: {rel}", (app_dir / rel).is_file())
    for name in FORBIDDEN_IN_APP:
        rep.check(f"not installed: {name}", not (app_dir / name).exists())
    packs_dir = data_root / "packs"
    present = sorted(p.name for p in packs_dir.iterdir()) if packs_dir.is_dir() else []
    rep.check("all packs imported into data_root", all(any(n == e or n.startswith(e) for n in present) for e in EXPECTED_PACKS), present)
    rep.check("data_root marker written", (data_root / ".lt_data_root").is_file())
    rep.check("marker says created_by_installer=1 (installer made the folder)", marker_flag(data_root) == "1", read_marker(data_root))
    rep.check("no 'data' folder inside the install folder", not (app_dir / "data").exists())
    rep.check("Windows uninstall entry registered", uninstall_key_exists())
    for key, path in lnk.items():
        rep.check(f"shortcut created: {key}", path.is_file(), str(path))
    info = lnk_info(lnk["start_menu"]) if lnk["start_menu"].is_file() else {}
    rep.info["shortcut"] = info
    rep.check("Start Menu shortcut targets LiveTranslate.exe in the install folder", Path(info.get("target", "")) == app_dir / "LiveTranslate.exe", info)
    rep.check("shortcut passes --data-root (test only)", "--data-root" in info.get("args", ""), info)
    unins, why = find_uninstaller(app_dir)
    rep.check("installed: uninstaller present (unins*.exe, exactly one)", unins is not None, why)
    rep.check("installed: no empty unins*.dat (an empty one means a Setup was cut off mid-install)", not [p.name for p in app_dir.glob("unins*.dat") if p.stat().st_size == 0],
              [(p.name, p.stat().st_size) for p in app_dir.glob("unins*.dat")])
    rep.check("setup log written", (work / "setup1.log").is_file())
    rep.info["install_listing_top"] = sorted(p.name for p in app_dir.iterdir())
    rep.info["data_listing_top"] = sorted(p.name for p in data_root.iterdir())

    # 2. mở từ lối tắt và dùng gói
    args_from_lnk = info.get("args", "")
    run_window_smoke(rep, Path(info.get("target", app_dir / "LiveTranslate.exe")), data_root, ["--data-root", str(data_root)], "from shortcut")
    rep.check("shortcut arguments equal --data-root <data_root>", args_from_lnk == f'--data-root "{data_root}"', args_from_lnk)
    work_tmp = work / "tmp"
    work_tmp.mkdir(exist_ok=True)
    replay_vi_en(rep, app_dir / "engine.exe", data_root, work_tmp, "installed")

    # 3. cài đè: dữ liệu người dùng còn nguyên
    sentinel = data_root / "user_sentinel.txt"
    sentinel.write_text("user setting that an upgrade must not touch", encoding="utf-8")
    before_digest = tree_digest(data_root)
    rep.info["install2_seconds"] = round(run_installer(rep, args.installer, app_dir, data_root, work / "setup2.log", "install 2 (upgrade over)"), 1)
    rep.check("upgrade keeps data_root byte-identical (sentinel, packs, settings, marker value)", tree_digest(data_root) == before_digest)
    rep.check("marker still created_by_installer=1 after upgrade", marker_flag(data_root) == "1", read_marker(data_root))
    rep.check("sentinel intact", sentinel.is_file() and sentinel.read_text(encoding="utf-8").startswith("user setting"))
    rep.check("program files still complete after upgrade", all((app_dir / rel).is_file() for rel in REQUIRED_FILES))
    log2 = (work / "setup2.log").read_text(encoding="utf-8", errors="replace") if (work / "setup2.log").is_file() else ""
    rep.info["skipped_packs_in_upgrade_log"] = log2.count("already in data root: skipped")
    rep.check("upgrade skipped the packs already installed", log2.count("already in data root: skipped") == len(EXPECTED_PACKS))

    # 4. gỡ, giữ dữ liệu
    run_uninstaller(rep, app_dir, "uninstall /KEEPDATA", "/KEEPDATA")
    rep.check("uninstall /KEEPDATA: data_root kept intact", tree_digest(data_root) == before_digest and sentinel.is_file())
    rep.check("uninstall /KEEPDATA: Windows entry removed", not uninstall_key_exists())
    for key, path in lnk.items():
        rep.check(f"uninstall /KEEPDATA: shortcut removed: {key}", not path.exists())

    # 5. cài lại rồi gỡ xóa dữ liệu
    run_installer(rep, args.installer, app_dir, data_root, work / "setup3.log", "install 3 (after keep)")
    rep.check("reinstall finds the kept packs and skips them", (work / "setup3.log").read_text(encoding="utf-8", errors="replace").count("already in data root: skipped") == len(EXPECTED_PACKS))
    run_uninstaller(rep, app_dir, "uninstall (delete data)")
    rep.check("uninstall (delete data): data_root removed", wait_gone(data_root, 60), sorted(listing(data_root))[:10])
    rep.check("uninstall (delete data): Windows entry removed", not uninstall_key_exists())
    for key, path in lnk.items():
        rep.check(f"uninstall (delete data): shortcut removed: {key}", path.exists() == lnk_before[key])
    rep.check("the real %LOCALAPPDATA%\\LiveTranslate was not touched", listing(real_data) == real_before)
    rep.check("the parent folders of the test dirs were left alone (only the two folders removed)", app_dir.parent.is_dir() and data_root.parent.is_dir())

    # 6. P-002b C2: không bao giờ xóa dữ liệu có từ trước
    c2_cases(rep, args.installer, work, lnk_before, lnk)
    rep.check("the real %LOCALAPPDATA%\\LiveTranslate was not touched (after C2 cases)", listing(real_data) == real_before)

    if rep.all_ok:  # xong sạch: dọn thư mục thử để lần sau không dừng vì còn dư
        for leftover in (work / "c2", work / "tmp"):
            if leftover.exists():
                rm_under(leftover, work)
    out_file = args.results or (work / "smoke_installer_results.json")
    out_file.write_text(json.dumps({"checks": rep.checks, "info": rep.info, "ok": rep.all_ok}, indent=1, ensure_ascii=False), encoding="utf-8")
    log(f"smoke installer {'PASSED' if rep.all_ok else 'FAILED'}; results: {out_file}")
    return 0 if rep.all_ok else 1


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(Exception):
            stream.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)
    a = sub.add_parser("app")
    a.add_argument("--app-dir", type=Path, required=True)
    a.add_argument("--work", type=Path, default=DEFAULT_WORK)
    a.add_argument("--results", type=Path, default=None)
    a.add_argument("--clean-work", action="store_true", help="delete leftover test folders under --work (needs the smoke marker)")
    i = sub.add_parser("installer")
    i.add_argument("--installer", type=Path, required=True)
    i.add_argument("--work", type=Path, default=DEFAULT_WORK)
    i.add_argument("--results", type=Path, default=None)
    i.add_argument("--clean-work", action="store_true", help="delete leftover test folders under --work (needs the smoke marker)")
    args = ap.parse_args(argv)
    return mode_app(args) if args.mode == "app" else mode_installer(args)


if __name__ == "__main__":
    sys.exit(main())
