import { useEffect, useId, useLayoutEffect, useRef, useState } from 'react'
import type { KeyboardEvent } from 'react'
import { Icon } from '../Icon/Icon'
import type { IconName } from '../Icon/Icon'
import styles from './Select.module.css'

export type SelectOption = { value: string; label: string }

export type SelectProps = {
  id: string
  label: string
  options: readonly SelectOption[]
  value: string
  onChange: (value: string) => void
  disabled?: boolean
  // sentence under the field when the value is not acceptable; null = none
  error?: string | null
  // text shown (and read) when there is nothing to choose from
  emptyLabel?: string
  // the label is kept for assistive technology but not drawn (the card or the section already names the field)
  hideLabel?: boolean
  // true: the field takes the free width of a row of controls (it wraps to its own line when the row is narrow)
  grow?: boolean
  // a glyph before the value (what the field is: a microphone, a direction...)
  icon?: IconName
}

// How long the letters typed to jump to an option are remembered.
const TYPE_AHEAD_MS = 600

// A list box of our own (WAI-ARIA "select-only combobox"): the button keeps the focus, the highlighted option is named by
// aria-activedescendant. Keys: Enter / Space / ArrowDown open; ArrowUp, ArrowDown, Home, End move; Enter picks; Escape
// closes; Tab closes and goes on; typing letters jumps to the next option that starts with them. Leaving the button
// (a click anywhere else) closes the list.
export function Select({
  id,
  label,
  options,
  value,
  onChange,
  disabled = false,
  error = null,
  emptyLabel = '',
  hideLabel = false,
  grow = false,
  icon,
}: SelectProps) {
  const reactId = useId()
  const labelId = `${id}-label`
  const errorId = `${id}-error`
  const listId = `${id}-list${reactId.replace(/:/g, '')}`
  const optionId = (index: number) => `${id}-option-${index}`
  const [open, setOpen] = useState(false)
  const [active, setActive] = useState(0)
  const [openUp, setOpenUp] = useState(false)
  const typed = useRef('')
  const typedTimer = useRef<ReturnType<typeof setTimeout> | null>(null)
  const listRef = useRef<HTMLUListElement | null>(null)
  const rootRef = useRef<HTMLDivElement | null>(null)

  const selectedIndex = options.findIndex((o) => o.value === value)
  const locked = disabled || options.length === 0
  const shown = options.length === 0 ? emptyLabel : (options[selectedIndex]?.label ?? '')

  useEffect(
    () => () => {
      if (typedTimer.current !== null) clearTimeout(typedTimer.current)
    },
    [],
  )

  // A list that would run past the bottom of the window opens upwards when there is more room above.
  useLayoutEffect(() => {
    if (!open || listRef.current === null || rootRef.current === null) return
    const list = listRef.current.getBoundingClientRect()
    const root = rootRef.current.getBoundingClientRect()
    const viewport = rootRef.current.ownerDocument.documentElement.clientHeight
    setOpenUp(viewport > 0 && list.bottom > viewport && root.top > viewport - root.bottom)
  }, [open, options.length])

  const openList = () => {
    if (locked) return
    setActive(selectedIndex >= 0 ? selectedIndex : 0)
    setOpen(true)
  }
  const closeList = () => {
    setOpen(false)
    setOpenUp(false)
  }
  const pick = (index: number) => {
    const option = options[index]
    if (option !== undefined) onChange(option.value)
    closeList()
  }

  const onKeyDown = (event: KeyboardEvent<HTMLButtonElement>) => {
    if (locked) return
    const last = options.length - 1
    switch (event.key) {
      case 'ArrowDown':
        event.preventDefault()
        if (!open) openList()
        else setActive((current) => Math.min(last, current + 1))
        return
      case 'ArrowUp':
        event.preventDefault()
        if (!open) openList()
        else setActive((current) => Math.max(0, current - 1))
        return
      case 'Home':
        if (open) {
          event.preventDefault()
          setActive(0)
        }
        return
      case 'End':
        if (open) {
          event.preventDefault()
          setActive(last)
        }
        return
      case 'Enter':
      case ' ':
        event.preventDefault()
        if (open) pick(active)
        else openList()
        return
      case 'Escape':
        if (open) {
          event.preventDefault()
          closeList()
        }
        return
      case 'Tab':
        closeList()
        return
      default:
        break
    }
    if (event.key.length === 1 && !event.ctrlKey && !event.metaKey && !event.altKey) {
      typed.current += event.key.toLowerCase()
      if (typedTimer.current !== null) clearTimeout(typedTimer.current)
      typedTimer.current = setTimeout(() => {
        typed.current = ''
      }, TYPE_AHEAD_MS)
      // One letter: look from the option after the current one; several letters: the current one may already match.
      const from = Math.max(0, open ? active : selectedIndex) + (typed.current.length === 1 ? 1 : 0)
      const ordered = Array.from({ length: options.length }, (_, i) => (from + i) % options.length)
      const hit = ordered.find((i) => options[i]?.label.toLowerCase().startsWith(typed.current))
      if (hit !== undefined) {
        if (open) setActive(hit)
        else onChange(options[hit]?.value ?? value)
      }
    }
  }

  return (
    <div className={`${styles.field} ${grow ? styles.grow : ''}`} ref={rootRef}>
      <label id={labelId} htmlFor={id} className={hideLabel ? 'lt-visually-hidden' : styles.label}>
        {label}
      </label>
      <div className={styles.anchor}>
        <button
          id={id}
          type="button"
          role="combobox"
          className={error === null ? styles.control : styles.controlError}
          data-value={value}
          disabled={locked}
          aria-haspopup="listbox"
          aria-expanded={open}
          aria-controls={listId}
          aria-labelledby={labelId}
          aria-activedescendant={open && options.length > 0 ? optionId(active) : undefined}
          aria-invalid={error !== null}
          aria-describedby={error === null ? undefined : errorId}
          onClick={() => (open ? closeList() : openList())}
          onBlur={closeList}
          onKeyDown={onKeyDown}
        >
          {icon === undefined ? null : (
            <span className={styles.lead}>
              <Icon name={icon} size="sm" />
            </span>
          )}
          <span className={styles.shown}>{shown}</span>
          <span className={open ? styles.chevronOpen : styles.chevron}>
            <Icon name="chevron-down" size="sm" />
          </span>
        </button>
        {open ? (
          <ul id={listId} ref={listRef} role="listbox" aria-labelledby={labelId} className={openUp ? styles.listUp : styles.list}>
            {options.map((option, index) => (
              <li
                key={option.value}
                id={optionId(index)}
                role="option"
                aria-selected={index === selectedIndex}
                data-value={option.value}
                className={index === active ? styles.optionActive : index === selectedIndex ? styles.optionChosen : styles.option}
                onMouseDown={(event) => event.preventDefault()}
                onMouseMove={() => setActive(index)}
                onClick={() => pick(index)}
              >
                <span>{option.label}</span>
                {index === selectedIndex ? <Icon name="check" size="sm" /> : null}
              </li>
            ))}
          </ul>
        ) : null}
      </div>
      {error === null ? null : (
        <p id={errorId} className={styles.error}>
          {error}
        </p>
      )}
    </div>
  )
}
