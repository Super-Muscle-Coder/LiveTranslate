// What the engine answers to GET /packs/languages for a set of installed packs (data_schema language_support): the languages an asr pack
// hears, and the directions an mt pack translates (a translation through English is not simulated here). Used by the fake engines of the
// Main-level tests; the real engine computes it from its packs (E-014).
type PackLike = { kind?: unknown; languages?: unknown; directions?: unknown; integrity?: unknown }

export function languageSupportOf(packs: readonly PackLike[]) {
  const usable = packs.filter((p) => p.integrity !== 'failed')
  const speech: string[] = []
  for (const p of usable) if (p.kind === 'asr') for (const l of p.languages as string[]) if (!speech.includes(l)) speech.push(l)
  const reachable: Array<{ source_lang: string; target_lang: string }> = []
  for (const p of usable) {
    if (p.kind !== 'mt') continue
    for (const d of p.directions as Array<{ source_lang: string; target_lang: string }>) {
      if (d.source_lang !== d.target_lang && !reachable.some((r) => r.source_lang === d.source_lang && r.target_lang === d.target_lang)) reachable.push(d)
    }
  }
  return { speech_languages: speech, reachable }
}
