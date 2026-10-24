import type { ReactNode } from 'react'
import { assertNever } from './assert_never'
import { MainLayout } from './layouts/main_layout/MainLayout'
import { NAVIGATION } from './navigation'
import type { LayoutKey } from './navigation'

function Layout({ layout, children }: { layout: LayoutKey; children: ReactNode }) {
  switch (layout) {
    case 'main':
      return <MainLayout>{children}</MainLayout>
    default:
      return assertNever(layout)
  }
}

export function AppRoot() {
  const entry = NAVIGATION[0]
  if (entry === undefined) return null
  const Page = entry.page
  return (
    <Layout layout={entry.layout}>
      <Page />
    </Layout>
  )
}
