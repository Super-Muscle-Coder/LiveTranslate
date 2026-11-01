// U-006a Việc 5: with only "Mở phiên" and "Cài đặt" on, nothing a person reads may send them to a page that is hidden.
import { act, cleanup, fireEvent, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { LAYER_CONFIGS } from '../configs/layer_configs'
import { CHECK_MACHINE_UI_CONFIGS } from '../logic/workflows/check_machine_ui/configs'
import { CHOOSE_SESSION_CONFIGS } from '../logic/workflows/choose_session/configs'
import { SHOW_SUBTITLES_CONFIGS } from '../logic/workflows/show_subtitles/configs'
import { SessionPage } from '../screens/pages/session/SessionPage'
import { SettingsPage } from '../screens/pages/settings/SettingsPage'
import { board, guide, machineReady, mountPage, probeView, setupView, settings, stubFrames, frame } from '../screens/pages/session/tests/support'

beforeEach(stubFrames)
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

// A way to the hidden pages: the word "trang" (or "Mở trang") followed by the name of one of them.
const HIDDEN = /(trang|Mở trang|tab|mục)\s+(Gói ngôn ngữ|Thuật ngữ|Chẩn đoán|Kiểm tra máy|Kết nối)/i

const strings = (value: unknown): string[] => {
  if (typeof value === 'string') return [value]
  if (Array.isArray(value)) return value.flatMap(strings)
  if (value !== null && typeof value === 'object') return Object.values(value).flatMap(strings)
  return []
}

describe('no sentence points to a hidden page', () => {
  it('the layer messages (every error sentence of the engine, the guides) never name one', () => {
    for (const text of strings(LAYER_CONFIGS)) expect(text, text).not.toMatch(HIDDEN)
  })

  it('the sentences of the logic tiers that reach the Mở phiên page never name one', () => {
    for (const text of [...strings(CHOOSE_SESSION_CONFIGS), ...strings(SHOW_SUBTITLES_CONFIGS), ...strings(CHECK_MACHINE_UI_CONFIGS)]) {
      expect(text, text).not.toMatch(HIDDEN)
    }
  })

  it('ERR_PACK_MISSING is the sentence without a page (plan Việc 5)', () => {
    expect(LAYER_CONFIGS.resultMessages.errors.ERR_PACK_MISSING).toBe('Thiếu gói ngôn ngữ hoặc tài nguyên đi kèm. Hãy cài lại ứng dụng.')
  })

  it('the Mở phiên page, in the states that carry advice, shows no way to a hidden page', async () => {
    const noPack = mountPage(<SessionPage />, {
      fakes: {
        prepare: vi.fn(async () => ({ kind: 'ok', view: setupView({ directions: [], selectedDirectionId: null, noDirectionText: CHOOSE_SESSION_CONFIGS.noDirectionText }) })),
        probe: vi.fn(async () => ({ kind: 'ok', view: probeView({ severity: 'problem', statusText: 'Không mở được micro này.', guide }) })),
        start: vi.fn(async () => ({ kind: 'rejected', origin: 'system', code: 'ERR_PACK_MISSING', message: LAYER_CONFIGS.resultMessages.errors.ERR_PACK_MISSING, fieldErrors: {} })),
      },
      machine: { ...machineReady, severity: 'caution', tierText: 'Mức tối thiểu', adviceTexts: ['Đóng bớt chương trình khác.'] },
    })
    await screen.findByLabelText('Chọn micro')
    noPack.push(board({ noticeText: 'Micro đang im lặng.', noticeSeverity: 'warning', noticeGuide: guide }))
    await frame()
    expect(document.body.textContent ?? '').not.toMatch(HIDDEN)
    expect(screen.queryByRole('button', { name: /Mở trang/ })).toBeNull()
    expect(screen.queryByRole('link', { name: /trang/ })).toBeNull()
  })

  it('the same page with a pack error after Start', async () => {
    mountPage(<SessionPage />, {
      fakes: {
        start: vi.fn(async () => ({ kind: 'rejected', origin: 'system', code: 'ERR_PACK_MISSING', message: LAYER_CONFIGS.resultMessages.errors.ERR_PACK_MISSING, fieldErrors: {} })),
      },
    })
    await screen.findByLabelText('Chọn micro')
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Bắt đầu' }))
    })
    expect((await screen.findByRole('alert')).textContent).toBe('Thiếu gói ngôn ngữ hoặc tài nguyên đi kèm. Hãy cài lại ứng dụng.')
    expect(document.body.textContent ?? '').not.toMatch(HIDDEN)
  })

  it('the Cài đặt page names none', async () => {
    const t = mountPage(<SettingsPage />, { settings: async () => ({ kind: 'ok', view: settings() }) })
    await act(async () => undefined)
    t.pushSettings(settings())
    await screen.findByRole('slider', { name: 'Cỡ chữ' })
    expect(document.body.textContent ?? '').not.toMatch(HIDDEN)
  })
})
