import { useEffect, useState } from 'react'
import { SessionClock } from '../../../kit'
import { useText } from '../../i18n'
import { formatElapsed, sessionStartMs } from './session_clock'

const TICK_MS = 1000

// The chip keeps its own time: once a second only this chip is drawn again, never the page around it.
export function SessionClockChip({ sessionId }: { sessionId: string }) {
  const { t } = useText()
  const start = sessionStartMs(sessionId)
  const [now, setNow] = useState(() => Date.now())
  useEffect(() => {
    if (start === null) return undefined
    setNow(Date.now())
    const timer = setInterval(() => setNow(Date.now()), TICK_MS)
    return () => clearInterval(timer)
  }, [start])
  if (start === null) return null
  return <SessionClock label={t('session.clock.label')} text={formatElapsed(now - start)} />
}
