# U-007c bites: each mutation edits real code, runs the whole vitest suite, expects RED, restores the file.
# Run from E:\LiveTranslate\ui:  py -3.11 ..\results\ui\u007c_mutate.py   (writes u007c_mutate_results.json next to it)
import json, pathlib, re, subprocess, sys
UI = pathlib.Path.cwd()
OUT = UI.parent / "results" / "ui" / "u007c_mutate_results.json"
M = [
 ("1a the button asks for the hidden packs page again", "src/screens/pages/session/use_session_setup.ts", "goTo(PAGE_KEYS.settings, PAGE_SECTIONS.settingsAdvanced)", "goTo(PAGE_KEYS.packs)"),
 ("1b the button is shown only when the packs page is on (never)", "src/screens/pages/session/SessionPage.tsx", "isEnabled(PAGE_KEYS.settings)", "isEnabled(PAGE_KEYS.packs)"),
 ("1c Settings ignores the section it was asked to open", "src/screens/pages/settings/SettingsPage.tsx", "defaultOpen={requestedSection === PAGE_SECTIONS.settingsAdvanced}", "defaultOpen={false}"),
 ("1d the app root keeps the section after a menu switch", "src/screens/app_root.tsx", "setRequestedSection(section)", "setRequestedSection((previous) => section ?? previous)"),
 ("3  English writes 'recognised' again", "src/logic/shared/i18n/texts_en.ts", "The recognized text", "The recognised text"),
 ("4a the plural token is ignored (always the second form)", "src/logic/shared/i18n/translator.ts", "return Number(value) === 1 ? one : other", "return other"),
 ("4b diag.files is written for many only", "src/logic/shared/i18n/texts_en.ts", '"diag.files": "{count} {count|file|files}"', '"diag.files": "{count} files"'),
]
only = sys.argv[1] if len(sys.argv) > 1 else ""
res = []
for name, path, old, new in M:
    if only and not name.startswith(only):
        continue
    p = UI / path
    orig = p.read_text(encoding="utf-8")
    if old not in orig:
        sys.exit(f"{name}: text not found in {path}")
    p.write_text(orig.replace(old, new, 1), encoding="utf-8", newline="")
    try:
        r = subprocess.run("npx vitest run", shell=True, capture_output=True, text=True, cwd=UI, encoding="utf-8", errors="replace")
    finally:
        p.write_text(orig, encoding="utf-8", newline="")
    out = re.sub(r"\x1b\[[0-9;]*m", "", r.stdout + r.stderr)
    m = re.search(r"Tests\s+(?:(\d+) failed \| )?(\d+) passed", out)
    failed = int(m.group(1) or 0) if m else -1
    first = next((l.strip() for l in out.splitlines() if "FAIL" in l), "")
    res.append({"bite": name, "file": path, "result": "RED" if r.returncode != 0 else "GREEN (not caught!)", "failed_tests": failed, "first_red": first[:200]})
    print(res[-1], flush=True)
if not only:
    OUT.write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
