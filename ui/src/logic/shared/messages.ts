// Makes the ResultMessages every Services receives out of the translator (U-007a Q2). Getters: nothing is fixed at creation, so
// a language change is seen by the next sentence that is built.
import type { TextKey, Translator } from './i18n/translator'
import type { ErrorCodeName, GuideContent, InputFormatCode, ResultMessages } from './results'

const ERROR_CODES: readonly ErrorCodeName[] = [
  'ERR_VALIDATION',
  'ERR_UNAUTHORIZED',
  'ERR_NOT_FOUND',
  'ERR_CONFLICT',
  'ERR_NOT_READY',
  'ERR_PACK_MISSING',
  'ERR_PACK_INVALID',
  'ERR_DEVICE_UNAVAILABLE',
  'ERR_DATASET_INVALID',
  'ERR_ENGINE_FAILED',
  'ERR_INTERNAL',
]
const INPUT_CODES: readonly InputFormatCode[] = [
  'required',
  'not_integer',
  'not_number',
  'not_date',
  'not_timestamp',
  'not_in_list',
  'violates_type_constraint',
]

// [UI-ONLY] plan U-004 L2: the engine records sound, not this page, so the permission to turn on is the one of Windows for desktop
// apps. The browser's own microphone permission has nothing to do with it.
const MIC_PERMISSION_HREF = 'ms-settings:privacy-microphone'

function table<K extends string>(codes: readonly K[], keyOf: (code: K) => TextKey, translator: Translator): Record<K, string> {
  const out = {} as Record<K, string>
  for (const code of codes) Object.defineProperty(out, code, { enumerable: true, get: () => translator.t(keyOf(code)) })
  return out
}

export function createResultMessages(translator: Translator): ResultMessages {
  const guides = {
    get micPermission(): GuideContent {
      return {
        title: translator.t('guide.mic.title'),
        steps: [translator.t('guide.mic.step1'), translator.t('guide.mic.step2'), translator.t('guide.mic.step3'), translator.t('guide.mic.step4')],
        linkLabel: translator.t('guide.mic.link'),
        linkHref: MIC_PERMISSION_HREF,
      }
    },
  }
  return {
    get unreachable() {
      return translator.t('result.unreachable')
    },
    get timedOut() {
      return translator.t('result.timed_out')
    },
    get contractViolation() {
      return translator.t('result.contract_violation')
    },
    get inputSummary() {
      return translator.t('result.input_summary')
    },
    errors: table(ERROR_CODES, (code) => `error.${code}`, translator),
    input: table(INPUT_CODES, (code) => `input.${code}`, translator),
    guides,
    text: (key, params) => translator.t(key, params),
    languageName: (code) => translator.languageName(code),
    language: () => translator.language(),
  }
}
