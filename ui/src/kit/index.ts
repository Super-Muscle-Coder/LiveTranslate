// ===WCA-CHECKPOINT-START===
// workflow: kit
// clause: external
// component: kit
// last_updated_by: coding-agent@2026-10-24#U001
// last_updated_at: 2026-10-24T09:00:00+07:00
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
//
// UNSOLVED_PROBLEMS: []
//
// EVIDENCE: []
//
// NOTES:
//   - Dark theme follows prefers-color-scheme only. The user setting subtitle_theme (manage_settings) is for U-003.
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
