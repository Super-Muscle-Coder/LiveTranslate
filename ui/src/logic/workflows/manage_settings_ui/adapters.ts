import type { HttpClient, VisibilitySource } from '../../shared/resources'
import {
  classifyResponse,
  readBoolean,
  readEnum,
  readList,
  readNullableString,
  readNumber,
  readObject,
  readPattern,
} from '../../shared/readers'
import type { Read } from '../../shared/readers'
import type { CallResult } from '../../shared/results'
import type { ManageSettingsUiConfigs } from './configs'
import type { UserSettings } from './entities'

const THEMES = ['light', 'dark', 'system'] as const
const SESSION_MODES = ['one_way', 'conversation'] as const

export function createManageSettingsUiAdapters(resources: { http: HttpClient; visibility: VisibilitySource }, cfg: ManageSettingsUiConfigs) {
  const languagePattern = new RegExp(cfg.languageCodePattern)

  function readUserSettings(x: unknown): Read<UserSettings> {
    const p = 'user_settings'
    const o = readObject(x, p)
    if (!o.ok) return o
    const uiLanguage = readPattern(o.value, 'ui_language', p, languagePattern)
    if (!uiLanguage.ok) return uiLanguage
    const dir = readObject(o.value.direction, `${p}.direction`)
    if (!dir.ok) return dir
    const source = readPattern(dir.value, 'source_lang', `${p}.direction`, languagePattern)
    if (!source.ok) return source
    const target = readPattern(dir.value, 'target_lang', `${p}.direction`, languagePattern)
    if (!target.ok) return target
    const mode = readEnum(o.value, 'session_mode', p, SESSION_MODES)
    if (!mode.ok) return mode
    const conversation = readList(o.value.conversation_languages, `${p}.conversation_languages`, (item, ip): Read<string> =>
      typeof item === 'string' && languagePattern.test(item) ? { ok: true, value: item } : { ok: false, reason: `${ip}: wrong format` },
    )
    if (!conversation.ok) return conversation
    const read = o.value.read_language === null ? ({ ok: true, value: null } as const) : readPattern(o.value, 'read_language', p, languagePattern)
    if (!read.ok) return read
    const device = readNullableString(o.value, 'input_device_name', p)
    if (!device.ok) return device
    const hostApi = readNullableString(o.value, 'input_host_api', p)
    if (!hostApi.ok) return hostApi
    const scale = readNumber(o.value, 'subtitle_font_scale', p)
    if (!scale.ok) return scale
    const theme = readEnum(o.value, 'subtitle_theme', p, THEMES)
    if (!theme.ok) return theme
    const uiTheme = readEnum(o.value, 'ui_theme', p, THEMES)
    if (!uiTheme.ok) return uiTheme
    const showSource = readBoolean(o.value, 'show_source_line', p)
    if (!showSource.ok) return showSource
    const measurement = readBoolean(o.value, 'measurement_mode', p)
    if (!measurement.ok) return measurement
    const glossary = readBoolean(o.value, 'glossary_enabled', p)
    if (!glossary.ok) return glossary
    return {
      ok: true,
      value: {
        ui_language: uiLanguage.value,
        direction: { source_lang: source.value, target_lang: target.value },
        session_mode: mode.value,
        conversation_languages: conversation.value,
        read_language: read.value,
        input_device_name: device.value,
        input_host_api: hostApi.value,
        subtitle_font_scale: scale.value,
        subtitle_theme: theme.value,
        ui_theme: uiTheme.value,
        show_source_line: showSource.value,
        measurement_mode: measurement.value,
        glossary_enabled: glossary.value,
      },
    }
  }

  return {
    async getSettings(): Promise<CallResult<UserSettings>> {
      const ep = cfg.endpoints.getSettings
      const t = await resources.http.send(ep.method, ep.path, { query: null, body: null, timeoutMs: ep.timeoutMs })
      return classifyResponse('manage_settings_ui', 'get_settings', ep.labels, t, readUserSettings)
    },

    // The tab became visible again (another tab may have changed the settings meanwhile).
    subscribeVisible(listener: () => void): () => void {
      return resources.visibility.subscribe(listener)
    },

    async saveSettings(input: UserSettings): Promise<CallResult<UserSettings>> {
      const ep = cfg.endpoints.saveSettings
      // Exactly the contract's thirteen fields, nothing else.
      const body = {
        ui_language: input.ui_language,
        direction: { source_lang: input.direction.source_lang, target_lang: input.direction.target_lang },
        session_mode: input.session_mode,
        conversation_languages: [...input.conversation_languages],
        read_language: input.read_language,
        input_device_name: input.input_device_name,
        input_host_api: input.input_host_api,
        subtitle_font_scale: input.subtitle_font_scale,
        subtitle_theme: input.subtitle_theme,
        ui_theme: input.ui_theme,
        show_source_line: input.show_source_line,
        measurement_mode: input.measurement_mode,
        glossary_enabled: input.glossary_enabled,
      }
      const t = await resources.http.send(ep.method, ep.path, { query: null, body, timeoutMs: ep.timeoutMs })
      return classifyResponse('manage_settings_ui', 'save_settings', ep.labels, t, readUserSettings)
    },
  }
}

export type ManageSettingsUiAdapters = ReturnType<typeof createManageSettingsUiAdapters>
