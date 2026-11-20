// U-003 kit components, one by one (accessibility behaviour that cannot be seen in the page tests).
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { useState } from 'react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { ConfirmDialog, DataTable, Disclosure, FilePicker, ProgressBar, ScrollText } from '../kit'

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
