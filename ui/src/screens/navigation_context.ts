import { createContext, useContext } from 'react'

// How a page asks the app root to show another page (pages never touch the address bar: R11).
export type NavigationApi = {
  goTo: (pageKey: string) => void
  // A page with work that would be lost on leaving registers a guard: it returns the sentence to ask the user, or null when
  // leaving is harmless. The app root asks before it switches page. null removes the guard.
  setLeaveGuard: (guard: (() => string | null) | null) => void
  // Is that page on (in the list Main gave the app root)? A page offers a way to another page only when it is.
  isEnabled: (pageKey: string) => boolean
}

export const NavigationContext = createContext<NavigationApi>({
  goTo: () => undefined,
  setLeaveGuard: () => undefined,
  isEnabled: () => true,
})

export function useNavigation(): NavigationApi {
  return useContext(NavigationContext)
}
