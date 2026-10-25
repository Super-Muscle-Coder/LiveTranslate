// ===WCA-CHECKPOINT-START===
// workflow: manage_settings_ui
// clause: external
// component: services
// last_updated_by: coding-agent@2026-10-25#U002
// last_updated_at: 2026-10-25T09:00:00+07:00
//
// EXPERIENCES:
//   - id: manage_settings_ui-EXP-001
//     content: >
//       PUT /settings takes all nine user_settings fields (no partial update), so saving the session choice reads the
//       settings first and writes them back with only direction / input_device_name / input_host_api changed. The read
//       and the write are one operation here; a failure of the read stops the chain (nothing is written).
//   - id: manage_settings_ui-EXP-002
//     content: >
//       This is the U-002 minimal part: read and apply font scale, theme and show_source_line; save the session choice.
//       The settings screen with editing of the rest is U-003.
//
// UNSOLVED_PROBLEMS: []
//
// EVIDENCE:
//   - id: manage_settings_ui-EV-001
//     content: >
//       2026-10-25, `npm run check` x3 exit 0 (22 files, 507 tests). This workflow: adapters 16, services/routers 17,
//       contract conformance 6 (entities and both endpoints against the YAML). Bite: PUT /settings body with a missing
//       field is caught.
//   - id: manage_settings_ui-EV-002
//     content: >
//       Real engine: page session_setup, step S6 (the choice is saved before the start request): settings.json appeared in
//       the data root with direction vi->en and the nine fields after "Bắt đầu" (PUT /settings answered 200); the settings
//       read on page open (GET /settings) fed the saved direction into the form. The settings read of subtitle_view /
//       subtitles_only (font, theme) ran on the real engine too (page opened, no alert).
//
// NOTES: []
// ===WCA-CHECKPOINT-END===
import { assertNever, INPUT_FORMAT_CODE } from '../../shared/results'
import type { ErrorBody, InputFormatCode, ResultMessages, ViewResult } from '../../shared/results'
import type { ManageSettingsUiAdapters } from './adapters'
import type { ManageSettingsUiConfigs } from './configs'
import type { SelectionDraft, SettingsView, UserSettings } from './entities'

export function createManageSettingsUiServices(
  adapters: ManageSettingsUiAdapters,
  cfg: ManageSettingsUiConfigs,
  messages: ResultMessages,
) {
  // Presentation decision: a font scale outside the sensible range (or NaN-like) is shown as the nearest sensible one.
  function clampScale(scale: number): number {
    if (!Number.isFinite(scale) || scale <= 0) return cfg.fontScale.fallback
    return Math.min(cfg.fontScale.max, Math.max(cfg.fontScale.min, scale))
  }

  function toView(s: UserSettings): SettingsView {
    return {
      uiLanguage: s.ui_language,
      fontScale: clampScale(s.subtitle_font_scale),
      theme: s.subtitle_theme,
      showSourceLine: s.show_source_line,
      glossaryEnabled: s.glossary_enabled,
      selection: {
        sourceLang: s.direction.source_lang,
        targetLang: s.direction.target_lang,
        deviceName: s.input_device_name,
        hostApi: s.input_host_api,
        measurementMode: s.measurement_mode,
      },
    }
  }

  function rejected(error: ErrorBody): ViewResult<never> {
    return {
      kind: 'rejected',
      origin: 'system',
      code: error.code,
      message: cfg.errorMessages[error.code] ?? messages.contractViolation,
      fieldErrors: {},
    }
  }

  return {
    async load(): Promise<ViewResult<SettingsView>> {
      const r = await adapters.getSettings()
      switch (r.kind) {
        case 'ok':
          return { kind: 'ok', view: toView(r.data) }
        case 'declared_error':
          return rejected(r.error)
        case 'unreachable':
          return { kind: 'unreachable', message: messages.unreachable }
        case 'contract_violation':
          return { kind: 'contract_violation', message: messages.contractViolation }
        default:
          return assertNever(r)
      }
    },

    async saveSelection(selection: SelectionDraft): Promise<ViewResult<SettingsView>> {
      const current = await adapters.getSettings()
      switch (current.kind) {
        case 'ok':
          break
        case 'declared_error':
          return rejected(current.error)
        case 'unreachable':
          return { kind: 'unreachable', message: messages.unreachable }
        case 'contract_violation':
          return { kind: 'contract_violation', message: messages.contractViolation }
        default:
          return assertNever(current)
      }
      const merged: UserSettings = {
        ...current.data,
        direction: { source_lang: selection.sourceLang, target_lang: selection.targetLang },
        input_device_name: selection.deviceName,
        input_host_api: selection.hostApi,
      }
      const saved = await adapters.saveSettings(merged)
      switch (saved.kind) {
        case 'ok':
          return { kind: 'ok', view: toView(saved.data) }
        case 'declared_error':
          return rejected(saved.error)
        case 'unreachable':
          return { kind: 'unreachable', message: messages.unreachable }
        case 'contract_violation':
          return { kind: 'contract_violation', message: messages.contractViolation }
        default:
          return assertNever(saved)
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
