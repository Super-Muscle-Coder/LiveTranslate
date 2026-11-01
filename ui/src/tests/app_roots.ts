// The Main-level tests build the whole app with start(); a root nobody unmounts keeps its timers (the lost-connection grace
// time among them) alive after the test environment is gone. These two helpers make every test unmount what it started.
import { act } from '@testing-library/react'
import type { Root } from 'react-dom/client'
import { start } from '../main'

const roots: Root[] = []

export function startTracked(...args: Parameters<typeof start>): Root {
  const root = start(...args)
  roots.push(root)
  return root
}

export function unmountApps(): void {
  act(() => {
    for (const root of roots.splice(0)) root.unmount()
  })
}
