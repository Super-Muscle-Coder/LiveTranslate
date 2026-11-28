// ===WCA-CHECKPOINT-START===
// workflow: kit
// clause: external
// component: kit
// last_updated_by: coding-agent@2026-11-27#U024
// last_updated_at: 2026-11-27T12:00:00+07:00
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
//   - id: kit-EXP-008
//     content: >
//       U-006a (Q4-Q6, Q10): the kit is dark on :root (ThemeScope light / dark / system overrides it inside the subtitle
//       panel only); lengths are rem (the 1px border is the named exception); fonts are the
//       system ones (no download). New: Icon (inline SVG, aria-hidden), Card / CardRow / Panel / AppShell (layout without
//       lengths in screens), SideNav (replaces NavTabs), Alert, FollowScroll, Select rebuilt as a select-only combobox with
//       the same props plus hideLabel / grow, Button variants (primary, ghost, warning, stop, icon-only, busy label),
//       Heading.visuallyHidden (global class lt-visually-hidden). FollowScroll decides only from the scroll position and a
//       900 ms mark on its own scrolls (the first design guessed from mouse events and was wrong); the resume delay arrives
//       by prop from Main's LAYER_CONFIGS.
//   - id: kit-EXP-009
//     content: >
//       U-006b: Toggle (native checkbox with role switch) is removed with its two kit tests: Switch replaces it (same label,
//       sentence, click and disabled cases are in kit_components_u006b). Slider (a range input that separates moving from done moving: onPreview on every change, onCommit once on pointer
//       release / after the keys were still / on blur, never without a movement), SegmentedControl (radiogroup of radio buttons,
//       arrows move, roving tabindex), Switch (button role switch, label + sentence at the left), AlertDialog (role alertdialog,
//       cannot be dismissed, focus to its one button and back, the busy button keeps the focus via aria-disabled). AppShell takes
//       `inert` so the owner of a dialog can freeze the page behind it.
//   - id: kit-EXP-010
//     content: >
//       U-006c motion vocabulary. Tokens: durations (--duration-base/slow/wave/breath/bars/shake/word), --ease-out/soft, --stagger-step,
//       distances and scales as unitless or rem tokens. Everything that moves is CSS on transform and opacity only (src/tests/motion_budget
//       reads the CSS and fails on any other animated property, on a rule that animates without a twin in the prefers-reduced-motion block,
//       on will-change and on any drawing surface). New: LevelMeter (activity: bars dance while `active`, fill: lit up to a fraction; both
//       aria-hidden, React changes a class, never per frame), RecordButton (idle / starting / listening / nosound / error: a glyph, a colour
//       and a motion each), IconButton, EmptyState, ReadingLog (role log, text for assistive technology only), SegmentedControl with icon
//       segments and a lit cell that slides (--index/--count, translateX), Select `icon`, StatusLive `hidden`. SubtitleLine splits the
//       text into a base chunk and one fresh chunk: only the fresh span animates and it is the same DOM node when the stable boundary
//       moves; a corrected sentence is replaced without any animation; a burst longer than MAX_ANIMATED_CHARS appears at once.
//
//   - id: kit-index-EXP-U007a
//     content: >
//       U-007a Việc 4: EmptyNote (kit component, export, style, test), Button.iconOnly and AlertDialog.progressText were removed after a grep showed no use outside kit tests.
//
//   - id: kit-index-EXP-U007c
//     content: >
//       U-007c: PageKeys attaches its listeners in a layout effect, not a passive one. A passive effect can run after the page is
//       already on screen (React flushes it in a later task when the render did not start inside a user event), so a key pressed
//       at once was missed; the Space tests of u007b_listen failed about 5 in 1000 when the file was repeated, 0 in 1680 after.
//       Disclosure takes defaultOpen (first state only; the person can still close it).
//   - id: kit-EXP-U008
//     content: >
//       U-008. RecordButton had no look for a locked idle state, so a disabled Start was painted like a live one (the screen was right:
//       the attribute was set); it now has .idle:disabled (grey, dim text, not-allowed) and takes describedBy (the sentence that says
//       why). New: DropdownChecklist (a button with aria-expanded / aria-controls and a summary; a list of real checkboxes with a greatest
//       height of --size-scroll-box that scrolls inside itself, overscroll-behavior contain; Esc closes and returns the focus; focus leaving
//       the control closes it, with the root as tabindex -1 so a press on the scroll bar does not count as leaving; the kit may not use
//       `document`, so there is no document listener), TurnCard (a conversation turn: the source, then one row per translation with a tag
//       and a colour slot --color-lang-0..5; Chunked moved to its own file and shared with SubtitleLine), Panel `toolbar` (a strip under the
//       header that does not scroll), HintLine `id`. SubtitleLine lost pending / pendingLabel (the reading language is gone).
//
//   - id: kit-EXP-U009
//     content: >
//       U-009: AppShell holds shown / hidden of the navigation in React state only (no localStorage, no setting) and takes an optional
//       navToggleLabel; with it the shell draws two twin buttons (one over the head of the navigation, one floating at the top-left
//       while hidden), aria-expanded / aria-controls, and moves the focus to the twin after a press. Width follows the window
//       (--nav-width = clamp of tokens); hidden = inert pane sliding out (transition on margin / transform, off under
//       prefers-reduced-motion). Below 40rem (DRAWER_QUERY in AppShell.tsx, a media query cannot read a token) the bar is a drawer
//       over the page, hidden at first; Escape, the scrim and choosing a page close it. The old "navigation wraps on top of the
//       page" is gone (it fought the slide). The toggle is outside the <nav> so the tests that count the buttons of the bar stay.
//
//   - id: kit-index-EXP-U017
//     content: >
//       2026-11-19 (U-017) visual theme. Colours, rims, shadows, gradients and the status look are tokens (tokens.css only; a test fails on any
//       raw colour in another css file: src/tests/u017_no_raw_colors.test.ts). Page = smoke black lit by one fixed radial light (--page-light,
//       background-attachment: fixed on body). Large blocks (Card, Panel, DataTable, Disclosure, Notice, Alert, FatalMessage) draw a rim as a
//       gradient border-box behind a 1px transparent border (no size change) and a downward cast shadow (--shadow-frame); the rim strength is
//       fixed per block by distance to the light: Card and DataTable take rim='strong'|'mid'|'soft' (default mid), Panel and banners are strong,
//       Disclosure is soft. Inputs and buttons get only a faint top highlight (--color-edge-highlight-faint), no shadow. Status style (b):
//       card fill, 3px left rule (inset shadow, --border-width-rule), icon in the status colour, ivory text (Notice has an icon: Icon names
//       info, success, error). Control outlines use --color-line-control (0.40 alpha, >= 3:1); the progress track uses --color-line-progress
//       (0.66). LESSONS: (1) contrast must be measured at the BRIGHTEST patch of the light (a 9x9 patch near x 25 %, y 36 px), not at a nearby
//       point; (2) a grain layer over the page cost frames (a blend mode on a fixed layer: 44 frames > 32 ms in one run; a plain-opacity pseudo
//       element and a grain image inside the body background stack both stayed above 1.5x the no-grain count), and will-change is forbidden by
//       motion_budget, so the grain was removed; (3) the engine's CSP blocks injected <style>: tests that inject CSS use Page.setBypassCSP.
//
//   - id: kit-index-EXP-U026
//     content: >
//       U-026 (28/11/2026): BrandMark (the logo as a CSS mask of src/kit/assets/livetranslate_mark_blue_128.png, filled with the new token --color-brand-mark: #207cc7 light, #ffffff dark; --size-brand-mark 2rem). SideNav takes `brand` (a node) in place of `title`. (An AppShell `hiddenBrand` added the same day was removed after the owner's review: hidden navigation shows only the menu button, as before U-026.) No existing token changed.
//
//   - id: kit-index-EXP-U024
//     content: >
//       U-024 (cleanup, no behaviour change): 8 tokens nobody referenced were removed from tokens.css (--border-width-marker, --size-main-basis, --opacity-backdrop, --duration-slow, --color-surface-selected, --color-line-frame, --color-segment-selected, and the --base-* values only they used). Entries for U-019..U-023 were added by U-025.
//
//   - id: kit-index-EXP-U019
//     content: >
//       U-019A/B (24-25/11/2026, contract 2.8.0): two colour modes (dark and light, tokens.css `:root, [data-theme='dark']` and `[data-theme='light']`), 4 language colours (LANGUAGE_COLORS 6 -> 4),
//       no gold token and no left-edge bar token. Owner decision: lapis blue accent. Kept by u019b_theme.test.ts (contrast, no gold, no left bar). Colours not in the exported file were derived by the agent (u019b_report section 3).
//   - id: kit-index-EXP-U020
//     content: >
//       U-020 (wave 85): the chosen cell is lapis `#2f6db5` (dark) / `#3164a3` (light) with --color-on-selected text, in SegmentedControl, ChoiceToggles, SideNav; Slider track/fill/thumb tokens; both nav buttons one size.
//       Kept by u020_selected_nav_slider.test.ts (contrast >= 4.5 on the fill). The same session made packs verify by themselves at start-up (use_app_startup -> managePacks.autoVerify).
//   - id: kit-index-EXP-U021
//     content: >
//       U-021: the fade of the folded rows holds its end state (fill 'both', use_block_morph.ts) so the block no longer flashes when it folds; the line under the nav head is the `.head::after` rule.
//       Kept by u021_fold_flash_rule.test.ts.
//   - id: kit-index-EXP-U022
//     content: >
//       U-022 (N8): the button "Mở trang Gói ngôn ngữ" also shows when Start is refused with ERR_PACK_INVALID (SessionPage). The Packs page stays hidden. Kept by u014_items.test.tsx.
//   - id: kit-index-EXP-U023
//     content: >
//       U-023: in a chosen cell the key-hint number and the waiting marker follow --color-on-selected (ChoiceToggles `.on .hint, .on .hintHidden, .on .marker`). Kept by u023_selected_children.test.ts.
//
// UNSOLVED_PROBLEMS: []
//
// EVIDENCE:
//   - claim: >
//       [kit-EV-003]
//       2026-11-01 (U-006b), `npm run check` x3 exit 0 (Node of this machine): tsc, eslint (0 warnings), check_deps, stylelint clean; vitest 67 files, 1177 tests each run (baseline at the start of U-006b: 61 files, 1098). src/tests/kit_components_u006b.test.tsx 20 (Slider, SegmentedControl, Switch, AlertDialog, AppShell inert). Real browser (vite dev, fake Routers): one drag of the slider = one save; the dialog sits over a frozen page.
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: 2026-11-01
//   - claim: >
//       [kit-EV-002]
//       2026-11-01 (U-006a): `npm run check` three times exit 0 (61 files, 1098 tests). src/tests/kit_components_u006a.test.tsx 35
//       (Select: ARIA wiring, Enter / Space / arrows / Home / End / Escape / Tab / type-ahead, click, blur closes, disabled, one option,
//       none, error, hideLabel; SideNav, Button variants, Alert, Card, Panel, Heading, Icon, EmptyNote, AppShell, ThemeScope) and
//       src/tests/kit_follow_scroll.test.tsx 13 (cases a-h of the plan, plus: the user scrolling up while new text arrives is still seen).
//       Bite: stylelint rejects `width: 123px` in a module css. Contrast (computed): text F4F5F7 on 0F1115 17.3, muted A9B0BC on
//       card 171A20 8.0, dim 8A92A0 on panel 12151A 5.8, on-accent 0B1324 on 5B9BFF 6.7.
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: 2026-11-01
//   - claim: >
//       [kit-EV-001]
//       2026-10-26, `npm ci` then `npm run check` three times (Node 24.14.1, npm 11.11.0): tsc, eslint, check_deps, stylelint clean; vitest 36 files, 785 tests passed, each run, exit 0. src/tests/kit_components_u003.test.tsx 22 tests: ConfirmDialog (name, description, focus on the safe answer, Tab
//       wraps both ways, Escape, focus returns, confirm once), EditableTable (names, headers, change/remove with index, empty,
//       error tied to its field, focus request once per token, focus back to the table after a removal, disabled), ProgressBar
//       (values, unknown amount, clamping), Toggle, FilePicker (reset so the same file can be chosen again), DataTable, Disclosure,
//       ScrollText. Bite: dialog focusing the destructive answer, no focus back after removing a row - caught.
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: 2026-10-26
//   - claim: >
//       [kit-EV-004]
//       2026-11-01 (U-006c), `npm run check` x3 exit 0 (72 files, 1274 tests; baseline 67 files, 1177). Build green, no external URL in dist.
//       Bite: 9 of 9 temporary edits caught (bars lit without speech, stop count on screen, box-shadow in a keyframe, animated class missing
//       from reduced motion, replayed words, no stable split, no dBFS clamp, nosound that never ends, log with tentative text).
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: 2026-11-01
// NOTES:
//   - content: >
//       U-004 components: ExternalLink (rel noopener noreferrer, no target), StepList (native ol), StatusLive (polite status
//       region that always exists). Tests: src/tests/kit_components_u004.test.tsx.
//   - content: >
//       C-002 (20/11/2026): EditableTable (component, style, export, tests) was removed: no page used it since the glossary page went (U-006e). Earlier
//       entries in this block that mention EditableTable are history.
//     written_at: 2026-11-20
// ===WCA-CHECKPOINT-END===
export { Button } from './components/Button/Button'
export type { ButtonProps, ButtonVariant } from './components/Button/Button'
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
export { BrandMark } from './components/BrandMark/BrandMark'
export type { BrandMarkProps } from './components/BrandMark/BrandMark'
export { SideNav } from './components/SideNav/SideNav'
export type { SideNavItem, SideNavProps } from './components/SideNav/SideNav'
export { AppShell } from './components/AppShell/AppShell'
export type { AppShellProps, AppShellNavControl } from './components/AppShell/AppShell'
export { Icon } from './components/Icon/Icon'
export type { IconName, IconProps } from './components/Icon/Icon'
export { Card } from './components/Card/Card'
export type { CardProps } from './components/Card/Card'
export { CardRow } from './components/CardRow/CardRow'
export type { CardRowProps } from './components/CardRow/CardRow'
export { Panel } from './components/Panel/Panel'
export type { PanelProps } from './components/Panel/Panel'
export { Alert } from './components/Alert/Alert'
export type { AlertProps } from './components/Alert/Alert'
export { FollowScroll } from './components/FollowScroll/FollowScroll'
export type { FollowScrollProps } from './components/FollowScroll/FollowScroll'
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
export { FilePicker } from './components/FilePicker/FilePicker'
export type { FilePickerProps } from './components/FilePicker/FilePicker'
export { ProgressBar } from './components/ProgressBar/ProgressBar'
export type { ProgressBarProps } from './components/ProgressBar/ProgressBar'
export { ScrollText } from './components/ScrollText/ScrollText'
export type { ScrollTextProps } from './components/ScrollText/ScrollText'
export { SectionHeading } from './components/SectionHeading/SectionHeading'
export type { SectionHeadingProps } from './components/SectionHeading/SectionHeading'
export { PreviewFrame } from './components/PreviewFrame/PreviewFrame'
export type { PreviewFrameProps } from './components/PreviewFrame/PreviewFrame'
export { ExternalLink } from './components/ExternalLink/ExternalLink'
export type { ExternalLinkProps } from './components/ExternalLink/ExternalLink'
export { StepList } from './components/StepList/StepList'
export type { StepListProps } from './components/StepList/StepList'
export { StatusLive } from './components/StatusLive/StatusLive'
export type { StatusLiveProps } from './components/StatusLive/StatusLive'
export { Slider } from './components/Slider/Slider'
export type { SliderProps } from './components/Slider/Slider'
export { SegmentedControl } from './components/SegmentedControl/SegmentedControl'
export type { SegmentOption, SegmentedControlProps } from './components/SegmentedControl/SegmentedControl'
export { ChoiceToggles } from './components/ChoiceToggles/ChoiceToggles'
export type { ChoiceToggle, ChoiceTogglesProps } from './components/ChoiceToggles/ChoiceToggles'
export { PageKeys } from './components/PageKeys/PageKeys'
export type { PageKeysProps } from './components/PageKeys/PageKeys'
export { DropdownChecklist } from './components/DropdownChecklist/DropdownChecklist'
export type { ChecklistItem, DropdownChecklistProps } from './components/DropdownChecklist/DropdownChecklist'
export { Switch } from './components/Switch/Switch'
export type { SwitchProps } from './components/Switch/Switch'
export { AlertDialog } from './components/AlertDialog/AlertDialog'
export type { AlertDialogProps } from './components/AlertDialog/AlertDialog'
export { IconButton } from './components/IconButton/IconButton'
export type { IconButtonProps } from './components/IconButton/IconButton'
export { RecordButton } from './components/RecordButton/RecordButton'
export type { RecordButtonProps, RecordState } from './components/RecordButton/RecordButton'
export { EmptyState } from './components/EmptyState/EmptyState'
export type { EmptyStateProps } from './components/EmptyState/EmptyState'
export { HintLine } from './components/HintLine/HintLine'
export type { HintLineProps } from './components/HintLine/HintLine'
export { TurnCard, LANGUAGE_COLORS } from './components/TurnCard/TurnCard'
export type { TurnCardProps, TurnTranslation } from './components/TurnCard/TurnCard'
export { ReadingLog } from './components/ReadingLog/ReadingLog'
export type { ReadingLogProps } from './components/ReadingLog/ReadingLog'
export { SessionClock } from './components/SessionClock/SessionClock'
export type { SessionClockProps } from './components/SessionClock/SessionClock'
export { CompactBar, CompactSlot } from './components/CompactBar/CompactBar'
export type { CompactBarProps, CompactSlotName } from './components/CompactBar/CompactBar'
