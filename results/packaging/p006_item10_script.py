"""P-006 item 10: fresh install of the 4.0.0 installer into a test folder, list packs, translate 5 directions, uninstall."""
import json, subprocess, sys, winreg, re
from pathlib import Path

NEW = Path(r"E:\LiveTranslate_build\p002\LiveTranslate-Setup-c40092c-20261118.exe")
BASE = Path(r"E:\LiveTranslate_build\p002\run_smoke\p006_item10")
APP, DATA, TMP = BASE / "app", BASE / "data", BASE / "tmp"
KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\{6D3B1C52-7A41-4E8B-9F0A-2C5E8B71D4A3}_is1"
FL = Path(r"E:\LiveTranslateData\public\flores200\flores200_dataset\devtest")


def has_entry():
    try:
        winreg.CloseKey(winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY)); return True
    except OSError:
        return False


def flores(lang, idx):
    name = {"en": "eng_Latn", "ru": "rus_Cyrl", "vi": "vie_Latn"}[lang]
    return (FL / f"{name}.devtest").read_text(encoding="utf-8").splitlines()[idx]


def translate(tag, src, dst, sentences):
    TMP.mkdir(parents=True, exist_ok=True)
    out = TMP / f"{tag}_out.json"
    order = {"direction": {"source_lang": src, "target_lang": dst}, "mt_threads": 2, "sentences": sentences, "output_path": str(out)}
    inp = TMP / f"{tag}_in.json"
    inp.write_text(json.dumps(order, ensure_ascii=False), encoding="utf-8")
    r = subprocess.run([str(APP / "engine.exe"), "--mode", "cli", "--data-root", str(DATA), "translate-text", "--input", str(inp)],
                       capture_output=True, text=True, encoding="utf-8", timeout=900)
    print(f"[{tag}] {src}->{dst} rc={r.returncode}")
    if r.returncode != 0:
        print(r.stdout[-500:], r.stderr[-500:]); return None
    res = json.loads(out.read_text(encoding="utf-8"))
    print("  pack_ids", res["pack_ids"])
    for it in res["items"]:
        print(f"  src : {it['source']}\n  dst : {it['translation']}")
    return res


def main():
    already = (APP / "engine.exe").is_file() and has_entry()  # the install from the previous attempt of this script
    assert already or not has_entry(), "a Live Translate install already exists: stop"
    BASE.mkdir(parents=True, exist_ok=True)
    cmd = [str(NEW), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", f"/DIR={APP}", f"/DataRoot={DATA}", f"/LOG={BASE / 'setup.log'}"]
    r = subprocess.run(["cmd", "/c", "exit 0"]) if already else subprocess.run(cmd, timeout=1800)
    print("install rc", r.returncode, "unins:", sorted(p.name for p in APP.glob("unins*")))
    for p in sorted(q for q in (DATA / "packs").iterdir() if not q.name.startswith(".")):
        m = json.loads((p / "manifest.json").read_text(encoding="utf-8-sig"))
        print("pack", p.name, m["pack_id"], m["version"], m["kind"])
    print("BUILD_INFO app_version", json.loads((APP / "BUILD_INFO.json").read_text(encoding="utf-8")).get("app_version"))
    vi_gloss = []
    for line in Path(r"E:\LiveTranslate_work\script\eval_sentences.jsonl").read_text(encoding="utf-8").splitlines():
        d = json.loads(line)
        if d["sentence_id"] in ("t1-01-4", "t1-17-3"):
            vi_gloss.append((d["sentence_id"], d["text"]))
    print("glossary sentence ids", [i for i, _ in vi_gloss])
    translate("vi_en_gloss", "vi", "en", [t for _, t in vi_gloss])
    translate("vi_ru_gloss", "vi", "ru", [t for _, t in vi_gloss])
    translate("en_vi", "en", "vi", [flores("en", 24), flores("en", 149)])
    res = translate("en_ru", "en", "ru", [flores("en", 24), flores("en", 149)])
    translate("ru_en", "ru", "en", [flores("ru", 24), flores("ru", 149)])
    if res:
        cyr = all(re.search("[\u0400-\u04FF]", it["translation"]) for it in res["items"])
        print("en->ru Cyrillic:", cyr)
    # uninstall
    u = sorted(APP.glob("unins*.exe"))[0]
    subprocess.run([str(u), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"], timeout=300)
    print("after uninstall: entry present =", has_entry())


main()
