import { createContext, useContext } from 'react'

// How a page asks the app root to show another page (pages never touch the address bar: R11).
export type NavigationApi = {
  // `section` (optional): a part of that page to open on arrival (PAGE_SECTIONS); it is shown to the page as requestedSection.
  goTo: (pageKey: string, section?: string) => void
  // A page with work that would be lost on leaving registers a guard: it returns the sentence to ask the user, or null when
  // leaving is harmless. The app root asks before it switches page. null removes the guard.
  setLeaveGuard: (guard: (() => string | null) | null) => void
  // Is that page on (in the list Main gave the app root)? A page offers a way to another page only when it is.
  isEnabled: (pageKey: string) => boolean
  // The section the last goTo asked to be open, null when it asked for none (or the page was reached from the menu).
  requestedSection: string | null
}

export const NavigationContext = createContext<NavigationApi>({
  goTo: () => undefined,
  setLeaveGuard: () => undefined,
  isEnabled: () => true,
  requestedSection: null,
})

export function useNavigation(): NavigationApi {
  return useContext(NavigationContext)
}
