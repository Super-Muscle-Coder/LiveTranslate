import { useEffect, useId, useRef } from 'react'
import styles from './EditableTable.module.css'

export type EditableRow = {
  key: string
  source: string
  target: string
  // accessible names of the three controls of the row (they carry the row number: "Thuật ngữ gốc, dòng 3")
  sourceLabel: string
  targetLabel: string
  removeLabel: string
  // sentence under the cell when its value is not acceptable; null = none
  sourceError: string | null
  targetError: string | null
}

export type EditableTableProps = {
  // accessible name of the table
  caption: string
  sourceHeader: string
  targetHeader: string
  // header of the column with the remove buttons (read by screen readers; nothing to see)
  actionHeader: string
  removeText: string
  // shown instead of the table body when there are no rows
  emptyText: string
  rows: readonly EditableRow[]
  onChange: (index: number, field: 'source' | 'target', value: string) => void
  onRemove: (index: number) => void
  disabled?: boolean
  // Ask for the focus on the source cell of one row. A new `token` is a new request (a row was just added).
  focusRequest?: { row: number; token: number } | null
}

// Two-column editable table. Every cell is a text field with its own name, so the whole table works from the keyboard
// (Tab moves across a row and down). After a row is removed the focus goes to the table, not to nowhere.
export function EditableTable({
  caption,
  sourceHeader,
  targetHeader,
  actionHeader,
  removeText,
  emptyText,
  rows,
  onChange,
  onRemove,
  disabled = false,
  focusRequest = null,
}: EditableTableProps) {
  const region = useRef<HTMLDivElement>(null)
  const removing = useRef(false)
  const idBase = useId()

  // A row was just added: focus its source cell.
  const handled = useRef<number | null>(null)
  useEffect(() => {
    if (focusRequest === null || handled.current === focusRequest.token) return
    handled.current = focusRequest.token
    region.current?.querySelector<HTMLInputElement>(`[data-cell="${focusRequest.row}-source"]`)?.focus()
  }, [focusRequest])

  // A row was just removed: the button that had the focus is gone, so bring the focus back to the table.
  useEffect(() => {
    if (!removing.current) return
    removing.current = false
    region.current?.focus()
  }, [rows.length])

  return (
    <div ref={region} className={styles.scroll} role="region" aria-label={caption} tabIndex={-1}>
      <table className={styles.table}>
        <caption className={styles.caption}>{caption}</caption>
        <thead>
          <tr>
            <th scope="col" className={styles.head}>
              {sourceHeader}
            </th>
            <th scope="col" className={styles.head}>
              {targetHeader}
            </th>
            <th scope="col" className={styles.head}>
              <span className={styles.hidden}>{actionHeader}</span>
            </th>
          </tr>
        </thead>
        <tbody>
          {rows.length === 0 ? (
            <tr>
              <td colSpan={3} className={styles.empty}>
                {emptyText}
              </td>
            </tr>
          ) : null}
          {rows.map((row, i) => (
            <tr key={row.key}>
              <td className={styles.cell}>
                <input
                  type="text"
                  className={row.sourceError === null ? styles.input : styles.inputError}
                  data-cell={`${i}-source`}
                  value={row.source}
                  disabled={disabled}
                  aria-label={row.sourceLabel}
                  aria-invalid={row.sourceError !== null}
                  aria-describedby={row.sourceError === null ? undefined : `${idBase}-${row.key}-s`}
                  onChange={(e) => onChange(i, 'source', e.target.value)}
                />
                {row.sourceError === null ? null : (
                  <p id={`${idBase}-${row.key}-s`} className={styles.error}>
                    {row.sourceError}
                  </p>
                )}
              </td>
              <td className={styles.cell}>
                <input
                  type="text"
                  className={row.targetError === null ? styles.input : styles.inputError}
                  data-cell={`${i}-target`}
                  value={row.target}
                  disabled={disabled}
                  aria-label={row.targetLabel}
                  aria-invalid={row.targetError !== null}
                  aria-describedby={row.targetError === null ? undefined : `${idBase}-${row.key}-t`}
                  onChange={(e) => onChange(i, 'target', e.target.value)}
                />
                {row.targetError === null ? null : (
                  <p id={`${idBase}-${row.key}-t`} className={styles.error}>
                    {row.targetError}
                  </p>
                )}
              </td>
              <td className={styles.cell}>
                <button
                  type="button"
                  className={styles.remove}
                  disabled={disabled}
                  aria-label={row.removeLabel}
                  onClick={() => {
                    removing.current = true
                    onRemove(i)
                  }}
                >
                  {removeText}
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
