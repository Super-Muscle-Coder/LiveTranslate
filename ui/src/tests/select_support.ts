// Test helpers for the kit Select (a combobox + listbox of our own, not a native <select>): they use only what a person has -
// the accessible name of the field, the click on it and the click on an option.
import { fireEvent, screen, within } from '@testing-library/react'

const combobox = (label: string) => screen.getByRole('combobox', { name: label }) as HTMLButtonElement

/** Opens the list of the field named `label` and clicks the option whose value is `value`. */
export function chooseOption(label: string, value: string): void {
  fireEvent.click(combobox(label))
  const list = screen.getByRole('listbox', { name: label })
  const option = within(list)
    .getAllByRole('option')
    .find((o) => o.getAttribute('data-value') === value)
  if (option === undefined) throw new Error(`no option with value "${value}" in "${label}"`)
  fireEvent.click(option)
}

/** The value the field shows now (the button carries it as data-value). */
export function selectedValue(label: string): string | null {
  return combobox(label).getAttribute('data-value')
}

/** The text shown on the field now. */
export function shownText(label: string): string {
  return combobox(label).textContent ?? ''
}

/** Opens the list of the field and returns the texts of its options (the list stays open). */
export function optionTexts(label: string): string[] {
  const button = combobox(label)
  if (button.getAttribute('aria-expanded') !== 'true') fireEvent.click(button)
  return within(screen.getByRole('listbox', { name: label }))
    .getAllByRole('option')
    .map((o) => o.textContent ?? '')
}
