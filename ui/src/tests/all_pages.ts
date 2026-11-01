import { NAVIGATION } from '../screens/navigation'

// Every page of the navigation table: what a Main-level test passes to start() to exercise the pages that the layer
// configuration hides (packs, glossary, machine_check, diagnostics, connection_status).
export const ALL_PAGES: readonly string[] = NAVIGATION.map((e) => e.key)
