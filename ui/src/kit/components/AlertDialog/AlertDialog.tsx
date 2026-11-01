import { useEffect, useId, useRef } from 'react'
import type { KeyboardEvent } from 'react'
import { Icon } from '../Icon/Icon'
import styles from './AlertDialog.module.css'

// After the first focus request the dialog asks once more at this time (ms), whatever happened in between.
const FOCUS_LATE_CLAIM_MS = 300

export type AlertDialogProps = {
  title: string
  message: string
  // a line with a turning mark under the message (what is happening now); null = none
  progressText: string | null
  actionLabel: string
  onAction: () => void
  // the action is running: the button stays where it is (focus is kept) but does nothing and shows the mark
  busy: boolean
}

// A warning that stops the page behind it until its cause is gone (role "alertdialog"). It cannot be dismissed: Escape does
// nothing, because there is nothing to close it to; the owner takes it away when the cause is gone. Focus goes to the one
// button when it appears and back to where it was when it goes. The owner makes the page behind it `inert`.
export function AlertDialog({ title, message, progressText, actionLabel, onAction, busy }: AlertDialogProps) {
  const titleId = useId()
  const messageId = useId()
  const action = useRef<HTMLButtonElement>(null)

  // The dialog owns the focus while it is open: on mount, and again whenever the focus leaves it (it fell to the body because
  // the element that had it became inert, or went to the page behind). A hand check once saw activeElement stay on BODY until Tab,
  // and no single focus() call at mount can be trusted to be the last word, so the dialog watches the focus instead of asking once.
  useEffect(() => {
    const button = action.current
    if (button === null) return
    const doc = button.ownerDocument
    const opener = doc.activeElement
    const dialogHasFocus = () => button.closest('[role="alertdialog"]')?.contains(doc.activeElement) === true
    const claim = () => {
      if (!dialogHasFocus()) button.focus()
    }
    button.focus()
    const frame = requestAnimationFrame(claim)
    const late = setTimeout(claim, FOCUS_LATE_CLAIM_MS)
    // focus left an element: look where it went once the browser has settled it (activeElement is body during the event itself)
    let pending: ReturnType<typeof setTimeout> | null = null
    const onFocusOut = () => {
      if (pending !== null) clearTimeout(pending)
      pending = setTimeout(() => {
        pending = null
        claim()
      }, 0)
    }
    // Tab pressed while the focus is on the body (or the page behind): it goes to the dialog's one button
    const onDocumentKey = (event: globalThis.KeyboardEvent) => {
      if (event.key === 'Tab' && !dialogHasFocus()) {
        event.preventDefault()
        button.focus()
      }
    }
    doc.addEventListener('focusout', onFocusOut, true)
    doc.addEventListener('keydown', onDocumentKey, true)
    return () => {
      cancelAnimationFrame(frame)
      clearTimeout(late)
      if (pending !== null) clearTimeout(pending)
      doc.removeEventListener('focusout', onFocusOut, true)
      doc.removeEventListener('keydown', onDocumentKey, true)
      if (opener instanceof HTMLElement && opener !== doc.body) opener.focus()
    }
  }, [])

  function onKeyDown(event: KeyboardEvent<HTMLDivElement>): void {
    // one control: Tab stays on it; Escape has nothing to close
    if (event.key === 'Tab' || event.key === 'Escape') {
      event.preventDefault()
      action.current?.focus()
    }
  }

  return (
    <div className={styles.overlay}>
      <div
        className={styles.dialog}
        role="alertdialog"
        aria-modal="true"
        aria-labelledby={titleId}
        aria-describedby={messageId}
        onKeyDown={onKeyDown}
      >
        <div className={styles.head}>
          <span className={styles.mark}>
            <Icon name="warning" />
          </span>
          <h2 id={titleId} className={styles.title}>
            {title}
          </h2>
        </div>
        <p id={messageId} className={styles.message}>
          {message}
        </p>
        {progressText === null ? null : (
          <div className={styles.progress} role="status">
            <Icon name="spinner" size="sm" />
            {progressText}
          </div>
        )}
        <div className={styles.actions}>
          <button ref={action} type="button" className={styles.action} aria-disabled={busy} aria-busy={busy} onClick={busy ? undefined : onAction}>
            {busy ? <Icon name="spinner" size="sm" /> : null}
            {actionLabel}
          </button>
        </div>
      </div>
    </div>
  )
}
