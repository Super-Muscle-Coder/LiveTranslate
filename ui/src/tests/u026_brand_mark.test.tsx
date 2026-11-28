// U-026: the logo at the top of the navigation, in place of the words "Live Translate".
import { cleanup, render, screen, within } from '@testing-library/react'
import { existsSync, readdirSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { afterEach, describe, expect, it } from 'vitest'
import { BrandMark, SideNav } from '../kit'
import { tokenValue } from './css_support'

afterEach(cleanup)

const ROOT = process.cwd()
const ITEMS = [{ key: 'session', label: 'Mở phiên', icon: 'mic' as const }]

describe('U-026 the mark in the navigation', () => {
  it('the mark is an image with the accessible name, and the words are not drawn as text', () => {
    render(<SideNav ariaLabel="Các trang" brand={<BrandMark label="Live Translate" />} items={ITEMS} activeKey="session" onSelect={() => undefined} />)
    const nav = screen.getByRole('navigation', { name: 'Các trang' })
    expect(within(nav).getByRole('img', { name: 'Live Translate' })).toBeTruthy()
    expect(within(nav).queryByText('Live Translate')).toBeNull()
  })

  it('a mark without a name is decoration: hidden from assistive technology', () => {
    const { container } = render(<BrandMark />)
    expect(container.querySelector('[aria-hidden="true"]')).not.toBeNull()
    expect(screen.queryByRole('img')).toBeNull()
  })
})

describe('U-026 colour and file', () => {
  it('--color-brand-mark is declared for both themes with the two values', () => {
    expect(tokenValue('--color-brand-mark', 'light').toLowerCase()).toBe('#207cc7')
    expect(['#fff', '#ffffff']).toContain(tokenValue('--color-brand-mark', 'dark').toLowerCase())
  })

  it('the mark is painted with the token through a mask, and the image is a local file of the kit', () => {
    const css = readFileSync(join(ROOT, 'src/kit/components/BrandMark/BrandMark.module.css'), 'utf8')
    expect(css).toMatch(/background-color:\s*var\(--color-brand-mark\)/)
    const file = /mask-image:\s*url\('([^']+)'\)/.exec(css)?.[1] ?? ''
    expect(file).not.toMatch(/^([a-z]+:)?\/\//i)
    expect(existsSync(join(ROOT, 'src/kit/components/BrandMark', file))).toBe(true)
  })

  // dist/ may hold an older build (the tests run before the build): the check applies once dist/ was built with the mark
  const dist = join(ROOT, 'dist', 'assets')
  const builtWithMark = existsSync(dist) && readdirSync(dist).some((n) => n.endsWith('.css') && readFileSync(join(dist, n), 'utf8').includes('mask-image'))
  it.skipIf(!builtWithMark)('the build holds the mark picture', () => {
    expect(readdirSync(dist).some((n) => /^livetranslate_mark_blue_128.*\.png$/.test(n))).toBe(true)
  })
})
