// ===WCA-CHECKPOINT-START===
// workflow: kit
// clause: external
// component: kit
// last_updated_by: coding-agent@2026-10-25#U002
// last_updated_at: 2026-10-25T09:00:00+07:00
//
// EXPERIENCES:
//   - id: kit-EXP-001
//     content: >
//       Two token tiers: --base-* (raw values) are referenced only inside tokens/tokens.css; components use role tokens
//       (--color-*, --space-*, ...). stylelint enforces both (R7 plus a ban on var(--base-*) outside the token file).
//   - id: kit-EXP-002
//     content: >
//       Status is never colour alone: StatusBadge prints a distinct shape glyph per tone; Notice uses role="alert".
//       Layout components take scale names (xs..xl), never lengths, so screens need no styles (R10).
//   - id: kit-EXP-003
//     content: >
//       Kit components carry no fixed language text: every visible string arrives through props.
//   - id: kit-EXP-004
//     content: >
//       Subtitle accessibility (U-002): SubtitleStage is an aria-live=polite region; SubtitleLine marks itself
//       aria-hidden until its source text is settled, so assistive technology reads the final sentence once and never
//       the tentative text. The source line is hidden (show_source_line=false) only once a translation exists, so a
//       subtitles-only session (no translation ever) still shows its text.
//   - id: kit-EXP-005
//     content: >
//       Theme (U-002): ThemeScope sets data-theme on its own element; tokens.css re-declares the role tokens for
//       [data-theme=light|dark], so subtitle_theme applies inside the scope without touching document (R4) and 'system'
//       leaves the attribute off. Font scale is the CSS variable --subtitle-scale set by SubtitleStage.
//   - id: kit-EXP-006
//     content: >
//       Notice tones info and ok are role=status (polite); warning and danger stay role=alert.
//
// UNSOLVED_PROBLEMS: []
//
// EVIDENCE: []
//
// NOTES: []
// ===WCA-CHECKPOINT-END===
export { Button } from './components/Button/Button'
export type { ButtonProps } from './components/Button/Button'
export { FactList } from './components/FactList/FactList'
export type { Fact, FactListProps } from './components/FactList/FactList'
export { FatalMessage } from './components/FatalMessage/FatalMessage'
export type { FatalMessageProps } from './components/FatalMessage/FatalMessage'
export { Heading } from './components/Heading/Heading'
export type { HeadingProps } from './components/Heading/Heading'
export { Notice } from './components/Notice/Notice'
export type { NoticeProps } from './components/Notice/Notice'
export { Page } from './components/Page/Page'
export type { PageProps } from './components/Page/Page'
export { Stack } from './components/Stack/Stack'
export type { Scale, StackProps } from './components/Stack/Stack'
export { StatusBadge } from './components/StatusBadge/StatusBadge'
export type { StatusBadgeProps, Tone } from './components/StatusBadge/StatusBadge'
export { Text } from './components/Text/Text'
export type { TextProps } from './components/Text/Text'
export { LevelMeter } from './components/LevelMeter/LevelMeter'
export type { LevelMeterProps } from './components/LevelMeter/LevelMeter'
export { NavTabs } from './components/NavTabs/NavTabs'
export type { NavTab, NavTabsProps } from './components/NavTabs/NavTabs'
export { ProgressNote } from './components/ProgressNote/ProgressNote'
export type { ProgressNoteProps } from './components/ProgressNote/ProgressNote'
export { Select } from './components/Select/Select'
export type { SelectOption, SelectProps } from './components/Select/Select'
export { SubtitleLine } from './components/SubtitleLine/SubtitleLine'
export type { SubtitleLineProps } from './components/SubtitleLine/SubtitleLine'
export { SubtitleStage } from './components/SubtitleStage/SubtitleStage'
export type { SubtitleStageProps } from './components/SubtitleStage/SubtitleStage'
export { ThemeScope } from './components/ThemeScope/ThemeScope'
export type { ThemeScopeProps } from './components/ThemeScope/ThemeScope'
