// The clock of a running session, built from its code (no call to the engine, so a page loaded in the middle of a session is right too).
// The code is 's' + yyyymmddThhmmss (UTC) + '-' + four hex characters (formats.id of the contract).

const SESSION_CODE = /^s(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})-[0-9a-f]{4}$/
const MS_PER_SECOND = 1000
const SECONDS_PER_MINUTE = 60
const MINUTES_PER_HOUR = 60

// When the session began, in ms since the epoch; null for a code that is not a session code (nothing is drawn then).
export function sessionStartMs(sessionId: string): number | null {
  const m = SESSION_CODE.exec(sessionId)
  if (m === null) return null
  const [year, month, day, hour, minute, second] = m.slice(1).map(Number) as [number, number, number, number, number, number]
  const at = Date.UTC(year, month - 1, day, hour, minute, second)
  const back = new Date(at)
  // a date that does not exist (month 13, 31 February...) is not a session code
  return back.getUTCFullYear() === year && back.getUTCMonth() === month - 1 && back.getUTCDate() === day && back.getUTCHours() === hour ? at : null
}

// "hh:mm:ss" of the time that has gone (hours grow past two digits instead of wrapping); a clock that is behind the start shows zero.
export function formatElapsed(elapsedMs: number): string {
  const total = Math.max(0, Math.floor(elapsedMs / MS_PER_SECOND))
  const seconds = total % SECONDS_PER_MINUTE
  const minutes = Math.floor(total / SECONDS_PER_MINUTE) % MINUTES_PER_HOUR
  const hours = Math.floor(total / (SECONDS_PER_MINUTE * MINUTES_PER_HOUR))
  return [hours, minutes, seconds].map((n) => String(n).padStart(2, '0')).join(':')
}
