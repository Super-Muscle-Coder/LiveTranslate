import type { ReactNode } from 'react'
import { NavTabs, Page, Stack, StatusBadge, Text } from '../../../kit'
import type { Tone } from '../../../kit'
import type { ConnectionSeverity } from '../../../logic/workflows/connect_engine/routers'
import { assertNever } from '../../assert_never'
import { useMainLayout } from './use_main_layout'

export type MainLayoutProps = {
  tabs: readonly { key: string; label: string }[]
  activeKey: string
  onSelect: (key: string) => void
  children: ReactNode
}

function toneOf(severity: ConnectionSeverity): Tone {
  switch (severity) {
    case 'idle':
      return 'neutral'
    case 'working':
      return 'warning'
    case 'ok':
      return 'positive'
    case 'problem':
      return 'danger'
    default:
      return assertNever(severity)
  }
}

export function MainLayout({ tabs, activeKey, onSelect, children }: MainLayoutProps) {
  const { connection } = useMainLayout()
  return (
    <Page>
      <Stack gap="lg">
        <Stack gap="md" direction="row">
          <Text text="Live Translate" />
          {connection === null ? null : <StatusBadge label={connection.phaseLabel} tone={toneOf(connection.severity)} />}
        </Stack>
        <NavTabs ariaLabel="Các trang" tabs={tabs} activeKey={activeKey} onSelect={onSelect} />
        {children}
      </Stack>
    </Page>
  )
}
