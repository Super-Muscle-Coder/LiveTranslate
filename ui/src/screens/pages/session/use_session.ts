import { useSessionSetup } from './use_session_setup'
import { useSubtitleView } from './use_subtitle_view'

// The one hook of the "Mở phiên" page. The page shows the set-up of a session and its subtitles together, so it uses the two
// existing screen hooks side by side; each keeps its own calls and results (nothing is copied or merged here).
export function useSession() {
  const setup = useSessionSetup()
  const subtitles = useSubtitleView()
  return { setup, subtitles }
}
