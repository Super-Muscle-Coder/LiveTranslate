import { useEffect, useId, useRef } from 'react'
import type { KeyboardEvent } from 'react'
import { Icon } from '../Icon/Icon'
import styles from './AlertDialog.module.css'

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

  useEffect(() => {
    const button = action.current
    const opener = button?.ownerDocument.activeElement ?? null
    button?.focus()
    return () => {
      if (opener instanceof HTMLElement) opener.focus()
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
