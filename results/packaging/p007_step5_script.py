"""P-007 steps 5-6: install 4.0.0, over-install 4.0.1 (silent), check; theme check; then uninstall. Every check prints OK/FAIL."""
import json, subprocess, winreg, re, sys, hashlib
from pathlib import Path

OLD = Path(r"E:\LiveTranslate_build\p002\LiveTranslate-Setup-c40092c-20261118.exe")
NEW = Path(r"E:\LiveTranslate_build\p002\LiveTranslate-Setup-9f9f53e-20261119-2.exe")
BASE = Path(r"E:\LiveTranslate_build\p002\run_smoke\p007_overinstall")
APP, DATA, TMP = BASE / "app", BASE / "data", BASE / "tmp"
KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\{6D3B1C52-7A41-4E8B-9F0A-2C5E8B71D4A3}_is1"
REPO_DIST = Path(r"E:\LiveTranslate\ui\dist")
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


def tree_hash(root):
    h = hashlib.sha256()
    for f in sorted(p for p in root.rglob("*") if p.is_file()):
        h.update(f.relative_to(root).as_posix().encode())
        h.update(hashlib.sha256(f.read_bytes()).digest())
    return h.hexdigest()


def main():
    chk("no install present before", entry() is None and not APP.exists(), entry())
    BASE.mkdir(parents=True, exist_ok=True)
    install(OLD, "old 4.0.0")
    e = entry()
    chk("4.0.0: one uninstall entry, DisplayVersion 4.0.0", e is not None and e["DisplayVersion"] == "4.0.0" and uninstall_keys() == 1, [e, uninstall_keys()])
    sentinel = DATA / "user_sentinel.txt"
    sentinel.write_text("user file", encoding="utf-8")
    install(NEW, "new 4.0.1")
    e = entry()
    chk("after over-install: ONE uninstall entry (registry keys)", uninstall_keys() == 1, uninstall_keys())
    chk("after over-install: DisplayVersion 4.0.1", e is not None and e["DisplayVersion"] == "4.0.1", e)
    unins = sorted(p.name for p in APP.glob("unins*.exe"))
    chk("exactly one unins*.exe", len(unins) == 1, unins)
    chk("LiveTranslate.exe and engine.exe present", (APP / "LiveTranslate.exe").is_file() and (APP / "engine.exe").is_file())
    bi = json.loads((APP / "BUILD_INFO.json").read_text(encoding="utf-8"))
    chk("BUILD_INFO app_version 4.0.1", bi.get("app_version") == "4.0.1", bi.get("app_version"))
    p_new = packs()
    print("packs after 4.0.1:", p_new)
    want = {"vad-silero": "1.0.0", "asr-vi-zipformer": "1.0.0", "asr-en-parakeet": "1.0.0", "mt-envit5": "1.1.0", "asr-ru-vosk": "1.0.0",
            "mt-opus-en-ru": "1.0.0", "mt-opus-ru-en": "1.0.0"}
    chk("all 7 packs present with expected versions", p_new == want, p_new)
    chk("user file intact", sentinel.is_file() and sentinel.read_text(encoding="utf-8") == "user file")
    # step 6 (file level): installed UI is the U-017 build
    inst_dist = APP / "ui" / "dist"
    chk("installed ui/dist tree == BUILD_INFO ui_dist_tree_sha256 == repo ui/dist",
        tree_hash(inst_dist) == bi.get("ui_dist_tree_sha256") == tree_hash(REPO_DIST), [tree_hash(inst_dist), bi.get("ui_dist_tree_sha256")])
    css = "\n".join(f.read_text(encoding="utf-8") for f in (inst_dist / "assets").glob("*.css")).lower()
    chk("installed CSS has U-017 tokens (smoke #020202, navy #0f1b2d, ivory #fffdf6)", all(t in css for t in ("#020202", "#0f1b2d", "#fffdf6")))
    # vi -> en translation on the installed build
    TMP.mkdir(exist_ok=True)
    sents = ["Năm hạng mục còn lại đều liên quan đến cổng thanh toán.", "Vậy là kịp trước hạn đóng băng mã nguồn vào thứ Năm."]
    order = {"direction": {"source_lang": "vi", "target_lang": "en"}, "mt_threads": 2, "sentences": sents, "output_path": str(TMP / "out.json")}
    (TMP / "in.json").write_text(json.dumps(order, ensure_ascii=False), encoding="utf-8")
    r = subprocess.run([str(APP / "engine.exe"), "--mode", "cli", "--data-root", str(DATA), "translate-text", "--input", str(TMP / "in.json")],
                       capture_output=True, text=True, encoding="utf-8", timeout=900)
    chk("vi->en translate-text rc 0", r.returncode == 0, [r.returncode, r.stderr[-300:]])
    if r.returncode == 0:
        res = json.loads((TMP / "out.json").read_text(encoding="utf-8"))
        for it in res["items"]:
            print("  src:", it["source"], "\n  dst:", it["translation"])
        chk("vi->en uses mt-envit5, non-empty Latin output", res["pack_ids"] == ["mt-envit5"] and all(it["translation"].strip() and re.search("[A-Za-z]", it["translation"]) for it in res["items"]), res["pack_ids"])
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
