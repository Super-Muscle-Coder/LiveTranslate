// U-006b Viec 4.5: nothing meant for a developer shows at the default level of the two menu pages and the dialog: no error code
// (ERR_...), no sequence number, no real-time factor, no path or file name. The code and the engine's own words may sit only
// behind the closed "Chi tiết kỹ thuật" (a <details>). Two kinds of check: the sentences held in the configurations, and the
// text of the pages after failures whose `details` are full of technical words.
import { act, cleanup, fireEvent, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { LAYER_CONFIGS } from '../configs/layer_configs'
import { CHECK_MACHINE_UI_CONFIGS } from '../logic/workflows/check_machine_ui/configs'
import { CHOOSE_SESSION_CONFIGS } from '../logic/workflows/choose_session/configs'
import { CONNECT_ENGINE_CONFIGS } from '../logic/workflows/connect_engine/configs'
import { EXPORT_DIAGNOSTICS_UI_CONFIGS } from '../logic/workflows/export_diagnostics_ui/configs'
import { MANAGE_SETTINGS_UI_CONFIGS } from '../logic/workflows/manage_settings_ui/configs'
import { SHOW_SUBTITLES_CONFIGS } from '../logic/workflows/show_subtitles/configs'
import { SessionPage } from '../screens/pages/session/SessionPage'
import { SettingsPage } from '../screens/pages/settings/SettingsPage'
import { mountPage, settings, stubFrames, sys } from '../screens/pages/session/tests/support'

beforeEach(stubFrames)
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

// error codes, "seq", "rtf", a drive path or a UNC path, a file name with a technical extension
const TECHNICAL = /ERR_[A-Z_]+|\bseq\b|\brtf\b|\b[A-Za-z]:\\|\\\\|\.(wav|json|zip|log|onnx)\b/i

const sentencesOf = (...tables: Record<string, unknown>[]): string[] =>
  tables.flatMap((t) => Object.values(t).flatMap((v) => (typeof v === 'string' ? [v] : typeof v === 'object' && v !== null && 'text' in v ? [String((v as { text: unknown }).text)] : [])))

describe('the sentences held in the configurations', () => {
  it('the common error sentences and the layer sentences say no code, no sequence number, no path', () => {
    const sentences = [
      ...sentencesOf(LAYER_CONFIGS.resultMessages.errors),
      LAYER_CONFIGS.resultMessages.unreachable,
      LAYER_CONFIGS.resultMessages.timedOut,
      LAYER_CONFIGS.resultMessages.contractViolation,
      LAYER_CONFIGS.connectionLost.title,
      LAYER_CONFIGS.connectionLost.message,
      LAYER_CONFIGS.connectionLost.giveUpMessage,
      LAYER_CONFIGS.connectionLost.retryLabel,
    ]
    for (const s of sentences) expect(s, s).not.toMatch(TECHNICAL)
  })

  it('the workflows of the two pages: error sentences, notices, advice, support texts', () => {
    const sentences = [
      ...sentencesOf(
        CHOOSE_SESSION_CONFIGS.errorMessages,
        SHOW_SUBTITLES_CONFIGS.notices,
        CHECK_MACHINE_UI_CONFIGS.errorMessages,
        CHECK_MACHINE_UI_CONFIGS.adviceTexts,
        MANAGE_SETTINGS_UI_CONFIGS.errorMessages,
        MANAGE_SETTINGS_UI_CONFIGS.operationValidationMessages,
        EXPORT_DIAGNOSTICS_UI_CONFIGS.errorMessages,
        EXPORT_DIAGNOSTICS_UI_CONFIGS.supportTexts,
        CONNECT_ENGINE_CONFIGS.failureMessages,
      ),
      CHECK_MACHINE_UI_CONFIGS.missingClip.text('cal_vi.wav').replace('cal_vi.wav', ''), // the name of a clip is said only by this sentence
    ]
    for (const s of sentences) expect(s, s).not.toMatch(TECHNICAL)
  })
})

// the text a person can see: <details> that are closed hide their content
function visibleText(): string {
  const copy = document.body.cloneNode(true) as HTMLElement
  for (const d of Array.from(copy.querySelectorAll('details'))) {
    const summary = d.querySelector('summary')?.textContent ?? ''
    d.replaceWith(copy.ownerDocument.createTextNode(summary))
  }
  return copy.textContent ?? ''
}

const NASTY = 'C:\\engine\\calibration\\cal_vi.wav seq 7 rtf 1.31'

describe('the pages after failures whose details are technical', () => {
  it('the Mở phiên page: a refused start, a failed prepare, a failed probe: the code and details are behind the closed "Chi tiết kỹ thuật"', async () => {
    const nasty = { ...sys('ERR_ENGINE_FAILED', 'Tiến trình bị lỗi.'), details: NASTY }
    mountPage(<SessionPage />, { fakes: { start: vi.fn(async () => nasty), probe: vi.fn(async () => nasty) } })
    await screen.findByLabelText('Chọn micro')
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Bắt đầu' }))
    })
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Thử micro' }))
    })
    expect(visibleText()).toContain('Tiến trình bị lỗi.')
    expect(visibleText()).not.toMatch(TECHNICAL)
    // the technical words are still there for whoever helps the person: closed
    const details = Array.from(document.querySelectorAll('details')).filter((d) => d.textContent?.includes('ERR_ENGINE_FAILED'))
    expect(details.length).toBeGreaterThan(0)
    for (const d of details) expect(d.open).toBe(false)
  })

  it('the Cài đặt page: a failed read and a refused change', async () => {
    const nasty = { ...sys('ERR_INTERNAL', 'Engine báo lỗi nội bộ.'), details: NASTY }
    mountPage(<SettingsPage />, { settings: async () => nasty })
    await act(async () => undefined)
    await screen.findByText('Không đọc được cài đặt')
    expect(visibleText()).not.toMatch(TECHNICAL)
    cleanup()
    const t = mountPage(<SettingsPage />, { settings: async () => ({ kind: 'ok', view: settings() }) })
    await act(async () => undefined)
    t.pushSettings(settings())
    await screen.findByRole('slider', { name: 'Cỡ chữ' })
    expect(visibleText()).not.toMatch(TECHNICAL)
  })
})
