// Keys that choose the language to hear (plan U-007b D3): Space = the next one, 1-9 = the N-th. Pure: it only reads the event and
// says what the key means; use_listen.ts acts on it.

export type ListenKeyAction = { kind: 'next' } | { kind: 'position'; position: number }

// Somebody is typing, picking from a list or answering a dialog: the keys belong to that control.
const OWN_KEYS = 'input, textarea, select, [contenteditable=""], [contenteditable="true"], [role="textbox"], [role="combobox"], [role="listbox"], [role="option"], [role="dialog"], [role="alertdialog"], [role="slider"], [role="spinbutton"]'
// A focused control that Space activates by itself: Space is left to it (otherwise one press would do two things), except the
// group of language buttons, whose Space is the shortcut (the press is stopped from clicking the focused button as well).
const ACTIVATED_BY_SPACE = 'button, a[href], summary, [role="button"], [role="switch"], [role="checkbox"], [role="radio"], [role="tab"], [role="menuitem"]'
const OWN_GROUP = '[data-choice-toggles]'

type KeyLike = { key: string; ctrlKey: boolean; altKey: boolean; metaKey: boolean; repeat: boolean; defaultPrevented: boolean }

function elementOf(target: EventTarget | null): Element | null {
  return target !== null && typeof (target as Element).closest === 'function' ? (target as Element) : null
}

export function listenKeyAction(event: KeyLike, target: EventTarget | null): ListenKeyAction | null {
  if (event.defaultPrevented || event.ctrlKey || event.altKey || event.metaKey) return null
  const element = elementOf(target)
  if (element !== null && element.closest(OWN_KEYS) !== null) return null
  if (event.key === ' ' || event.key === 'Spacebar') {
    if (event.repeat) return null
    if (element !== null && element.closest(OWN_GROUP) === null && element.closest(ACTIVATED_BY_SPACE) !== null) return null
    return { kind: 'next' }
  }
  if (/^[1-9]$/.test(event.key)) return { kind: 'position', position: Number(event.key) }
  return null
}

// Whether the key press that was acted on must also be kept from its default (a click on the focused button, a page scroll).
export function isSpace(event: { key: string }): boolean {
  return event.key === ' ' || event.key === 'Spacebar'
}
