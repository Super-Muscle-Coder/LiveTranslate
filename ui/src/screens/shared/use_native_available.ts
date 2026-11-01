import { useEffect, useState } from 'react'
import { useLogic } from '../logic_context'

// Whether the dialogs of Windows can be used now. The application window's bridge may appear AFTER the page painted, so this
// reads the answer again when the logic tier says it appeared; in a browser it stays false and the web controls stay.
export function useNativeAvailable(): boolean {
  const { nativeDialogs } = useLogic()
  const [available, setAvailable] = useState(() => nativeDialogs.isAvailable())
  useEffect(() => {
    const unsubscribe = nativeDialogs.subscribe(() => setAvailable(nativeDialogs.isAvailable()))
    // it may have appeared between the first render and this effect
    setAvailable(nativeDialogs.isAvailable())
    return unsubscribe
  }, [nativeDialogs])
  return available
}
