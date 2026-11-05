import { useCallback, useState } from 'react'
import { Alert, Button, ExternalLink, Notice, StepList } from '../../kit'
import type { GuideContent } from '../../logic/workflows/choose_session/routers'
import { useText } from '../i18n'
import { useLogic } from '../logic_context'
import { useNativeAvailable } from './use_native_available'

// The microphone cannot be used and the logic tier knows how to turn the Windows permission on: one warning with one button.
// In the application window the button opens the Windows page through the bridge (the browser would ask what to do with
// `ms-settings:`); in a browser it is the link. The steps are closed under "Do it by hand" (notice.manual).
export function MicBlockedAlert({ guide, message }: { guide: GuideContent; message: string }) {
  const { nativeDialogs } = useLogic()
  const { t } = useText()
  const native = useNativeAvailable()
  const [failure, setFailure] = useState<string | null>(null)

  const openSettings = useCallback(async () => {
    const result = await nativeDialogs.openMicrophoneSettings()
    setFailure(result.kind === 'ok' ? null : result.message)
  }, [nativeDialogs])

  return (
    <>
      <Alert
        title={guide.title}
        message={message}
        action={
          native ? (
            <Button label={guide.linkLabel} onPress={() => void openSettings()} variant="warning" />
          ) : (
            <ExternalLink href={guide.linkHref} label={guide.linkLabel} />
          )
        }
        moreLabel={t('notice.manual')}
      >
        <StepList steps={guide.steps} />
      </Alert>
      {failure === null ? null : <Notice tone="danger" message={failure} />}
    </>
  )
}
