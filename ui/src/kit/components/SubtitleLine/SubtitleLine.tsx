import { Chunked, MAX_ANIMATED_CHARS } from './Chunked'
import styles from './SubtitleLine.module.css'

export { MAX_ANIMATED_CHARS }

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
