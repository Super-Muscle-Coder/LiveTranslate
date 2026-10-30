import { ExternalLink, SectionHeading, Stack, StepList, Text } from '../../kit'
import type { GuideContent } from '../../logic/workflows/choose_session/routers'

// A how-to the logic tier chose the words for: title, numbered steps, one link and a closing note.
export function GuideBlock({ guide }: { guide: GuideContent }) {
  return (
    <Stack gap="sm">
      <SectionHeading text={guide.title} />
      <StepList steps={guide.steps} />
      <ExternalLink href={guide.linkHref} label={guide.linkLabel} />
      <Text text={guide.note} muted />
    </Stack>
  )
}
