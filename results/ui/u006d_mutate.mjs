// U-006d Viec 5.2: bite tests. Each mutation edits one source file in place, runs the screens and choose_session tests,
// records how many tests went red, and puts the file back (from a copy kept in memory, written back in `finally`).
// Run from ui/:  node ../results/ui/u006d_mutate.mjs
import { execFileSync } from 'node:child_process'
import { readFileSync, writeFileSync } from 'node:fs'

const S = 'src/screens/pages/session/'
const mutations = [
  ['a', 'start() clears the probe again (probe := null on every start result)', S + 'mic_access.ts',
    "return { probe: event.result.kind === 'ok' ? null : facts.probe, start: event.result }", 'return { probe: null, start: event.result }'],
  ['b', 'a probe that opens does not end a start refused by the microphone', S + 'mic_access.ts',
    "const start = probeOpened(event.result) && startFailedOnMic(facts.start) ? null : facts.start", 'const start = facts.start'],
  ['c', 'a second microphone card (MicIssueCard drawn twice)', S + 'SessionPage.tsx',
    '<MicIssueCard issue={page.micIssue} />\n          <ProbeBlock', '<MicIssueCard issue={page.micIssue} />\n          <MicIssueCard issue={page.micIssue} />\n          <ProbeBlock'],
  ['d', 'the long sentence of open_failed is back', 'src/logic/workflows/choose_session/configs.ts',
    "text: 'Có thể Windows đang chặn quyền micro, hoặc micro đang bận hay đã rút ra.',\n    },\n  } as Record",
    "text: 'Không mở được micro này. Hãy chọn micro khác, hoặc rút ra cắm lại rồi bấm làm mới. Nếu micro nào cũng không mở được, hãy kiểm tra quyền micro của Windows.',\n    },\n  } as Record"],
  ['e', 'a start refused by the microphone shows the red block with its technical details again', S + 'mic_access.ts',
    'return startFailedOnMic(facts.start) ? null : facts.start', 'return facts.start'],
  ['f', 'windowResult is not replaced by a successful reopen', S + 'use_subtitle_view.ts',
    'setWindowResult(null)\n    setWindowResult(showSubtitles.openSubtitlesOnlyWindow())',
    'const next = showSubtitles.openSubtitlesOnlyWindow()\n    if (next.kind === \'ok\' && next.view.opened) return\n    setWindowResult(next)'],
  ['f2', 'windowResult is not cleared when the tab is shown again', S + 'use_subtitle_view.ts',
    '      setWindowResult(null)\n    })', '    })'],
  ['g', 'the preview is back in the row of Phụ đề and Hỗ trợ', 'src/screens/pages/settings/SettingsPage.tsx',
    "      </CardRow>\n      {/* U-006d T5: the preview has a row of its own, so large type has the whole width and does not squeeze the other cards */}\n      <CardRow>\n", ''],
  ['h', 'a probe clears a refusal of another kind (the start result is dropped on every probe)', S + 'mic_access.ts',
    "const start = probeOpened(event.result) && startFailedOnMic(facts.start) ? null : facts.start", 'const start = probeOpened(event.result) ? null : facts.start'],
  ['i', 'the announcement reads the probe sentence before the microphone notice', S + 'SessionPage.tsx',
    "  if (setup.micIssue !== null) return setup.micIssue.text\n  if (setup.probeResult !== null && setup.probeResult.kind === 'ok') return setup.probeResult.view.statusText",
    "  if (setup.probeResult !== null && setup.probeResult.kind === 'ok') return setup.probeResult.view.statusText\n  if (setup.micIssue !== null) return setup.micIssue.text"],
  ['j', 'a changed direction clears a refusal by the microphone', S + 'mic_access.ts',
    'return startFailed(facts.start) && !startFailedOnMic(facts.start) ? { probe: facts.probe, start: null } : facts', 'return { probe: facts.probe, start: null }'],
  ['k', 'a refreshed list does not end the finding about the microphone', S + 'mic_access.ts',
    "const start = startFailedOnMic(facts.start) ? null : facts.start\n      return probe", "const start = facts.start\n      return probe"],
]

const results = []
for (const [id, what, file, from, to] of mutations) {
  const original = readFileSync(file, 'utf8')
  const crlf = original.includes('\r\n')
  const f = crlf ? from.replace(/\n/g, '\r\n') : from
  const t = crlf ? to.replace(/\n/g, '\r\n') : to
  if (!original.includes(f)) {
    results.push({ id, what, error: 'pattern not found' })
    continue
  }
  try {
    writeFileSync(file, original.replace(f, () => t))
    let out = ''
    try {
      out = execFileSync('npx', ['vitest', 'run', 'src/screens', 'src/logic/workflows/choose_session'], { encoding: 'utf8', shell: true, stdio: ['ignore', 'pipe', 'pipe'] })
    } catch (e) {
      out = String(e.stdout ?? '') + String(e.stderr ?? '')
    }
    const failed = /Tests\s+(?:\x1b\[[0-9;]*m)*\s*(?:\x1b\[[0-9;]*m)*(\d+) failed/.exec(out.replace(/\x1b\[[0-9;]*m/g, ''))
    const names = [...out.replace(/\x1b\[[0-9;]*m/g, '').matchAll(/FAIL\s+(\S+)\s+>\s+(.+)/g)].map((m) => m[2]).slice(0, 3)
    results.push({ id, what, red: failed ? Number(failed[1]) : 0, examples: names })
  } finally {
    writeFileSync(file, original)
  }
}
writeFileSync('../results/ui/u006d_mutate_results.json', JSON.stringify(results, null, 1))
for (const r of results) console.log(r.id, r.error ?? `red=${r.red}`, '|', r.what)
