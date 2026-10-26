import { useRef } from 'react'
import styles from './FilePicker.module.css'

export type FilePickerProps = {
  // text of the button that opens the file chooser
  label: string
  // file types the chooser offers first, e.g. ".zip" (a hint to the user; the receiver does the real check)
  accept: string
  onPick: (file: File) => void
  disabled?: boolean
  busy?: boolean
}

// A button that opens the browser's file chooser. The chooser input itself is hidden; the button is the control, so
// the keyboard and the screen reader meet one ordinary button.
export function FilePicker({ label, accept, onPick, disabled = false, busy = false }: FilePickerProps) {
  const input = useRef<HTMLInputElement>(null)
  return (
    <>
      <button
        type="button"
        className={styles.button}
        disabled={disabled || busy}
        aria-busy={busy}
        onClick={() => input.current?.click()}
      >
        {label}
      </button>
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
    </>
  )
}
