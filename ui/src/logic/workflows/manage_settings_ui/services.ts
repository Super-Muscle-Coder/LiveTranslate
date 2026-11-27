// ===WCA-CHECKPOINT-START===
// workflow: manage_settings_ui
// clause: external
// component: services
// last_updated_by: coding-agent@2026-11-20#C002
// last_updated_at: 2026-11-20T12:00:00+07:00
//
// EXPERIENCES:
//   - id: manage_settings_ui-EXP-001
//     content: >
//       PUT /settings takes all nine user_settings fields (no partial update), so saving the session choice reads the
//       settings first and writes them back with only direction / input_device_name / input_host_api changed. The read
//       and the write are one operation here; a failure of the read stops the chain (nothing is written).
//   - id: manage_settings_ui-EXP-002
//     content: >
//       U-003: every change of one setting (font size step, theme, source line, measurement mode) is read-modify-write
//       through the same path as the session choice: GET, change one field, PUT all nine. A failed read writes nothing; a
//       refused write (400) leaves the old value on screen because the view only changes when the engine answered 200.
//   - id: manage_settings_ui-EXP-003
//     content: >
//       Settings reach other screens through subscribe(): every successful read or write is broadcast, so the subtitle
//       screens of the SAME tab apply a change at once. Another tab cannot be told (the contract has no settings message
//       on the WebSocket); it reads GET /settings again when the tab becomes visible (visibility resource).
//   - id: manage_settings_ui-EXP-004
//     content: >
//       glossary_enabled is not offered on any screen (the contract has no way to carry it to the translator, backlog 1.2.0
//       item 2): it is read and written back unchanged. The interface holds no font-size range (backlog item 16).
//
//   - id: manage_settings_ui-EXP-005
//     content: >
//       U-006b R3: the font-size slider asks for a value (percent) through setFontPercent, which goes through the SAME clamp
//       (`within`) as the steps; the view carries the slider's range in percent (fontControl) so no screen holds 50 or 300. The
//       screens save on release; a drag only changes the preview.
//
//   - id: logic-workflows-manage_settings_ui-services-EXP-U007a
//     content: >
//       U-007a: user_settings had twelve fields, since U-019B (contract 2.7.0+) it has thirteen with ui_theme, all sent back by PUT (session_mode, conversation_languages, read_language); setUiLanguage saves through the engine then applies; applySavedLanguage at start-up. setGlossaryEnabled and the glossaryEnabled view field are gone (no screen used them; glossary_enabled stays in the contract type and is written back untouched).
//   - id: manage_settings_ui-EXP-U007b
//     content: >
//       U-007b D5: setReadLanguage(code | null) writes read_language through PUT /settings like every other setting (the other eleven fields as they were).
//
// UNSOLVED_PROBLEMS: []
//
// EVIDENCE:
//   - claim: >
//       [manage_settings_ui-EV-005]
//       2026-11-01 (U-006b), `npm run check` x3 exit 0 (Node of this machine): tsc, eslint (0 warnings), check_deps, stylelint clean; vitest 67 files, 1177 tests each run (baseline at the start of U-006b: 61 files, 1098). setFontPercent: 5 logic tests in changes.test.ts (nine fields, same clamp, range in percent, NaN refused, 400 keeps old value); page.test.tsx 27 + support.test.tsx 11 on the screens.
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: 2026-11-01
//   - claim: >
//       [manage_settings_ui-EV-001]
//       2026-10-25, `npm run check` x3 exit 0 (22 files, 507 tests). This workflow: adapters 16, services/routers 17,
//       contract conformance 6 (entities and both endpoints against the YAML). Bite: PUT /settings body with a missing
//       field is caught.
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: 2026-10-25
//   - claim: >
//       [manage_settings_ui-EV-003]
//       U-003, 2026-10-26, `npm ci` then `npm run check` three times (Node 24.14.1, npm 11.11.0): tsc, eslint, check_deps, stylelint clean; vitest 36 files, 785 tests passed, each run, exit 0. Settings: adapters 16, services/routers 17, changes 29 (nine keys for every operation, untouched fields
//       written back, glossary_enabled never changed, stepping 1.0 -> 1.1 -> 1.21 -> 1.33, 400 keeps the old value, listeners,
//       visible-again re-read), contract conformance 6.
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: 2026-10-26
//   - claim: >
//       [manage_settings_ui-EV-004]
//       Real engine + built ui/dist: "Lớn hơn" three times: 100% -> 133%; theme "Tối"; source line off; each answered 200 and
//       GET /settings returned subtitle_font_scale 1.33, subtitle_theme dark, show_source_line false, the other six unchanged. The
//       Phụ đề page then had --subtitle-scale 1.33 and data-theme dark with no reload. After F5 the settings page showed 133%, dark,
//       source line off; localStorage was empty.
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: unknown
//   - claim: >
//       [manage_settings_ui-EV-002]
//       Real engine: page session_setup, step S6 (the choice is saved before the start request): settings.json appeared in
//       the data root with direction vi->en and the nine fields after "Bắt đầu" (PUT /settings answered 200); the settings
//       read on page open (GET /settings) fed the saved direction into the form. The settings read of subtitle_view /
//       subtitles_only (font, theme) ran on the real engine too (page opened, no alert).
//     how: >
//       Entry written before the four-field form. The command, data and setup are in the claim text above and were not re-derived.
//     result: >
//       As stated in the claim text above.
//     recorded_at: unknown
//
// NOTES: []
// ===WCA-CHECKPOINT-END===
import { assertNever, INPUT_FORMAT_CODE, systemRejection } from '../../shared/results'
import type { CallResult, ErrorBody, InputFormatCode, ResultMessages, ViewResult } from '../../shared/results'
import { isUiLanguage } from '../../shared/i18n/translator'
import type { LanguagePort } from '../../shared/resources'
import type { ManageSettingsUiAdapters } from './adapters'
import type { ManageSettingsUiConfigs } from './configs'
import type { FontScaleAction, SelectionDraft, SettingsView, UserSettings } from './entities'

export function createManageSettingsUiServices(
  adapters: ManageSettingsUiAdapters,
  cfg: ManageSettingsUiConfigs,
  messages: ResultMessages,
  language: LanguagePort = { set: () => undefined },
) {
  const listeners = new Set<(view: SettingsView) => void>()
  let latest: SettingsView | null = null

  // Presentation decision: a value that cannot be a scale at all (not a number, zero, negative) is shown as the fallback.
  // There is no range here: which values are acceptable is for the engine to say.
  function safeScale(scale: number): number {
    return Number.isFinite(scale) && scale > 0 ? scale : cfg.fontScale.fallback
  }

  function toView(s: UserSettings): SettingsView {
    const fontScale = safeScale(s.subtitle_font_scale)
    return {
      uiLanguage: s.ui_language,
      readLanguage: s.read_language,
      fontScale,
      fontScaleText: `${Math.round(fontScale * cfg.fontScale.percentScale)}%`,
      theme: s.ui_theme,
      showSourceLine: s.show_source_line,
      measurementMode: s.measurement_mode,
      canSmaller: fontScale > cfg.fontScaleRange.min,
      canLarger: fontScale < cfg.fontScaleRange.max,
      fontControl: {
        percent: Math.round(fontScale * cfg.fontScale.percentScale),
        min: Math.round(cfg.fontScaleRange.min * cfg.fontScale.percentScale),
        max: Math.round(cfg.fontScaleRange.max * cfg.fontScale.percentScale),
        step: cfg.fontScale.percentStep,
        percentScale: cfg.fontScale.percentScale,
      },
      timing: { ...cfg.timing },
      selection: {
        sourceLang: s.direction.source_lang,
        targetLang: s.direction.target_lang,
        sessionMode: s.session_mode,
        conversationLanguages: s.conversation_languages,
        deviceName: s.input_device_name,
        hostApi: s.input_host_api,
        measurementMode: s.measurement_mode,
      },
    }
  }

  // Every settings the engine confirmed is told to whoever listens (the subtitle screens apply it at once).
  function publish(view: SettingsView): SettingsView {
    latest = view
    for (const listener of [...listeners]) listener(view)
    return view
  }

  function rejected(error: ErrorBody, operation: string | null): ViewResult<never> {
    const specificKey = error.code === 'ERR_VALIDATION' && operation !== null ? cfg.operationValidationMessages[operation] : undefined
    const ownKey = cfg.errorMessages[error.code]
    const common = (messages.errors as Record<string, string>)[error.code]
    const sentence = specificKey !== undefined ? messages.text(specificKey) : ownKey !== undefined ? messages.text(ownKey) : (common ?? messages.contractViolation)
    return systemRejection(error, sentence)
  }

  function failureOf(r: Exclude<CallResult<unknown>, { kind: 'ok' }>, operation: string | null): ViewResult<never> {
    switch (r.kind) {
      case 'declared_error':
        return rejected(r.error, operation)
      case 'unreachable':
        return { kind: 'unreachable', message: messages.unreachable }
      case 'contract_violation':
        return { kind: 'contract_violation', message: messages.contractViolation }
      default:
        return assertNever(r)
    }
  }

  // Read, change what the user changed, write all nine fields back. A failed read writes nothing. `operation` names the
  // setting, so a refusal can say which one.
  async function change(operation: string | null, apply: (current: UserSettings) => UserSettings): Promise<ViewResult<SettingsView>> {
    const current = await adapters.getSettings()
    if (current.kind !== 'ok') return failureOf(current, operation)
    const saved = await adapters.saveSettings(apply(current.data))
    if (saved.kind !== 'ok') return failureOf(saved, operation)
    return { kind: 'ok', view: publish(toView(saved.data)) }
  }

  // THE one clamp of the font scale to the contract range.
  function within(scale: number): number {
    return Math.min(cfg.fontScaleRange.max, Math.max(cfg.fontScaleRange.min, scale))
  }

  function steppedScale(current: number, action: FontScaleAction): number {
    const base = safeScale(current)
    const factor = 10 ** cfg.fontScale.decimals
    switch (action) {
      case 'larger':
        return within(Math.round(base * cfg.fontScale.step * factor) / factor)
      case 'smaller':
        return within(Math.round((base / cfg.fontScale.step) * factor) / factor)
      case 'default':
        return cfg.fontScale.fallback
      default:
        return assertNever(action)
    }
  }

  // The tab is visible again: another tab may have changed the settings. Only worth a call when someone listens.
  adapters.subscribeVisible(() => {
    if (listeners.size === 0) return
    void adapters.getSettings().then((r) => {
      if (r.kind === 'ok') publish(toView(r.data))
    })
  })

  return {
    async load(): Promise<ViewResult<SettingsView>> {
      const r = await adapters.getSettings()
      if (r.kind !== 'ok') return failureOf(r, null)
      return { kind: 'ok', view: publish(toView(r.data)) }
    },

    saveSelection(selection: SelectionDraft): Promise<ViewResult<SettingsView>> {
      return change(null, (current) => ({
        ...current,
        direction: { source_lang: selection.sourceLang, target_lang: selection.targetLang },
        session_mode: selection.sessionMode,
        conversation_languages: [...selection.conversationLanguages],
        input_device_name: selection.deviceName,
        input_host_api: selection.hostApi,
      }))
    },

    setFontScale(action: FontScaleAction): Promise<ViewResult<SettingsView>> {
      return change('fontScale', (current) => ({ ...current, subtitle_font_scale: steppedScale(current.subtitle_font_scale, action) }))
    },

    // U-006b R3: the slider's value (percent), through the same clamp as the steps
    setFontPercent(percent: number): Promise<ViewResult<SettingsView>> {
      const factor = 10 ** cfg.fontScale.decimals
      const scale = within(Math.round((percent / cfg.fontScale.percentScale) * factor) / factor)
      return change('fontScale', (current) => ({ ...current, subtitle_font_scale: scale }))
    },

    // U-019 B: the colour mode of the application (ui_theme). subtitle_theme travels back unchanged (the spread keeps it).
    setTheme(theme: UserSettings['ui_theme']): Promise<ViewResult<SettingsView>> {
      return change('theme', (current) => ({ ...current, ui_theme: theme }))
    },

    setShowSourceLine(show: boolean): Promise<ViewResult<SettingsView>> {
      return change('showSourceLine', (current) => ({ ...current, show_source_line: show }))
    },

    // U-007a Q2: the interface language. Saved by the engine, then applied; a refused save leaves the language as it was.
    async setUiLanguage(code: string): Promise<ViewResult<SettingsView>> {
      const result = await change('uiLanguage', (current) => ({ ...current, ui_language: code }))
      if (result.kind === 'ok' && isUiLanguage(result.view.uiLanguage)) language.set(result.view.uiLanguage)
      return result
    },

    // U-007b D5: the language a conversation is read in (null = back to the default). Saved by the engine like every setting.
    setReadLanguage(code: string | null): Promise<ViewResult<SettingsView>> {
      return change('readLanguage', (current) => ({ ...current, read_language: code }))
    },

    // At start-up: the saved language, when it is one the application has. Anything else leaves the browser's language in place.
    async applySavedLanguage(): Promise<ViewResult<SettingsView>> {
      const read = await adapters.getSettings()
      if (read.kind !== 'ok') return failureOf(read, null)
      const result: ViewResult<SettingsView> = { kind: 'ok', view: publish(toView(read.data)) }
      if (result.kind === 'ok' && isUiLanguage(result.view.uiLanguage)) language.set(result.view.uiLanguage)
      return result
    },

    setMeasurementMode(on: boolean): Promise<ViewResult<SettingsView>> {
      return change('measurementMode', (current) => ({ ...current, measurement_mode: on }))
    },

    // The listener hears every settings the engine confirmed, from now on; at once with the latest one if there is one.
    subscribe(listener: (view: SettingsView) => void): () => void {
      listeners.add(listener)
      if (latest !== null) listener(latest)
      return () => {
        listeners.delete(listener)
      }
    },

    // Fixed function for Routers: Routers detect, Services choose the words.
    rejectInput(fields: Record<string, InputFormatCode>): ViewResult<never> {
      const fieldErrors = Object.fromEntries(Object.entries(fields).map(([f, c]) => [f, messages.input[c]]))
      return { kind: 'rejected', origin: 'input', code: INPUT_FORMAT_CODE, message: messages.inputSummary, fieldErrors }
    },
  }
}

export type ManageSettingsUiServices = ReturnType<typeof createManageSettingsUiServices>
