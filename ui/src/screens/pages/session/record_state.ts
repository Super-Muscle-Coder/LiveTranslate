import type { RecordState } from '../../../kit'
import type { SessionView, ViewResult } from '../../../logic/workflows/choose_session/routers'
import type { SubtitleBoardView } from '../../../logic/workflows/show_subtitles/routers'

// The state of the Start / Stop button, from what the logic tier already tells (no new data):
//   starting  - Start was pressed, the engine has not answered yet
//   listening - a session runs
//   nosound   - a session runs but the microphone gives no sound (mic_silent / mic_lost, until mic_recovered)
//   error     - no session runs and the last start was refused, or the last session ended with a problem
//   idle      - nothing runs
export function recordStateOf(input: {
  starting: boolean
  session: SessionView | null
  startResult: ViewResult<SessionView> | null
  board: SubtitleBoardView | null
}): RecordState {
  if (input.starting) return 'starting'
  if (input.session?.running === true) return input.board?.micTrouble != null ? 'nosound' : 'listening'
  if (input.startResult !== null && input.startResult.kind !== 'ok') return 'error'
  if (input.board !== null && input.board.phase === 'ended' && input.board.noticeSeverity === 'problem') return 'error'
  return 'idle'
}
