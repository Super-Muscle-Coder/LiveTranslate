import { useCallback, useState } from 'react'
import { Button, ExternalLink, Notice, SectionHeading, Stack, StepList, Text } from '../../kit'
import type { GuideContent } from '../../logic/workflows/choose_session/routers'
import { useLogic } from '../logic_context'
import { useNativeAvailable } from './use_native_available'

// A how-to the logic tier chose the words for: title, numbered steps, one link and a closing note. In the application window
// the link is a button that opens the Windows page through the bridge (the browser would ask what to do with `ms-settings:`);
// in a browser it stays the link.
export function GuideBlock({ guide }: { guide: GuideContent }) {
  const { nativeDialogs } = useLogic()
  const native = useNativeAvailable()
  const [failure, setFailure] = useState<string | null>(null)

  const openSettings = useCallback(async () => {
    const result = await nativeDialogs.openMicrophoneSettings()
    setFailure(result.kind === 'ok' ? null : result.message)
  }, [nativeDialogs])

  return (
    <Stack gap="sm">
      <SectionHeading text={guide.title} />
      <StepList steps={guide.steps} />
      {native ? (
        <Button label={guide.linkLabel} onPress={() => void openSettings()} secondary />
      ) : (
        <ExternalLink href={guide.linkHref} label={guide.linkLabel} />
      )}
      {failure === null ? null : <Notice tone="danger" message={failure} />}
      <Text text={guide.note} muted />
    </Stack>
  )
}
