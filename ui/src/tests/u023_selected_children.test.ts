// U-023: a child with its own colour inside a chosen (lapis) cell must use the on-selected colour, never a muted one.
import { describe, expect, it } from 'vitest'
import { blocks, readSrc, tokenValue, contrast } from './css_support'

const MODES = ['light', 'dark'] as const
const FILES = {
  toggles: 'kit/components/ChoiceToggles/ChoiceToggles.module.css',
  segmented: 'kit/components/SegmentedControl/SegmentedControl.module.css',
  sideNav: 'kit/components/SideNav/SideNav.module.css',
}

describe('text drawn on the lapis fill', () => {
  it.each(MODES)('on-selected on selected-fill is at least 4.5:1 (%s)', (mode) => {
    expect(contrast(tokenValue('--color-on-selected', mode), tokenValue('--color-selected-fill', mode))).toBeGreaterThanOrEqual(4.5)
  })

  it('the key hint, its hidden twin and the waiting marker inside .on use on-selected', () => {
    const css = readSrc(FILES.toggles)
    for (const sel of ['.on .hint', '.on .hintHidden', '.on .marker']) {
      const b = blocks(css).find((x) => x.head.split(',').map((h) => h.trim()).includes(sel))
      expect(b, sel).toBeDefined()
      expect(b?.body, sel).toMatch(/color:\s*var\(--color-on-selected\)/)
    }
  })

  it('no rule for a child of a chosen state sets a colour other than on-selected', () => {
    for (const file of Object.values(FILES)) {
      for (const b of blocks(readSrc(file))) {
        const chosen = /\.(on|selected|active)\b|\.iconActive/.test(b.head)
        const child = /\.(on|selected|active)\s+\.|\.iconActive/.test(b.head)
        if (!chosen || !child) continue
        const m = /(?:^|[;\s])color\s*:\s*([^;]+)/.exec(b.body)
        if (m?.[1]) expect(m[1].trim(), `${file} ${b.head}`).toMatch(/^var\(--color-on-selected/)
      }
    }
  })
})
