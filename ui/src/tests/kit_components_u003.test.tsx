// U-003 kit components, one by one (accessibility behaviour that cannot be seen in the page tests).
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { useState } from 'react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { ConfirmDialog, DataTable, Disclosure, EditableTable, FilePicker, ProgressBar, ScrollText, Toggle } from '../kit'
import type { EditableRow } from '../kit'

afterEach(cleanup)

describe('ConfirmDialog', () => {
  function Host({ onConfirm = () => undefined }: { onConfirm?: () => void }) {
    const [open, setOpen] = useState(false)
    return (
      <>
        <button type="button" onClick={() => setOpen(true)}>
          mở
        </button>
        {open ? (
          <ConfirmDialog
            title="Hỏi"
            message="Có chắc không?"
            confirmLabel="Chắc"
            cancelLabel="Thôi"
            onConfirm={() => {
              onConfirm()
              setOpen(false)
            }}
            onCancel={() => setOpen(false)}
          />
        ) : null}
      </>
    )
  }

  it('is a modal alertdialog named by its title and described by its message', () => {
    render(<Host />)
    fireEvent.click(screen.getByRole('button', { name: 'mở' }))
    const dialog = screen.getByRole('alertdialog', { name: 'Hỏi' })
    expect(dialog.getAttribute('aria-modal')).toBe('true')
    expect(dialog.getAttribute('aria-describedby')).toBeTruthy()
    expect(document.getElementById(dialog.getAttribute('aria-describedby') ?? '')?.textContent).toBe('Có chắc không?')
  })

  it('focus goes to the safe answer, Tab wraps between the two buttons both ways, Escape cancels', () => {
    render(<Host />)
    fireEvent.click(screen.getByRole('button', { name: 'mở' }))
    const dialog = screen.getByRole('alertdialog')
    const cancel = within(dialog).getByRole('button', { name: 'Thôi' })
    const confirm = within(dialog).getByRole('button', { name: 'Chắc' })
    expect(document.activeElement).toBe(cancel)
    cancel.focus()
    fireEvent.keyDown(dialog, { key: 'Tab', shiftKey: true })
    expect(document.activeElement).toBe(confirm)
    fireEvent.keyDown(dialog, { key: 'Tab' })
    expect(document.activeElement).toBe(cancel)
    fireEvent.keyDown(dialog, { key: 'Escape' })
    expect(screen.queryByRole('alertdialog')).toBeNull()
  })

  it('focus returns to the control that opened it', () => {
    render(<Host />)
    const opener = screen.getByRole('button', { name: 'mở' })
    opener.focus()
    fireEvent.click(opener)
    fireEvent.click(screen.getByRole('button', { name: 'Thôi' }))
    expect(document.activeElement).toBe(opener)
  })

  it('confirming calls onConfirm once', () => {
    const onConfirm = vi.fn()
    render(<Host onConfirm={onConfirm} />)
    fireEvent.click(screen.getByRole('button', { name: 'mở' }))
    fireEvent.click(screen.getByRole('button', { name: 'Chắc' }))
    expect(onConfirm).toHaveBeenCalledTimes(1)
  })
})

describe('EditableTable', () => {
  const rows = (n: number): EditableRow[] =>
    Array.from({ length: n }, (_, i) => ({
      key: String(i),
      source: `s${i}`,
      target: `t${i}`,
      sourceLabel: `Gốc ${i + 1}`,
      targetLabel: `Dịch ${i + 1}`,
      removeLabel: `Xóa ${i + 1}`,
      sourceError: null,
      targetError: null,
    }))
  const table = (props: Partial<Parameters<typeof EditableTable>[0]> = {}) => (
    <EditableTable
      caption="Bảng"
      sourceHeader="Gốc"
      targetHeader="Dịch"
      actionHeader="Xóa dòng"
      removeText="Xóa"
      emptyText="Trống"
      rows={rows(2)}
      onChange={() => undefined}
      onRemove={() => undefined}
      {...props}
    />
  )

  it('every cell is a text field with its own name; the headers are column headers', () => {
    render(table())
    expect(screen.getAllByRole('textbox')).toHaveLength(4)
    expect((screen.getByLabelText('Gốc 2') as HTMLInputElement).value).toBe('s1')
    expect(screen.getAllByRole('columnheader').map((h) => h.textContent)).toEqual(['Gốc', 'Dịch', 'Xóa dòng'])
  })

  it('edits and removals are reported with the row index', () => {
    const onChange = vi.fn()
    const onRemove = vi.fn()
    render(table({ onChange, onRemove }))
    fireEvent.change(screen.getByLabelText('Dịch 2'), { target: { value: 'mới' } })
    fireEvent.click(screen.getByRole('button', { name: 'Xóa 1' }))
    expect(onChange).toHaveBeenCalledWith(1, 'target', 'mới')
    expect(onRemove).toHaveBeenCalledWith(0)
  })

  it('no rows: the empty text instead of the body', () => {
    render(table({ rows: [] }))
    expect(screen.getByText('Trống')).toBeTruthy()
    expect(screen.queryByRole('textbox')).toBeNull()
  })

  it('an error is tied to its field (aria-invalid + aria-describedby) and only that field', () => {
    const withError = rows(2).map((r, i) => (i === 1 ? { ...r, sourceError: 'Sai rồi' } : r))
    render(table({ rows: withError }))
    const bad = screen.getByLabelText('Gốc 2')
    expect(bad.getAttribute('aria-invalid')).toBe('true')
    expect(document.getElementById(bad.getAttribute('aria-describedby') ?? '')?.textContent).toBe('Sai rồi')
    expect(screen.getByLabelText('Gốc 1').getAttribute('aria-invalid')).toBe('false')
    expect(screen.getByLabelText('Dịch 2').getAttribute('aria-invalid')).toBe('false')
  })

  it('a focus request puts the focus in the source cell of that row, once per token', () => {
    const { rerender } = render(table({ focusRequest: { row: 1, token: 1 } }))
    expect(document.activeElement).toBe(screen.getByLabelText('Gốc 2'))
    screen.getByLabelText('Gốc 1').focus()
    rerender(table({ focusRequest: { row: 1, token: 1 } }))
    expect(document.activeElement).toBe(screen.getByLabelText('Gốc 1')) // same token: not stolen back
    rerender(table({ focusRequest: { row: 0, token: 2 } }))
    expect(document.activeElement).toBe(screen.getByLabelText('Gốc 1'))
  })

  it('after a row is removed the focus goes to the table region', () => {
    function Host() {
      const [list, setList] = useState(rows(3))
      return table({ rows: list, onRemove: (i) => setList((l) => l.filter((_, k) => k !== i)) })
    }
    render(<Host />)
    screen.getByRole('button', { name: 'Xóa 2' }).focus()
    fireEvent.click(screen.getByRole('button', { name: 'Xóa 2' }))
    expect(screen.getAllByRole('textbox')).toHaveLength(4)
    expect(document.activeElement).toBe(screen.getByRole('region', { name: 'Bảng' }))
  })

  it('disabled: every field and button is disabled', () => {
    render(table({ disabled: true }))
    for (const box of screen.getAllByRole('textbox')) expect((box as HTMLInputElement).disabled).toBe(true)
    for (const b of screen.getAllByRole('button')) expect((b as HTMLButtonElement).disabled).toBe(true)
  })
})

describe('ProgressBar', () => {
  it('known amount: aria-valuenow, words as value text and a polite live region', () => {
    render(<ProgressBar label="Tải" percent={42.4} valueText="Đang tải lên 40%" />)
    const bar = screen.getByRole('progressbar', { name: 'Tải' })
    expect(bar.getAttribute('aria-valuenow')).toBe('42')
    expect(bar.getAttribute('aria-valuemin')).toBe('0')
    expect(bar.getAttribute('aria-valuemax')).toBe('100')
    expect(bar.getAttribute('aria-valuetext')).toBe('Đang tải lên 40%')
    expect(screen.getByText('Đang tải lên 40%').getAttribute('aria-live')).toBe('polite')
  })

  it('unknown amount: no aria-valuenow', () => {
    render(<ProgressBar label="Tải" percent={null} valueText="Đang kiểm" />)
    expect(screen.getByRole('progressbar').hasAttribute('aria-valuenow')).toBe(false)
  })

  it.each([
    [-5, '0'],
    [250, '100'],
  ])('%s is held inside 0..100', (given, shown) => {
    render(<ProgressBar label="Tải" percent={given} valueText="x" />)
    expect(screen.getByRole('progressbar').getAttribute('aria-valuenow')).toBe(shown)
  })
})

describe('Toggle', () => {
  it('is a switch with its label and description; clicking reports the new value', () => {
    const onChange = vi.fn()
    render(<Toggle id="t" label="Bật" description="Làm gì đó" checked={false} onChange={onChange} />)
    const sw = screen.getByRole('switch', { name: 'Bật' }) as HTMLInputElement
    expect(document.getElementById(sw.getAttribute('aria-describedby') ?? '')?.textContent).toBe('Làm gì đó')
    fireEvent.click(sw)
    expect(onChange).toHaveBeenCalledWith(true)
  })

  it('disabled is a disabled native control (a browser sends it no clicks)', () => {
    render(<Toggle id="t" label="Bật" checked disabled onChange={() => undefined} />)
    expect((screen.getByRole('switch') as HTMLInputElement).disabled).toBe(true)
  })
})

describe('FilePicker', () => {
  it('the button opens the hidden chooser; a chosen file is reported and the chooser is reset so the same file can be chosen again', () => {
    const onPick = vi.fn()
    const { container } = render(<FilePicker label="Thêm" accept=".zip" onPick={onPick} />)
    const input = container.querySelector('input[type="file"]') as HTMLInputElement
    const click = vi.spyOn(input, 'click')
    fireEvent.click(screen.getByRole('button', { name: 'Thêm' }))
    expect(click).toHaveBeenCalledTimes(1)
    const file = new File(['z'], 'a.zip')
    fireEvent.change(input, { target: { files: [file] } })
    expect(onPick).toHaveBeenCalledWith(file)
    expect(input.value).toBe('')
  })

  it('no file chosen (cancelled chooser) reports nothing; disabled and busy block the button', () => {
    const onPick = vi.fn()
    const { container, rerender } = render(<FilePicker label="Thêm" accept=".zip" onPick={onPick} />)
    fireEvent.change(container.querySelector('input[type="file"]') as HTMLInputElement, { target: { files: [] } })
    expect(onPick).not.toHaveBeenCalled()
    rerender(<FilePicker label="Thêm" accept=".zip" onPick={onPick} disabled />)
    expect((screen.getByRole('button', { name: 'Thêm' }) as HTMLButtonElement).disabled).toBe(true)
    rerender(<FilePicker label="Thêm" accept=".zip" onPick={onPick} busy />)
    expect((screen.getByRole('button', { name: 'Thêm' }) as HTMLButtonElement).disabled).toBe(true)
  })
})

describe('DataTable, Disclosure, ScrollText', () => {
  it('DataTable: first cell is the row header; the region is named and can take focus', () => {
    render(<DataTable caption="Gói" columns={['Tên', 'Cỡ']} rows={[{ key: 'a', cells: ['asr', '5 MB'] }]} />)
    expect(screen.getByRole('rowheader').textContent).toBe('asr')
    expect(screen.getByRole('cell').textContent).toBe('5 MB')
    expect(screen.getByRole('region', { name: 'Gói' }).tabIndex).toBe(0)
  })

  it('Disclosure: closed until opened, native summary', () => {
    const { container } = render(
      <Disclosure summary="Chi tiết">
        <p>nội dung</p>
      </Disclosure>,
    )
    const details = container.querySelector('details') as HTMLDetailsElement
    expect(details.open).toBe(false)
    act(() => {
      details.open = true
    })
    expect(details.open).toBe(true)
    expect(screen.getByText('Chi tiết').tagName).toBe('SUMMARY')
  })

  it('ScrollText: keeps line breaks, is named and focusable', () => {
    render(<ScrollText label="Giấy phép" text={'dòng 1\ndòng 2'} />)
    const box = screen.getByLabelText('Giấy phép')
    expect(box.tabIndex).toBe(0)
    expect(box.textContent).toBe('dòng 1\ndòng 2')
  })
})
