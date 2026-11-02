// Fake resources of show_subtitles that most tests do not care about: a transcript source nobody feeds, a clipboard that accepts
// everything and a session store held in memory.
import type { FrameTranscript } from '../../../shared/frames'
import type { Clipboard, SessionStore } from '../../../shared/resources'

export function inertResources() {
  const transcriptListeners = new Set<(t: FrameTranscript) => void>()
  const copied: string[] = []
  const stored = new Map<string, string>()
  const clipboard: Clipboard = {
    writeText: (text) => {
      copied.push(text)
      return Promise.resolve(true)
    },
  }
  const store: SessionStore = {
    get: (key) => stored.get(key) ?? null,
    set: (key, value) => {
      stored.set(key, value)
    },
  }
  return {
    transcripts: { subscribe: (l: (t: FrameTranscript) => void) => (transcriptListeners.add(l), () => transcriptListeners.delete(l)) },
    clipboard,
    store,
    // what a test can look at or drive
    copied,
    stored,
    sendTranscript: (t: FrameTranscript) => {
      for (const l of transcriptListeners) l(t)
    },
  }
}
