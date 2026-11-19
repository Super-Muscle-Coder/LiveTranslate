import type { ReactNode } from 'react'
import styles from './DataTable.module.css'

export type DataTableRow = { key: string; cells: readonly ReactNode[] }

export type DataTableProps = {
  // accessible name of the table (also names the scrolling region that holds it)
  caption: string
  columns: readonly string[]
  rows: readonly DataTableRow[]
  // how near the table is to the light (the rim of its edge)
  rim?: 'strong' | 'mid' | 'soft'
}

// A read-only table. The first cell of every row is its row header, so a screen reader announces which item a cell
// belongs to. The scrolling region can take focus, so a narrow window can still be scrolled with the keyboard.
export function DataTable({ caption, columns, rows, rim = 'mid' }: DataTableProps) {
  return (
    <div className={`${styles.scroll} ${rim === 'strong' ? styles.rimStrong : rim === 'soft' ? styles.rimSoft : ''}`} role="region" aria-label={caption} tabIndex={0}>
      <table className={styles.table}>
        <caption className={styles.caption}>{caption}</caption>
        <thead>
          <tr>
            {columns.map((name) => (
              <th key={name} scope="col" className={styles.head}>
                {name}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.key}>
              {row.cells.map((cell, i) =>
                i === 0 ? (
                  <th key={i} scope="row" className={styles.rowHead}>
                    {cell}
                  </th>
                ) : (
                  <td key={i} className={styles.cell}>
                    {cell}
                  </td>
                ),
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
