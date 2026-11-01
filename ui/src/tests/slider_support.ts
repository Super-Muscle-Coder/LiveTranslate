// Test helpers for the kit Slider: a person drags the thumb (the value changes many times) and lets go (one release).
import { act, fireEvent, screen } from '@testing-library/react'

export const slider = (label: string) => screen.getByRole('slider', { name: label }) as HTMLInputElement

/** A movement of the thumb to `value`: a preview only, nothing is saved yet. */
export function dragSlider(label: string, value: number): HTMLInputElement {
  const input = slider(label)
  fireEvent.change(input, { target: { value: String(value) } })
  return input
}

/** Lets go of the thumb (the pointer is released): the movement is over and is saved. */
export async function releaseSlider(label: string): Promise<void> {
  await act(async () => {
    fireEvent.pointerUp(slider(label))
  })
}
