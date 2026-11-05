#!/usr/bin/env python3
# U-007b Việc 6.2: deliberate bites. Each one changes real source, runs the whole vitest suite, records which tests went red, and restores the file
# (from the bytes read before the change). Run from the repository root:  python3 results/ui/u007b_mutate.py
import json, re, subprocess, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
UI = ROOT / 'ui'
S = 'src/logic/workflows/choose_session/services.ts'
SUB = 'src/logic/workflows/show_subtitles/services.ts'
MUTATIONS = [
 ('(a) Space may pick a language that is not ready', [(S, "if (candidate === undefined || !candidate.ready) continue", "if (candidate === undefined) continue"), (S, "      if (!lane.ready) return rejectInput({ laneId: 'not_in_list' })\n", "")]),
 ('(b) a number key picks a locked language', [(S, "const lane = currentLanes === null || currentLanes.length < 2 ? undefined : currentLanes[position - 1]\n        if (lane === undefined || !lane.ready) return Promise.resolve(unchanged())", "const lane = currentLanes === null || currentLanes.length < 2 ? undefined : currentLanes[position - 1]\n        if (lane === undefined) return Promise.resolve(unchanged())"), (S, "      if (!lane.ready) return rejectInput({ laneId: 'not_in_list' })\n", "")]),
 ('(c) pressing the language heard does not switch everything off', [(S, "return switchTo(lane.lane_id === currentActiveLane ? null : lane.lane_id)\n      })\n    },\n\n    // The N-th", "return switchTo(lane.lane_id)\n      })\n    },\n\n    // The N-th")]),
 ('(d) the board is ordered by arrival, not by when a sentence began', [(SUB, "    let i = lines.length\n    while (i > 0 && before(line, lines[i - 1] as LineState)) i -= 1\n    lines.splice(i, 0, line)", "    lines.push(line)")]),
 ('(e) the copy holds tentative text', [(SUB, "const settled = lines.filter((l) => l.sourceFinal && l.sourceText !== '')\n    if (readLanguage", "const settled = lines.filter((l) => l.sourceText !== '')\n    if (readLanguage")]),
 ('(f) the copy writes the clock wrongly', [(SUB, "return `${twoDigits(hours)}:${twoDigits(minutes)}:${twoDigits(seconds)}`", "return `${twoDigits(hours)}.${twoDigits(minutes)}.${twoDigits(seconds)}`")]),
 ('(g) read_language is ignored (the board and the page)', [(SUB, "    if (readLanguage !== null) {\n      if (line.sourceLang === readLanguage", "    if (false as boolean) {\n      if (line.sourceLang === readLanguage"), ('src/screens/pages/session/use_read_language.ts', "chooseSession.readLanguageView(saved, language)", "chooseSession.readLanguageView(null, language)")]),
 ('(h) the keys also work while the focus is in a text box', [('src/screens/pages/session/listen_keys.ts', "  if (element !== null && element.closest(OWN_KEYS) !== null) return null\n", "")]),
 ('(i) the wait for the stop is 30 s (shorter than the engine flush)', [('src/logic/workflows/choose_session/configs.ts', "const ENGINE_STOP_FLUSH_MS = 60000", "const ENGINE_STOP_FLUSH_MS = 15000")]),
 ('(j) a page opened again (or a connection back) loses the state of the languages', [(S, "currentLanes = withEarlyReady(state.data.current.session_id, state.data.current.lanes)\n        currentActiveLane = state.data.current.active_lane_id", "currentLanes = null\n        currentActiveLane = null"), (S, "setRunning(state.data.current.session_id, state.data.current.lanes, state.data.current.active_lane_id, state.data.current.log_text)\n      } else setStopped()", "setRunning(state.data.current.session_id, null, null, state.data.current.log_text)\n      } else setStopped()")]),
 ('(k) a Vietnamese sentence outside the dictionary (a screen attribute)', [('src/screens/pages/session/SessionPage.tsx', "<Heading text={t('session.heading')} visuallyHidden />", '<Heading text="Mở phiên dịch" visuallyHidden />')]),
 ('(k2) a Vietnamese sentence outside the dictionary (a logic string)', [(S, "export function createChooseSessionServices(", "const STRAY = 'Chữ rời'\nvoid STRAY\nexport function createChooseSessionServices(")]),
]
def run():
    p = subprocess.run(['npx', 'vitest', 'run', '--reporter=json'], cwd=UI, capture_output=True, text=True)
    out = p.stdout
    start = out.find('{')
    try:
        data = json.loads(out[start:])
    except Exception:
        return {'error': (p.stdout + p.stderr)[-500:]}
    failed = []
    for f in data.get('testResults', []):
        for t in f.get('assertionResults', []):
            if t.get('status') == 'failed':
                failed.append(f"{pathlib.Path(f['name']).name} > {t.get('fullName','')[:110]}")
    return {'passed': data.get('numPassedTests'), 'failed': data.get('numFailedTests'), 'total': data.get('numTotalTests'), 'red': failed}
results = []
only = sys.argv[1:] 
for name, edits in MUTATIONS:
    if only and not any(name.startswith(o) for o in only):
        continue
    originals = {}
    ok = True
    for rel, old, new in edits:
        path = UI / rel
        if rel not in originals:
            originals[rel] = path.read_bytes()
        text = path.read_text(encoding='utf-8')
        if old not in text:
            ok = False
            results.append({'mutation': name, 'error': f'old text not found in {rel}'})
            break
        path.write_text(text.replace(old, new, 1), encoding='utf-8', newline='')
    try:
        if ok:
            r = run()
            r['mutation'] = name
            r['verdict'] = 'RED' if (r.get('failed') or 0) > 0 else 'NOT DETECTED'
            results.append(r)
            print(json.dumps({k: (v if k != 'red' else v[:3]) for k, v in r.items()}, ensure_ascii=False), flush=True)
    finally:
        for rel, data in originals.items():
            (UI / rel).write_bytes(data)
(ROOT / 'results/ui/u007b_mutate_results.json').write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding='utf-8')
