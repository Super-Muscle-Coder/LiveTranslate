# U-007c Viec 2: repeat the whole u007b_listen test file 40 times in one vitest run (560 tests) and run that 3 times.
# Run from E:\LiveTranslate\ui:  py -3.11 ..\results\ui\u007c_repro_space.py [passive]
# With "passive" the PageKeys listener is attached in a passive effect (the code before U-007c) - the control run.
import pathlib, re, subprocess, sys
UI = pathlib.Path.cwd()
T = UI / "src/screens/pages/session/tests"
K = UI / "src/kit/components/PageKeys/PageKeys.tsx"
src = (T / "u007b_listen.test.tsx").read_text(encoding="utf-8")
i = src.index("describe('the language buttons'")
body = src[i:].replace("describe('", "describe(`R${n} ").replace("', () =>", "`, () =>")
tmp = T / "tmp_repro.test.tsx"
tmp.write_text(src[:i] + "for (let n = 0; n < 40; n++) {\n" + body + "\n}\n", encoding="utf-8")
fixed = K.read_text(encoding="utf-8")
try:
    if "passive" in sys.argv:
        K.write_text(fixed.replace("useLayoutEffect", "useEffect"), encoding="utf-8", newline="")
    for run in (1, 2, 3):
        r = subprocess.run("npx vitest run src/screens/pages/session/tests/tmp_repro.test.tsx", shell=True, capture_output=True, text=True, cwd=UI, encoding="utf-8", errors="replace")
        out = re.sub(r"\x1b\[[0-9;]*m", "", r.stdout + r.stderr)
        print(run, re.search(r"Tests .*", out).group(0).strip(), flush=True)
finally:
    K.write_text(fixed, encoding="utf-8", newline="")
    tmp.unlink()
