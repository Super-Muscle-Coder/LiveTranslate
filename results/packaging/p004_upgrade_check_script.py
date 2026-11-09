import sys
sys.stdout.reconfigure(encoding="utf-8")
import subprocess, datetime, winreg
from pathlib import Path
sys.path.insert(0, r"E:\LiveTranslate\packaging")
import smoke_installer as s

def ts(msg): print(f"[{datetime.datetime.now():%H:%M:%S}] {msg}", flush=True)
def count_entries():
    n = 0
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Uninstall") as k:
        i = 0
        while True:
            try: name = winreg.EnumKey(k, i)
            except OSError: break
            i += 1
            try:
                with winreg.OpenKey(k, name) as sk:
                    if winreg.QueryValueEx(sk, "DisplayName")[0] == "Live Translate": n += 1
            except OSError: pass
    return n
def version():
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, s.UNINSTALL_KEY) as sk:
        return winreg.QueryValueEx(sk, "DisplayVersion")[0]

B = Path(r"E:\LiveTranslate_build\p002")
old, new = B / "LiveTranslate-Setup-9e9f46e-20261102.exe", B / "LiveTranslate-Setup-1373a82-20261109.exe"
work = B / "run_smoke"
app, data = work / "upgrade_app" / "Live Translate", work / "upgrade_data"
lnk = s.shortcuts()
old_lnk = lnk["licenses"].with_name("Live Translate - Giấy phép.lnk")
rep = s.Report()
ts("start; shortcuts before: " + str({k: p.exists() for k, p in lnk.items()}) + f" old_lnk={old_lnk.exists()} entries={count_entries()} app={app.exists()} data={data.exists()}")
ts("RESUME 2: the upgrade install (09:13:11, exit 0) already happened; my script crashed printing a non-ASCII check name under python -I; continuing with the post-upgrade checks on that state")
ts(f"after upgrade: version={version()} entries={count_entries()}")
rep.check("version is now 2.0.0", version() == "2.0.0", version())
rep.check("exactly one Windows uninstall entry named Live Translate", count_entries() == 1, count_entries())
u, why = s.find_uninstaller(app)
rep.check("exactly one unins*.exe in install folder", u is not None, why)
rep.check("old shortcut 'Live Translate - Giấy phép.lnk' removed", not old_lnk.exists())
rep.check("new shortcut 'Live Translate - Licenses.lnk' present", lnk["licenses"].exists())
rep.check("start menu and desktop shortcuts still present", lnk["start_menu"].exists() and lnk["desktop"].exists())
for f in s.REQUIRED_FILES: rep.check(f"installed: {f}", (app / f).is_file())
notices = (app / "THIRD_PARTY_NOTICES.txt").read_text(encoding="utf-8", errors="replace")
rep.check("THIRD_PARTY_NOTICES is the English one", "RUNTIME COMPONENTS" in notices and "GÓI NGÔN NGỮ" not in notices)
ts("launch LiveTranslate.exe"); s.run_window_smoke(rep, app / "LiveTranslate.exe", data, ["--data-root", str(data)], "upgraded app")
if not rep.all_ok:
    ts("FAILED before uninstall; leaving everything in place"); sys.exit(4)
ts("uninstall (silent, delete data)"); s.run_uninstaller(rep, app, "uninstall after upgrade")
ts(f"after uninstall: entries={count_entries()} shortcuts={ {k: p.exists() for k, p in lnk.items()} } data_exists={data.exists()}")
rep.check("after uninstall: no uninstall entry and no shortcuts", not s.uninstall_key_exists() and not any(p.exists() for p in lnk.values()) and not old_lnk.exists())
rep.check("after uninstall: data root removed (created_by_installer=1)", not data.exists(), sorted(p.name for p in data.glob('*'))[:5] if data.exists() else None)
ts("upgrade check " + ("PASSED" if rep.all_ok else "FAILED"))
sys.exit(0 if rep.all_ok else 1)
