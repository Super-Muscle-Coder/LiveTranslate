// ===WCA-CHECKPOINT-START===
// workflow: session (screen helper)
// clause: external
// component: screens
// last_updated_by: coding-agent@2026-11-08#U008
// last_updated_at: 2026-11-08T09:00:00+07:00
//
// EXPERIENCES:
//   - id: session-language_summary-EXP-U008
//     content: >
//       U-008: pure text helpers of the conversation languages control. The summary lists at most MAX_SUMMARY_CODES codes (upper case),
//       then "+N" for the rest. MIN_CONVERSATION_LANGUAGES only decides whether the one-line hint under the controls is shown; whether a
//       set can START is still the logic tier's `startable` (the screen holds no rule about packs or pairs).
//
// UNSOLVED_PROBLEMS: []
// EVIDENCE: []
// NOTES: []
// ===WCA-CHECKPOINT-END===

// [UI-ONLY] named configuration of this helper
export const MAX_SUMMARY_CODES = 3
// [UI-ONLY] the number the hint sentence names ("Chọn ít nhất 2 ngôn ngữ")
export const MIN_CONVERSATION_LANGUAGES = 2

// ['vi','en'] -> 'VI, EN'; ['vi','en','fr','de'] -> 'VI, EN, FR +1'; [] -> ''.
export function languageSummary(codes: readonly string[]): string {
  const shown = codes.slice(0, MAX_SUMMARY_CODES).map((c) => c.toUpperCase())
  const rest = codes.length - shown.length
  return rest > 0 ? `${shown.join(', ')} +${rest}` : shown.join(', ')
}

// ['vi','en'] -> 'VI → EN'; ['vi'] (subtitles only) -> 'VI'; [] -> ''. The arrow is a sign, not a language: no word is written here.
export function pairSummary(codes: readonly string[]): string {
  return codes.map((c) => c.toUpperCase()).join(' → ')
}
