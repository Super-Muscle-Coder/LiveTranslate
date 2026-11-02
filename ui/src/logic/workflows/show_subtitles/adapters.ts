import type { FrameSource, FrameTranscript, StreamFrame, TranscriptSource } from '../../shared/frames'
import type { Clipboard, RenderAcknowledger, SessionStore } from '../../shared/resources'

// Frames and transcripts come from the workflow that holds the socket, already checked against the contract there; this workflow never
// opens a connection of its own. Everything it can ask of the outside world goes through these resources.
export function createShowSubtitlesAdapters(resources: {
  frames: FrameSource
  transcripts: TranscriptSource
  acknowledger: RenderAcknowledger
  clipboard: Clipboard
  store: SessionStore
}) {
  return {
    subscribeFrames(listener: (frame: StreamFrame) => void): () => void {
      return resources.frames.subscribe(listener)
    },

    subscribeTranscripts(listener: (transcript: FrameTranscript) => void): () => void {
      return resources.transcripts.subscribe(listener)
    },

    // true = the acknowledgement was written to an open connection
    acknowledgeRender(seq: number, sessionId: string): boolean {
      return resources.acknowledger.acknowledge(seq, sessionId)
    },

    // true = the text is on the clipboard
    copyText(text: string): Promise<boolean> {
      return resources.clipboard.writeText(text)
    },

    readStored(key: string): string | null {
      return resources.store.get(key)
    },

    writeStored(key: string, value: string): void {
      resources.store.set(key, value)
    },
  }
}

export type ShowSubtitlesAdapters = ReturnType<typeof createShowSubtitlesAdapters>
