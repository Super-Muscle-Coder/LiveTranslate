import { useState } from 'react'
import styles from './SubtitleLine.module.css'

// A burst longer than this (characters) appears at once instead of animating: a long animated stretch tires the eye.
export const MAX_ANIMATED_CHARS = 24

export type SubtitleLineProps = {
  // source text: the part that will not change, then the part that still can (shown dimmer)
  sourceStable: string
  sourceTentative: string
  // the translation, or null while there is none
  translation: string | null
  // false: the source line is hidden once a translation exists
  showSource: boolean
  // true once the source text is final: only then is the line exposed to screen readers
  settled: boolean
  // language codes for the lang attribute (correct pronunciation by screen readers)
  sourceLang: string
  translationLang: string | null
  // true: this is the sentence being spoken now; its lines keep room for two rows so the layout does not jump as words arrive
  current?: boolean
  // false: the line is never exposed to screen readers (the page reads the settled sentences from a log of its own)
  readable?: boolean
  // the name of the language spoken, drawn small above the sentence when several languages share the board; null/absent: nothing
  languageLabel?: string | null
  // true: the sentence is waiting for its translation; the source stands in and a small mark says so
  pending?: boolean
  // said (as the title of the mark) while it waits; the kit holds no fixed words
  pendingLabel?: string
}

// The text of a line as pieces: `base` is everything that was already on screen, `fresh` the words that came with the last
// change. Only a fresh piece animates, and only once: it is a span of its own that React keeps in place afterwards.
type Chunk = { id: number; text: string; fresh: boolean }
type ChunkState = { text: string; chunks: Chunk[]; nextId: number }

function startState(text: string): ChunkState {
  return { text, chunks: text === '' ? [] : [{ id: 0, text, fresh: false }], nextId: 1 }
}

function advance(state: ChunkState, text: string): ChunkState {
  if (text === state.text) return state
  const base = state.chunks[0]?.id ?? 0
  // text added at the end of what was shown: only the added words are new
  if (state.text !== '' && text.startsWith(state.text)) {
    const added = text.slice(state.text.length)
    const baseChunk: Chunk = { id: base, text: state.text, fresh: false }
    if (Array.from(added).length > MAX_ANIMATED_CHARS) return { text, chunks: [{ id: base, text, fresh: false }], nextId: state.nextId }
    return { text, chunks: [baseChunk, { id: state.nextId, text: added, fresh: true }], nextId: state.nextId + 1 }
  }
  // the first words of a line that was empty: they are new
  if (state.text === '' && Array.from(text).length <= MAX_ANIMATED_CHARS) {
    return { text, chunks: [{ id: state.nextId, text, fresh: true }], nextId: state.nextId + 1 }
  }
  // the sentence was corrected (or replaced): the changed text appears at once, with no animation at all
  return { text, chunks: text === '' ? [] : [{ id: base, text, fresh: false }], nextId: state.nextId }
}

function useChunks(text: string): Chunk[] {
  const [state, setState] = useState<ChunkState>(() => startState(text))
  const next = advance(state, text)
  if (next !== state) setState(next)
  return next.chunks
}

// Text cut at `stableChars` characters (code points): the part before is shown plain, the part after dimmer. A fresh chunk is
// ONE span that carries the animation, and the cut is made inside it, so a cut that moves later never remounts the span that is
// animating (a remounted span would play its animation again).
function Chunked({ text, stableChars }: { text: string; stableChars: number }) {
  const chunks = useChunks(text)
  let seen = 0
  return (
    <>
      {chunks.map((chunk) => {
        const chars = Array.from(chunk.text)
        const stableHere = Math.max(0, Math.min(chars.length, stableChars - seen))
        seen += chars.length
        const parts = (
          <>
            {stableHere > 0 ? <span key="s">{chars.slice(0, stableHere).join('')}</span> : null}
            {stableHere < chars.length ? (
              <span key="t" className={styles.tentative}>
                {chars.slice(stableHere).join('')}
              </span>
            ) : null}
          </>
        )
        return chunk.fresh ? (
          <span key={chunk.id} className={styles.fresh} data-fresh="true">
            {parts}
          </span>
        ) : (
          <span key={chunk.id}>{parts}</span>
        )
      })}
    </>
  )
}

export function SubtitleLine({
  sourceStable,
  sourceTentative,
  translation,
  showSource,
  settled,
  sourceLang,
  translationLang,
  current = false,
  readable = true,
  languageLabel = null,
  pending = false,
  pendingLabel,
}: SubtitleLineProps) {
  const sourceVisible = showSource || translation === null
  const hasSource = sourceStable !== '' || sourceTentative !== ''
  const room = current ? styles.room : ''
  return (
    <div className={styles.line} aria-hidden={settled && readable ? undefined : true}>
      {languageLabel === null ? null : <span className={styles.who}>{languageLabel}</span>}
      {sourceVisible && hasSource ? (
        <p className={`${translation === null ? styles.sourceAlone : styles.source} ${room}`} lang={sourceLang}>
          <Chunked text={sourceStable + sourceTentative} stableChars={Array.from(sourceStable).length} />
          {pending ? (
            <span className={styles.pending} title={pendingLabel} data-pending="true">
              {' …'}
            </span>
          ) : null}
        </p>
      ) : null}
      {translation === null ? null : (
        <p className={`${styles.translation} ${room}`} lang={translationLang ?? undefined}>
          <Chunked text={translation} stableChars={Array.from(translation).length} />
        </p>
      )}
    </div>
  )
}
