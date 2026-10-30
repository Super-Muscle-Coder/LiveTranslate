// ===WCA-CHECKPOINT-START===
// workflow: kit
// clause: external
// component: kit
// last_updated_by: coding-agent@2026-10-27#U004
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
//   - id: kit-EXP-007
//     content: >
//       U-003 components: ConfirmDialog (role alertdialog, aria-modal; focus goes to the safe answer, Tab wraps between the two
//       buttons, Escape cancels, focus returns to the opener), ProgressBar (role progressbar; the written stage sits in a polite
//       live region), EditableTable (every cell is a named text field; a new row gets the focus on request, a removed row sends
//       the focus back to the table), DataTable (first cell is the row header; the scroll region takes focus), Toggle (native
//       checkbox with role switch), FilePicker (a button that opens a hidden file input), Disclosure (native details),
//       ScrollText (focusable pre for a licence). New tokens: dialog width, scroll box height, toggle size, overlay layer,
//       backdrop opacity, monospace font.
//
// UNSOLVED_PROBLEMS: []
//
// EVIDENCE:
//   - id: kit-EV-001
//     content: >
//       2026-10-26, `npm ci` then `npm run check` three times (Node 24.14.1, npm 11.11.0): tsc, eslint, check_deps, stylelint clean; vitest 36 files, 785 tests passed, each run, exit 0. src/tests/kit_components_u003.test.tsx 22 tests: ConfirmDialog (name, description, focus on the safe answer, Tab
//       wraps both ways, Escape, focus returns, confirm once), EditableTable (names, headers, change/remove with index, empty,
//       error tied to its field, focus request once per token, focus back to the table after a removal, disabled), ProgressBar
//       (values, unknown amount, clamping), Toggle, FilePicker (reset so the same file can be chosen again), DataTable, Disclosure,
//       ScrollText. Bite: dialog focusing the destructive answer, no focus back after removing a row - caught.
//
// NOTES:
//   - U-004 components: ExternalLink (rel noopener noreferrer, no target), StepList (native ol), StatusLive (polite status
//     region that always exists). Tests: src/tests/kit_components_u004.test.tsx.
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
export { ConfirmDialog } from './components/ConfirmDialog/ConfirmDialog'
export type { ConfirmDialogProps } from './components/ConfirmDialog/ConfirmDialog'
export { DataTable } from './components/DataTable/DataTable'
export type { DataTableProps, DataTableRow } from './components/DataTable/DataTable'
export { Disclosure } from './components/Disclosure/Disclosure'
export type { DisclosureProps } from './components/Disclosure/Disclosure'
export { EditableTable } from './components/EditableTable/EditableTable'
export type { EditableRow, EditableTableProps } from './components/EditableTable/EditableTable'
export { FilePicker } from './components/FilePicker/FilePicker'
export type { FilePickerProps } from './components/FilePicker/FilePicker'
export { ProgressBar } from './components/ProgressBar/ProgressBar'
export type { ProgressBarProps } from './components/ProgressBar/ProgressBar'
export { ScrollText } from './components/ScrollText/ScrollText'
export type { ScrollTextProps } from './components/ScrollText/ScrollText'
export { SectionHeading } from './components/SectionHeading/SectionHeading'
export type { SectionHeadingProps } from './components/SectionHeading/SectionHeading'
export { Toggle } from './components/Toggle/Toggle'
export type { ToggleProps } from './components/Toggle/Toggle'
export { PreviewFrame } from './components/PreviewFrame/PreviewFrame'
export type { PreviewFrameProps } from './components/PreviewFrame/PreviewFrame'
export { ExternalLink } from './components/ExternalLink/ExternalLink'
export type { ExternalLinkProps } from './components/ExternalLink/ExternalLink'
export { StepList } from './components/StepList/StepList'
export type { StepListProps } from './components/StepList/StepList'
export { StatusLive } from './components/StatusLive/StatusLive'
export type { StatusLiveProps } from './components/StatusLive/StatusLive'
