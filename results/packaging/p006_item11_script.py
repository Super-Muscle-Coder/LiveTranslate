"""P-006 item 11: install 3.0.0, over-install 4.0.0 (silent), check; then uninstall. Every check prints OK/FAIL."""
import json, subprocess, winreg, re
from pathlib import Path

OLD = Path(r"E:\LiveTranslate_build\p002\LiveTranslate-Setup-5ab7fc9-20261115.exe")
NEW = Path(r"E:\LiveTranslate_build\p002\LiveTranslate-Setup-c40092c-20261118.exe")
BASE = Path(r"E:\LiveTranslate_build\p002\run_smoke\p006_overinstall")
APP, DATA, TMP = BASE / "app", BASE / "data", BASE / "tmp"
KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\{6D3B1C52-7A41-4E8B-9F0A-2C5E8B71D4A3}_is1"
FL = Path(r"E:\LiveTranslateData\public\flores200\flores200_dataset\devtest")
fails = 0


def chk(name, ok, detail=""):
    global fails
    fails += 0 if ok else 1
    print(("OK   " if ok else "FAIL ") + name + ("" if ok else f" -- {detail}"), flush=True)


def entry():
    try:
        k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY)
    except OSError:
        return None
    v = {n: winreg.QueryValueEx(k, n)[0] for n in ("DisplayVersion", "DisplayName")}
    winreg.CloseKey(k)
    return v


def uninstall_keys():
    n = 0
    k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Uninstall")
    i = 0
    while True:
        try:
            name = winreg.EnumKey(k, i)
        except OSError:
            break
        i += 1
        if "6D3B1C52" in name.upper():
            n += 1
    return n


def install(exe, label):
    r = subprocess.run([str(exe), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", f"/DIR={APP}", f"/DataRoot={DATA}",
                        f"/LOG={BASE / ('setup_' + label + '.log')}"], timeout=1800)
    chk(f"[{label}] installer exit code 0", r.returncode == 0, r.returncode)


def packs():
    out = {}
    for p in sorted(q for q in (DATA / "packs").iterdir() if not q.name.startswith(".")):
        m = json.loads((p / "manifest.json").read_text(encoding="utf-8-sig"))
        out[m["pack_id"]] = m["version"]
    return out


def main():
    chk("no install present before", entry() is None and not APP.exists(), entry())
    BASE.mkdir(parents=True, exist_ok=True)
    install(OLD, "old 3.0.0")
    e = entry()
    chk("3.0.0: one uninstall entry, DisplayVersion 3.0.0", e is not None and e["DisplayVersion"] == "3.0.0" and uninstall_keys() == 1, [e, uninstall_keys()])
    p_old = packs()
    print("packs after 3.0.0:", p_old)
    chk("3.0.0 has no Russian pack", not any("ru" in k for k in p_old), p_old)
    sentinel = DATA / "user_sentinel.txt"
    sentinel.write_text("user file", encoding="utf-8")
    install(NEW, "new 4.0.0")
    e = entry()
    chk("after over-install: ONE uninstall entry (registry keys)", uninstall_keys() == 1, uninstall_keys())
    chk("after over-install: DisplayVersion 4.0.0", e is not None and e["DisplayVersion"] == "4.0.0", e)
    unins = sorted(p.name for p in APP.glob("unins*.exe"))
    chk("exactly one unins*.exe", len(unins) == 1, unins)
    chk("LiveTranslate.exe and engine.exe present", (APP / "LiveTranslate.exe").is_file() and (APP / "engine.exe").is_file())
    bi = json.loads((APP / "BUILD_INFO.json").read_text(encoding="utf-8"))
    chk("BUILD_INFO app_version 4.0.0", bi.get("app_version") == "4.0.0", bi.get("app_version"))
    p_new = packs()
    print("packs after 4.0.0:", p_new)
    want = {"vad-silero": "1.0.0", "asr-vi-zipformer": "1.0.0", "asr-en-parakeet": "1.0.0", "mt-envit5": "1.1.0", "asr-ru-vosk": "1.0.0",
            "mt-opus-en-ru": "1.0.0", "mt-opus-ru-en": "1.0.0"}
    chk("all 7 packs present with expected versions", p_new == want, p_new)
    chk("Russian packs present", all(k in p_new for k in ("asr-ru-vosk", "mt-opus-en-ru", "mt-opus-ru-en")))
    chk("user file intact", sentinel.is_file() and sentinel.read_text(encoding="utf-8") == "user file")
    log = (BASE / "setup_new 4.0.0.log").read_text(encoding="utf-8", errors="replace")
    print("log: skipped =", log.count("already in data root: skipped"), "imported lines =", len(re.findall(r"Pack \S+ imported", log)))
    # app starts: reuse the window check via the engine CLI (replay-free): a translation en->ru on the installed build
    TMP.mkdir(exist_ok=True)
    sents = [(FL / "eng_Latn.devtest").read_text(encoding="utf-8").splitlines()[i] for i in (24, 149)]
    order = {"direction": {"source_lang": "en", "target_lang": "ru"}, "mt_threads": 2, "sentences": sents, "output_path": str(TMP / "out.json")}
    (TMP / "in.json").write_text(json.dumps(order, ensure_ascii=False), encoding="utf-8")
    r = subprocess.run([str(APP / "engine.exe"), "--mode", "cli", "--data-root", str(DATA), "translate-text", "--input", str(TMP / "in.json")],
                       capture_output=True, text=True, encoding="utf-8", timeout=900)
    chk("en->ru translate-text rc 0", r.returncode == 0, [r.returncode, r.stderr[-300:]])
    if r.returncode == 0:
        res = json.loads((TMP / "out.json").read_text(encoding="utf-8"))
        for it in res["items"]:
            print("  src:", it["source"], "\n  dst:", it["translation"])
        chk("en->ru uses mt-opus-en-ru and output is Cyrillic", res["pack_ids"] == ["mt-opus-en-ru"] and all(re.search("[\u0400-\u04FF]", it["translation"]) for it in res["items"]), res["pack_ids"])
    # app launches: reuse the smoke's window check (window appears, port, GET / 200, GET /settings 401, WM_CLOSE exit 0)
    import sys
    sys.path.insert(0, r"E:\LiveTranslate\packaging")
    import smoke_installer as si

    class Shim:
        info = {}

        def check(self, name, ok, detail=""):
            chk(name, bool(ok), detail)
            return bool(ok)

    si.run_window_smoke(Shim(), APP / "LiveTranslate.exe", DATA, ["--data-root", str(DATA)], "over-installed app")
    u = APP / unins[0] if unins else None
    if u:
        subprocess.run([str(u), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"], timeout=300)
    chk("after uninstall: no entry", entry() is None and uninstall_keys() == 0, entry())
    print("TOTAL FAIL:", fails)


main()
