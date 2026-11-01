// U-006c S2: what a person SEES. Every string drawn as text, except what is hidden from the eye or the reader on purpose:
// decoration (aria-hidden), text for assistive technology only (lt-visually-hidden) and glyphs (svg).
export function visibleStrings(root: ParentNode = document.body): string[] {
  const found: string[] = []
  const walk = (node: Node): void => {
    if (node.nodeType === Node.TEXT_NODE) {
      const text = (node.textContent ?? '').replace(/\s+/g, ' ').trim()
      if (text !== '') found.push(text)
      return
    }
    if (!(node instanceof Element)) return
    const tag = node.tagName.toLowerCase()
    if (tag === 'script' || tag === 'style' || tag === 'svg') return
    if (node.getAttribute('aria-hidden') === 'true' || node.classList.contains('lt-visually-hidden')) return
    // a closed disclosure shows its summary only
    if (tag === 'details' && !(node as HTMLDetailsElement).open) {
      node.querySelector(':scope > summary')?.childNodes.forEach(walk)
      return
    }
    node.childNodes.forEach(walk)
  }
  root.childNodes.forEach(walk)
  return found
}

// The strings that are not in the allowlist. Adding a string to a page means adding it to the list on purpose, with its reason.
export function unlisted(strings: readonly string[], allow: Readonly<Record<string, string>>): string[] {
  return strings.filter((s) => !(s in allow))
}
