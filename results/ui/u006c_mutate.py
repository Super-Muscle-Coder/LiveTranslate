"""Temporary mutations (a)-(i) of plan U-006c Việc 6.3: edit, run the whole vitest suite, record the failing tests, restore the file."""
import json
import re
import subprocess
import sys

UI = r"E:\LiveTranslate\ui"
MUTATIONS = [
    ("a", "bars lit without speech", r"src\screens\pages\session\use_speech_activity.ts", "return enabled && active", "return enabled"),
    (
        "b",
        "stop sentence with the count comes back on screen",
        r"src\screens\pages\session\SessionPage.tsx",
        "<OperationNotice result={page.stopResult} okMessage={null}",
        "<OperationNotice result={page.stopResult} okMessage={page.stopResult !== null && page.stopResult.kind === 'ok' ? page.stopResult.view.text : null}",
    ),
    ("c", "box-shadow in a keyframe", r"src\kit\components\RecordButton\RecordButton.module.css", "    transform: scale(var(--scale-wave));\n", "    transform: scale(var(--scale-wave));\n    box-shadow: none;\n"),
    ("d", "an animated class missing from the reduced-motion block", r"src\kit\components\RecordButton\RecordButton.module.css", "  .nosound {\n    animation: none;\n  }\n\n", ""),
    ("e", "old words replay when a sentence is corrected", r"src\kit\components\SubtitleLine\SubtitleLine.tsx", "chunks: text === '' ? [] : [{ id: base, text, fresh: false }]", "chunks: text === '' ? [] : [{ id: base, text, fresh: true }]"),
    ("f", "stable_prefix_chars not split", r"src\logic\workflows\show_subtitles\services.ts", "const stable = Math.min(line.stableChars, chars.length)", "const stable = chars.length"),
    (
        "g",
        "rms_dbfs not clamped",
        r"src\logic\workflows\choose_session\services.ts",
        "Math.min(1, Math.max(0, (rms - cfg.meterFloorDbfs) / (0 - cfg.meterFloorDbfs)))",
        "((rms - cfg.meterFloorDbfs) / (0 - cfg.meterFloorDbfs))",
    ),
    ("h", "nosound does not end on mic_recovered", r"src\logic\workflows\show_subtitles\services.ts", "else if (notice.code === 'mic_recovered') micTrouble = null", "else if (notice.code === 'mic_recovered') micTrouble = micTrouble"),
    ("i", "the log takes tentative text too", r"src\screens\shared\SubtitleBoard.tsx", "lines.filter((line) => line.sourceFinal)", "lines.filter(() => true)"),
    ("j", "a poor-microphone line that is not cleared when the session ends", r"src\logic\workflows\show_subtitles\services.ts", "      phase = 'ended'\n      lowQuality = null\n", "      phase = 'ended'\n"),
    ("k", "preview frame with a fixed low height", r"src\kit\components\PreviewFrame\PreviewFrame.module.css", "  max-block-size: var(--size-preview-max);\n", "  block-size: var(--size-touch-min);\n"),
    ("l", "no second focus request in the lost-connection dialog", r"src\kit\components\AlertDialog\AlertDialog.tsx", "button.ownerDocument.activeElement !== button", "false"),
    ("m", "the preview frame without its theme background (V5)", r"src\kit\components\SubtitleStage\SubtitleStage.module.css", "  background: var(--color-surface-raised);" + chr(10), ""),
    ("n", "the dialog does not watch focusout (V6)", r"src\kit\components\AlertDialog\AlertDialog.tsx", "doc.addEventListener('focusout', onFocusOut, true)", "void onFocusOut"),
    ("o", "the dialog never claims the focus again after mount (V6)", r"src\kit\components\AlertDialog\AlertDialog.tsx", "      if (!dialogHasFocus()) button.focus()" + chr(10), "      void dialogHasFocus" + chr(10)),
    ("p", "the poor-microphone sentence long again (V7)", r"src\logic\workflows\show_subtitles\configs.ts", "'Micro có vẻ chất lượng thấp. Thử micro có dây.'", "'Micro có vẻ chất lượng thấp (thường gặp ở tai nghe Bluetooth). Nên dùng micro có dây hoặc micro của máy.'"),
]

LF = chr(10)
CR = chr(13) + chr(10)  # the files of the working tree have CRLF line ends
only = sys.argv[1:]
results = {}
for key, name, rel, old, new in MUTATIONS:
    if only and key not in only:
        continue
    path = UI + "\\" + rel
    original = open(path, encoding="utf8", newline="").read()
    if old not in original and CR in original:
        old, new = old.replace(LF, CR), new.replace(LF, CR)
    if old not in original:
        results[key] = {"name": name, "error": "pattern not found"}
        continue
    open(path, "w", encoding="utf8", newline="").write(original.replace(old, new, 1))
    try:
        out = subprocess.run("npx vitest run", cwd=UI, shell=True, capture_output=True, text=True, encoding="utf8", errors="replace").stdout
    finally:
        open(path, "w", encoding="utf8", newline="").write(original)
    clean = re.sub(r"\x1b\[[0-9;]*m", "", out)
    failed = sorted(set(re.findall(r"^\s*×\s+(.+?)\s+\d+ms\s*$", clean, re.M)))
    summary = re.findall(r"Tests +(.+)", clean)
    results[key] = {"name": name, "tests": summary[-1] if summary else "?", "red": failed, "red_count": len(failed)}
    print(key, json.dumps(results[key]), flush=True)
json.dump(results, open(UI + "\\..\\results\\ui\\u006c_mutate_results.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
