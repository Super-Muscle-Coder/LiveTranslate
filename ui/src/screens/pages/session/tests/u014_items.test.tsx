// U-014 items 7 and 8: the way to the packs is offered when a pack is missing for the choice; the tag of a translation row is
// separated from its text by a real space.
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { TurnCard } from '../../../../kit'
import { PAGE_KEYS, PAGE_SECTIONS } from '../../../page_keys'
import { SessionPage } from '../SessionPage'
import { mountPage, setupView, stubFrames, sys } from './support'

beforeEach(stubFrames)
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

const OPEN = 'Mở trang Gói ngôn ngữ'
const ready = () => screen.findByLabelText('Chọn micro')

describe('item 7: the button to the packs', () => {
  it('no recognition pack at all: the button is there and goes to the packs section of the settings', async () => {
    const t = mountPage(<SessionPage />, {
      settingsEnabled: true,
      fakes: { prepare: vi.fn(async () => ({ kind: 'ok', view: setupView({ oneWay: { sources: [], targets: {} }, selectedSourceLang: '', selectedTargetLang: '', noLanguageText: 'Chưa có gói nhận dạng giọng nói.' }) })) },
    })
    await ready()
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: OPEN }))
    })
    expect(t.goTo).toHaveBeenCalledWith(PAGE_KEYS.settings, PAGE_SECTIONS.settingsAdvanced)
  })

  it('a Start refused with ERR_PACK_MISSING (a pack is missing for the choice): the button appears beside the sentence', async () => {
    mountPage(<SessionPage />, { settingsEnabled: true, fakes: { start: vi.fn(async () => sys('ERR_PACK_MISSING', 'Thiếu gói ngôn ngữ.')) } })
    await ready()
    expect(screen.queryByRole('button', { name: OPEN })).toBeNull()
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Bắt đầu' }))
    })
    expect(screen.getByRole('button', { name: OPEN })).toBeTruthy()
  })

  it('U-022: a Start refused with ERR_PACK_INVALID (a damaged pack): the button appears and goes to Settings, Advanced', async () => {
    const t = mountPage(<SessionPage />, { settingsEnabled: true, fakes: { start: vi.fn(async () => sys('ERR_PACK_INVALID', 'Gói bị hỏng.')) } })
    await ready()
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Bắt đầu' }))
    })
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: OPEN }))
    })
    expect(t.goTo).toHaveBeenCalledWith(PAGE_KEYS.settings, PAGE_SECTIONS.settingsAdvanced)
  })

  it('another refusal, or the settings page being off: no button', async () => {
    mountPage(<SessionPage />, { settingsEnabled: true, fakes: { start: vi.fn(async () => sys('ERR_MIC_BUSY', 'Micro đang bận.')) } })
    await ready()
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Bắt đầu' }))
    })
    expect(screen.queryByRole('button', { name: OPEN })).toBeNull()
    cleanup()
    mountPage(<SessionPage />, { settingsEnabled: false, fakes: { start: vi.fn(async () => sys('ERR_PACK_MISSING', 'Thiếu gói ngôn ngữ.')) } })
    await ready()
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Bắt đầu' }))
    })
    expect(screen.queryByRole('button', { name: OPEN })).toBeNull()
  })
})

describe('item 8: tag and text', () => {
  it('the text content of a translation row reads "EN I\'d", never "ENI\'d"', () => {
    const { container } = render(
      <TurnCard sourceStable="Tôi sẽ" sourceTentative="" sourceLang="vi" spokenLabel={null} translations={[{ key: 'en', lang: 'en', tag: 'EN', label: 'Tiếng Anh', text: "I'd", order: 0 }]} settled />,
    )
    const row = container.querySelector('p[lang="en"]')
    expect(row?.textContent).toBe("EN I'd")
  })
})
