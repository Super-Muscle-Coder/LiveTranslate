import { useCallback, useMemo, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { assertNever } from './assert_never'
import { ConfirmDialog } from '../kit'
import { MainLayout } from './layouts/main_layout/MainLayout'
import { NAVIGATION } from './navigation'
import type { LayoutKey } from './navigation'
import { NavigationContext } from './navigation_context'
import { PAGE_KEYS } from './page_keys'
import { useAppStartup } from './use_app_startup'
import type { LaunchViewName } from './use_app_startup'

function Layout(props: {
  layout: LayoutKey
  tabs: readonly { key: string; label: string }[]
  activeKey: string
  onSelect: (key: string) => void
  children: ReactNode
}) {
  switch (props.layout) {
    case 'main':
      return (
        <MainLayout tabs={props.tabs} activeKey={props.activeKey} onSelect={props.onSelect}>
          {props.children}
        </MainLayout>
      )
    case 'bare':
      return <>{props.children}</>
    default:
      return assertNever(props.layout)
  }
}

export function AppRoot({ launchView }: { launchView: LaunchViewName }) {
  useAppStartup(launchView)
  const [activeKey, setActiveKey] = useState<string>(launchView === 'subtitles_only' ? PAGE_KEYS.subtitlesOnly : PAGE_KEYS.sessionSetup)
  const tabs = useMemo(() => NAVIGATION.filter((e) => e.inMenu).map((e) => ({ key: e.key, label: e.title })), [])
  // A page with unsaved work registers a guard; switching away asks first (the user may stay).
  const guard = useRef<(() => string | null) | null>(null)
  const current = useRef(activeKey)
  const [pendingLeave, setPendingLeave] = useState<{ key: string; message: string } | null>(null)
  const show = useCallback((key: string) => {
    guard.current = null
    current.current = key
    setActiveKey(key)
  }, [])
  // Only menu pages can be navigated to; the subtitles-only window stays what it is.
  const goTo = useCallback(
    (key: string) => {
      if (launchView !== null || key === current.current || !NAVIGATION.some((e) => e.key === key && e.inMenu)) return
      const message = guard.current === null ? null : guard.current()
      if (message !== null) setPendingLeave({ key, message })
      else show(key)
    },
    [launchView, show],
  )
  const setLeaveGuard = useCallback((next: (() => string | null) | null) => {
    guard.current = next
  }, [])
  const api = useMemo(() => ({ goTo, setLeaveGuard }), [goTo, setLeaveGuard])

  const entry = NAVIGATION.find((e) => e.key === activeKey) ?? NAVIGATION[0]
  if (entry === undefined) return null
  const Page = entry.page
  return (
    <NavigationContext.Provider value={api}>
      <Layout layout={entry.layout} tabs={tabs} activeKey={entry.key} onSelect={goTo}>
        <Page />
      </Layout>
      {pendingLeave === null ? null : (
        <ConfirmDialog
          title="Rời trang này?"
          message={pendingLeave.message}
          confirmLabel="Rời trang, bỏ thay đổi"
          cancelLabel="Ở lại trang"
          onCancel={() => setPendingLeave(null)}
          onConfirm={() => {
            const target = pendingLeave.key
            setPendingLeave(null)
            show(target)
          }}
        />
      )}
    </NavigationContext.Provider>
  )
}
