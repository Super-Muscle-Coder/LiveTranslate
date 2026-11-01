import { useRef } from 'react'
import styles from './FilePicker.module.css'

export type FilePickerProps = {
  // text of the button that opens the file chooser
  label: string
  // file types the chooser offers first, e.g. ".zip" (a hint to the user; the receiver does the real check)
  accept: string
  onPick: (file: File) => void
  // When given, the button calls this instead of opening the browser's chooser (the application window opens its own dialog
  // and hands the result on elsewhere); the look and the name of the button stay the same.
  onOpen?: (() => void) | undefined
  disabled?: boolean
  busy?: boolean
}

// A button that opens the browser's file chooser. The chooser input itself is hidden; the button is the control, so
// the keyboard and the screen reader meet one ordinary button.
export function FilePicker({ label, accept, onPick, onOpen, disabled = false, busy = false }: FilePickerProps) {
  const input = useRef<HTMLInputElement>(null)
  return (
    <>
      <button
        type="button"
        className={styles.button}
        disabled={disabled || busy}
        aria-busy={busy}
        onClick={() => (onOpen === undefined ? input.current?.click() : onOpen())}
      >
        {label}
      </button>
      {onOpen === undefined ? (
        <input
          ref={input}
          type="file"
          hidden
          accept={accept}
          tabIndex={-1}
          onChange={(e) => {
            const file = e.target.files?.[0]
            // Reset first, so choosing the same file again (after a failure) still fires a change.
            e.target.value = ''
            if (file !== undefined) onPick(file)
          }}
        />
      ) : null}
    </>
  )
}
