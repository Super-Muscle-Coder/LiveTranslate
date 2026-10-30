import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'
import { ExternalLink, StatusLive, StepList } from '../kit'

afterEach(cleanup)

describe('U-004 kit components', () => {
  it('ExternalLink is a link with its label and address, and it cuts the opener and the referrer', () => {
    render(<ExternalLink href="ms-settings:privacy-microphone" label="Mở Cài đặt" />)
    const link = screen.getByRole('link', { name: 'Mở Cài đặt' })
    expect(link.getAttribute('href')).toBe('ms-settings:privacy-microphone')
    expect(link.getAttribute('rel')).toBe('noopener noreferrer')
    expect(link.getAttribute('target')).toBeNull()
  })

  it('StepList is a real ordered list with one item per step', () => {
    render(<StepList steps={['một', 'hai', 'ba']} />)
    const list = screen.getByRole('list')
    expect(list.tagName).toBe('OL')
    expect(screen.getAllByRole('listitem').map((i) => i.textContent)).toEqual(['một', 'hai', 'ba'])
  })

  it('StatusLive is a polite status region that stays on the page while empty', () => {
    const { rerender } = render(<StatusLive text="" />)
    const region = screen.getByRole('status')
    expect(region.getAttribute('aria-live')).toBe('polite')
    expect(region.textContent).toBe('')
    rerender(<StatusLive text="Đang đo máy" />)
    expect(screen.getByRole('status')).toBe(region)
    expect(region.textContent).toBe('Đang đo máy')
  })
})
