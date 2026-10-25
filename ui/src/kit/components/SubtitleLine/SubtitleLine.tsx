import styles from './SubtitleLine.module.css'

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
}

export function SubtitleLine({
  sourceStable,
  sourceTentative,
  translation,
  showSource,
  settled,
  sourceLang,
  translationLang,
}: SubtitleLineProps) {
  const sourceVisible = showSource || translation === null
  const hasSource = sourceStable !== '' || sourceTentative !== ''
  return (
    <div className={styles.line} aria-hidden={settled ? undefined : true}>
      {sourceVisible && hasSource ? (
        <p className={translation === null ? styles.sourceAlone : styles.source} lang={sourceLang}>
          <span>{sourceStable}</span>
          {sourceTentative === '' ? null : <span className={styles.tentative}>{sourceTentative}</span>}
        </p>
      ) : null}
      {translation === null ? null : (
        <p className={styles.translation} lang={translationLang ?? undefined}>
          {translation}
        </p>
      )}
    </div>
  )
}
