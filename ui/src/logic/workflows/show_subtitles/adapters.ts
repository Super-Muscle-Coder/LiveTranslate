import type { FrameSource, StreamFrame } from '../../shared/frames'
import type { RenderAcknowledger, WindowOpener } from '../../shared/resources'

// Frames come from the workflow that holds the socket, already checked against the contract there; this workflow never
// opens a connection of its own. Everything it can ask of the outside world goes through these three resources.
export function createShowSubtitlesAdapters(resources: {
  frames: FrameSource
  acknowledger: RenderAcknowledger
  windows: WindowOpener
}) {
  return {
    subscribeFrames(listener: (frame: StreamFrame) => void): () => void {
      return resources.frames.subscribe(listener)
    },

    // true = the acknowledgement was written to an open connection
    acknowledgeRender(seq: number, sessionId: string): boolean {
      return resources.acknowledger.acknowledge(seq, sessionId)
    },

    // true = the browser opened the window
    openSubtitlesOnlyWindow(): boolean {
      return resources.windows.openSubtitlesOnly()
    },
  }
}

export type ShowSubtitlesAdapters = ReturnType<typeof createShowSubtitlesAdapters>
