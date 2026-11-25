// U-007b Việc 5.1: the language packs page lives in Settings > Advanced, closed until somebody opens it.
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { ManagePacksUiRouters } from '../../../../logic/workflows/manage_packs_ui/routers'
import type { ManageSettingsUiRouters, SettingsView } from '../../../../logic/workflows/manage_settings_ui/routers'
import { testInterfaceText } from '../../../../tests/interface_text_support'
import { LogicContext } from '../../../logic_context'
import type { LogicRouters } from '../../../logic_context'
import { fakeNativeDialogs } from '../../../tests/fake_native_dialogs'
import { SettingsPage } from '../SettingsPage'

afterEach(cleanup)

const FONT = { percent: 100, min: 50, max: 300, step: 10, percentScale: 100 }
const settingsView: SettingsView = {
  uiLanguage: 'vi',
  readLanguage: null,
  fontScale: 1,
  fontScaleText: '100%',
  theme: 'system',
  showSourceLine: true,
  measurementMode: false,
  canSmaller: true,
  canLarger: true,
  fontControl: FONT,
  timing: { sliderCommitMs: 600, savedNoticeMs: 3000 },
  selection: { sourceLang: 'vi', targetLang: 'en', sessionMode: 'one_way', conversationLanguages: [], deviceName: null, hostApi: null, measurementMode: false },
}

function mount(language: 'vi' | 'en' = 'vi') {
  let push: (v: SettingsView) => void = () => undefined
  const manageSettings = {
    load: vi.fn(async () => {
      act(() => push(settingsView))
      return { kind: 'ok' as const, view: settingsView }
    }),
    subscribe: vi.fn((l: (v: SettingsView) => void) => {
      push = l
      return () => undefined
    }),
  }
  const managePacks = {
    list: vi.fn(async () => ({
      kind: 'ok' as const,
      view: {
        rows: [
          { packId: 'asr-vi', version: '1.0.0', kindText: 'Nhận dạng giọng nói', languagesText: 'Tiếng Việt', directionsText: '', scopeText: 'Tiếng Việt', sizeText: '1 MB', integrityText: 'Toàn vẹn', integrityTone: 'ok' as const, licenseName: 'MIT', originText: 'Có sẵn', removeConfirmText: 'Gỡ?' },
        ],
        emptyText: null,
        checkFailed: false,
      },
    })),
    licenses: vi.fn(async () => ({ kind: 'ok' as const, view: { entries: [] } })),
    subscribeUpload: vi.fn(() => () => undefined),
    subscribeChecks: vi.fn(() => () => undefined),
  }
  const interfaceText = testInterfaceText(language)
  const routers = {
    manageSettings: manageSettings as unknown as ManageSettingsUiRouters,
    managePacks: managePacks as unknown as ManagePacksUiRouters,
    exportDiagnostics: { exportAndSave: vi.fn(), supportText: () => 'x' },
    nativeDialogs: fakeNativeDialogs().routers,
    interfaceText,
  } as unknown as LogicRouters
  render(
    <LogicContext.Provider value={routers}>
      <SettingsPage />
    </LogicContext.Provider>,
  )
  return { managePacks }
}

const summary = () => screen.getByText('Nâng cao').closest('summary') as HTMLElement
const open = async () => {
  const details = summary().parentElement as HTMLDetailsElement
  await act(async () => {
    details.open = true
    fireEvent(details, new Event('toggle'))
  })
}

describe('Settings > Advanced', () => {
  it('a section named "Nâng cao" exists and is closed; the packs page is not even started (no call to the engine) until it is opened', async () => {
    const t = mount()
    await screen.findByRole('slider', { name: 'Cỡ chữ' })
    const details = summary().parentElement as HTMLDetailsElement
    expect(details.open).toBe(false)
    expect(t.managePacks.list).not.toHaveBeenCalled()
    expect(screen.queryByText('Thêm gói')).toBeNull()
  })

  it('opened, it shows the packs page: the add button, the check button, the table of packs and the licenses; the list is read once', async () => {
    const t = mount()
    await screen.findByRole('slider', { name: 'Cỡ chữ' })
    await open()
    expect(await screen.findByText('asr-vi 1.0.0')).toBeTruthy()
    expect(screen.getByText('Thêm gói')).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Kiểm tra gói' })).toBeTruthy()
    expect(screen.getByText('Giấy phép', { selector: 'h2, h3, h4' })).toBeTruthy()
    expect(t.managePacks.list).toHaveBeenCalledTimes(1)
  })

  it('the embedded page brings no second page heading (the page has one)', async () => {
    mount()
    await screen.findByRole('slider', { name: 'Cỡ chữ' })
    await open()
    await screen.findByText('asr-vi 1.0.0')
    expect(screen.getAllByRole('heading', { level: 1 })).toHaveLength(1)
  })

  it('in English the section and the packs page are English', async () => {
    mount('en')
    await screen.findByRole('slider', { name: 'Text size' })
    const advanced = screen.getByText('Advanced').closest('summary')?.parentElement as HTMLDetailsElement
    await act(async () => {
      advanced.open = true
      fireEvent(advanced, new Event('toggle'))
    })
    expect(await screen.findByText('Add a pack')).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Check the packs' })).toBeTruthy()
  })
})
