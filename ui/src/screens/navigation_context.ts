import { createContext, useContext } from 'react'

// How a page asks the app root to show another page (pages never touch the address bar: R11).
export type NavigationApi = {
  goTo: (pageKey: string) => void
}

export const NavigationContext = createContext<NavigationApi>({ goTo: () => undefined })

export function useNavigation(): NavigationApi {
  return useContext(NavigationContext)
}
