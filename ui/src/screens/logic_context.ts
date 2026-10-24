import { createContext, useContext } from 'react'
import type { ConnectEngineRouters } from '../logic/workflows/connect_engine/routers'

// The Routers Main hands to the screens zone. Its type is the union of every interface workflow's Routers type.
export type LogicRouters = {
  connectEngine: ConnectEngineRouters
}

export const LogicContext = createContext<LogicRouters | null>(null)

export function useLogic(): LogicRouters {
  const value = useContext(LogicContext)
  if (value === null) throw new Error('LogicContext is missing: Main must provide the Routers')
  return value
}
