import type { ReactNode } from 'react'
import { Page, Stack } from '../../../kit'

export type MainLayoutProps = { children: ReactNode }

export function MainLayout({ children }: MainLayoutProps) {
  return (
    <Page>
      <Stack gap="lg">{children}</Stack>
    </Page>
  )
}
