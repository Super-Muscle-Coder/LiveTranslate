import { useCallback, useMemo, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { assertNever } from './assert_never'
import { AlertDialog, ConfirmDialog } from '../kit'
import { MainLayout } from './layouts/main_layout/MainLayout'
import { NAVIGATION } from './navigation'
import type { LayoutKey } from './navigation'
import { useText } from './i18n'
import { ScreenSettingsContext } from './layer_settings'
import type { ScreenSettings } from './layer_settings'
import { NavigationContext } from './navigation_context'
import { PAGE_KEYS } from './page_keys'
import { useAppStartup } from './use_app_startup'
import { useConnectionLost } from './use_connection_lost'

function Layout(props: {
  layout: LayoutKey
  tabs: readonly { key: string; label: string }[]
  activeKey: string
  onSelect: (key: string) => void
  children: ReactNode
  inert: boolean
}) {
  switch (props.layout) {
    case 'main':
      return (
        <MainLayout tabs={props.tabs} activeKey={props.activeKey} onSelect={props.onSelect} inert={props.inert}>
          {props.children}
        </MainLayout>
      )
    default:
      return assertNever(props.layout)
  }
}

export type AppRootProps = {
  // the pages that are on (Main reads them from LAYER_CONFIGS); the others stay in the table but are neither offered nor reachable
  enabledPages: readonly string[]
  settings: ScreenSettings
}

export function AppRoot({ enabledPages, settings }: AppRootProps) {
  useAppStartup()
  const { t, language } = useText()
  const lostConnection = useConnectionLost(settings.connectionLost.graceMs)
  const [activeKey, setActiveKey] = useState<string>(PAGE_KEYS.session)
  const isEnabled = useCallback((key: string) => enabledPages.includes(key), [enabledPages])
  const tabs = useMemo(
    () => NAVIGATION.filter((e) => e.inMenu && enabledPages.includes(e.key)).map((e) => ({ key: e.key, label: t(e.titleKey) })),
    [enabledPages, t],
  )
  // A page with unsaved work registers a guard; switching away asks first (the user may stay).
  const guard = useRef<(() => string | null) | null>(null)
  const current = useRef(activeKey)
  const [requestedSection, setRequestedSection] = useState<string | null>(null)
  const [pendingLeave, setPendingLeave] = useState<{ key: string; section: string | null; message: string } | null>(null)
  const show = useCallback((key: string, section: string | null) => {
    guard.current = null
    current.current = key
    setRequestedSection(section)
    setActiveKey(key)
  }, [])
  // Only menu pages that are on can be navigated to.
  const goTo = useCallback(
    (key: string, section?: string) => {
      if (key === current.current || !NAVIGATION.some((e) => e.key === key && e.inMenu && enabledPages.includes(key))) return
      const message = guard.current === null ? null : guard.current()
      if (message !== null) setPendingLeave({ key, section: section ?? null, message })
      else show(key, section ?? null)
    },
    [show, enabledPages],
  )
  const setLeaveGuard = useCallback((next: (() => string | null) | null) => {
    guard.current = next
  }, [])
  const api = useMemo(() => ({ goTo, setLeaveGuard, isEnabled, requestedSection }), [goTo, setLeaveGuard, isEnabled, requestedSection])

  const entry = NAVIGATION.find((e) => e.key === activeKey) ?? NAVIGATION[0]
  if (entry === undefined) return null
  const Page = entry.page
  const showLost = lostConnection.lost
  return (
    <ScreenSettingsContext.Provider value={settings}>
    <NavigationContext.Provider value={api}>
      <Layout layout={entry.layout} tabs={tabs} activeKey={entry.key} onSelect={(key) => goTo(key)} inert={showLost}>
        {/* A new language remounts the page, so everything it read from Routers is read again in that language. */}
        <Page key={language} />
      </Layout>
      {showLost ? (
        <AlertDialog
          title={t('lost.title')}
          message={lostConnection.trying ? t('lost.trying') : t('lost.gave_up')}
          actionLabel={t('lost.retry')}
          onAction={() => void lostConnection.retry()}
          busy={lostConnection.retrying}
        />
      ) : null}
      {pendingLeave === null ? null : (
        <ConfirmDialog
          title={t('leave.title')}
          message={pendingLeave.message}
          confirmLabel={t('leave.confirm')}
          cancelLabel={t('leave.cancel')}
          onCancel={() => setPendingLeave(null)}
          onConfirm={() => {
            const target = pendingLeave
            setPendingLeave(null)
            show(target.key, target.section)
          }}
        />
      )}
    </NavigationContext.Provider>
    </ScreenSettingsContext.Provider>
  )
}
