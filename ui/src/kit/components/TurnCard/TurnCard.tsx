import { Chunked } from '../SubtitleLine/Chunked'
import styles from './TurnCard.module.css'

// How many colours the palette has (tokens --color-lang-0 .. --color-lang-3: vi, en, ru, de): a language takes the colour of its place, modulo this.
export const LANGUAGE_COLORS = 4

export type TurnTranslation = {
  // the key of the row, the code (for the lang attribute), the short tag drawn beside the text ('EN'), the name for assistive technology
  key: string
  lang: string
  tag: string
  label: string
  text: string
  // the place of the language among the languages of the session: its colour
  order: number
}

export type TurnCardProps = {
  // what was said, the part that will not change then the part that still can (dimmer)
  sourceStable: string
  sourceTentative: string
  sourceLang: string
  // the name of the language spoken; null = not known yet
  spokenLabel: string | null
  // one row for each translation that has come, in the order of the languages of the session; none = the card is the source alone
  translations: readonly TurnTranslation[]
  // true: this is the turn being spoken now; the source keeps room for two rows so the card does not jump
  current?: boolean
  // false: the card is not exposed to screen readers (the page reads the settled turns from a log of its own)
  readable?: boolean
  settled: boolean
}

// One turn of a conversation: what was said (with the language), and under it its translations, each with a tag and a colour of its
// own (the tag too, so colour is never the only sign). A translation that has not come leaves no empty row.
export function TurnCard({ sourceStable, sourceTentative, sourceLang, spokenLabel, translations, current = false, readable = true, settled }: TurnCardProps) {
  return (
    <article className={styles.card} aria-hidden={settled && readable ? undefined : true} data-turn="true">
      {spokenLabel === null ? null : <span className={styles.who}>{spokenLabel}</span>}
      {sourceStable === '' && sourceTentative === '' ? null : (
        <p className={`${styles.source} ${current ? styles.room : ''}`} lang={sourceLang === '' ? undefined : sourceLang}>
          <Chunked text={sourceStable + sourceTentative} stableChars={Array.from(sourceStable).length} />
        </p>
      )}
      {translations.map((row) => (
        <p key={row.key} className={`${styles.translation} ${styles[`lang${row.order % LANGUAGE_COLORS}`]}`} lang={row.lang} data-lang-slot={row.order % LANGUAGE_COLORS}>
          <span className={styles.tag}>{row.tag}</span>
          {/* a real space between the tag and the text: the gap of the flex row is only drawn, so a screen reader or a copy read "ENI'd" (U-014 item 8) */}
          {' '}
          <span className={styles.text}>
            <Chunked text={row.text} stableChars={Array.from(row.text).length} />
          </span>
        </p>
      ))}
    </article>
  )
}
