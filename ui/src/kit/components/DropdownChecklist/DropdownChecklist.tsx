import { useId, useRef, useState } from 'react'
import type { FocusEvent, KeyboardEvent } from 'react'
import { Icon } from '../Icon/Icon'
import styles from './DropdownChecklist.module.css'

export type ChecklistItem = {
  value: string
  label: string
  // a sentence under the label that is read with it (why the item is locked); null = none
  description?: string | null
  checked: boolean
  // locked: shown, cannot be changed
  locked?: boolean
}

export type DropdownChecklistProps = {
  // the name of the control, drawn on the button and given to the list
  label: string
  // what is chosen, in one short line (the screen writes it; this component knows no language)
  summary: string
  items: ChecklistItem[]
  onToggle: (value: string) => void
  disabled?: boolean
}

// A button that drops down a list of boxes to tick, for a set of choices that can be long. The list has a fixed greatest height and
// scrolls inside itself (it never scrolls the page). Enter / Space on the button opens and closes; Esc closes and returns the focus
// to the button; focus leaving it (a press outside) closes.
export function DropdownChecklist({ label, summary, items, onToggle, disabled = false }: DropdownChecklistProps) {
  const [open, setOpen] = useState(false)
  const button = useRef<HTMLButtonElement>(null)
  const listId = useId()
  // a locked control keeps no list open
  const shown = open && !disabled

  // Focus leaving the control (a press elsewhere, Tab past the last box) closes the list. The root takes the focus itself when a press lands
  // on a part that cannot (the scroll bar, the gap between rows), so such a press does not count as leaving.
  const onBlur = (event: FocusEvent<HTMLDivElement>) => {
    const next = event.relatedTarget
    if (next instanceof Node && event.currentTarget.contains(next)) return
    setOpen(false)
  }

  const onKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    if (event.key !== 'Escape' || !shown) return
    event.stopPropagation()
    setOpen(false)
    button.current?.focus()
  }

  return (
    <div className={styles.root} tabIndex={-1} onKeyDown={onKeyDown} onBlur={onBlur}>
      <button
        type="button"
        ref={button}
        className={styles.button}
        aria-expanded={shown}
        aria-controls={listId}
        disabled={disabled}
        onClick={() => setOpen((v) => !v)}
      >
        <span className={styles.label}>{label}</span>
        <span className={styles.summary}>{summary}</span>
        <span className={shown ? styles.arrowOpen : styles.arrow} aria-hidden="true">
          <Icon name="chevron-down" size="sm" />
        </span>
      </button>
      <div id={listId} role="group" aria-label={label} className={styles.list} hidden={!shown} data-scrolls="inside">
        {items.map((item) => (
          <DropdownItem key={item.value} item={item} onToggle={onToggle} />
        ))}
      </div>
    </div>
  )
}

function DropdownItem({ item, onToggle }: { item: ChecklistItem; onToggle: (value: string) => void }) {
  const descriptionId = useId()
  const labelId = useId()
  const description = item.description ?? null
  const locked = item.locked === true
  return (
    <label className={locked ? styles.itemLocked : styles.item}>
      <input
        type="checkbox"
        className={styles.box}
        checked={item.checked}
        disabled={locked}
        aria-labelledby={labelId}
        aria-describedby={description === null ? undefined : descriptionId}
        onChange={() => onToggle(item.value)}
      />
      <span className={styles.text}>
        <span id={labelId}>{item.label}</span>
        {description === null ? null : (
          <span id={descriptionId} className={styles.description}>
            {description}
          </span>
        )}
      </span>
    </label>
  )
}
