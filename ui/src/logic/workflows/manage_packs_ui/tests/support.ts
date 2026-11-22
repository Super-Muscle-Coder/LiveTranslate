import { FakeHttp, FakeNativePort, FakeUpload, MESSAGES, fakeSignal, labelled, ok } from '../../../shared/tests/fakes'
import type { HttpCall } from '../../../shared/tests/fakes'
import type { Transport } from '../../../shared/resources'
import { createManagePacksUiAdapters } from '../adapters'
import { MANAGE_PACKS_UI_CONFIGS } from '../configs'
import { createManagePacksUiRouters } from '../routers'
import { createManagePacksUiServices } from '../services'

export const installedPack = (over: Record<string, unknown> = {}) => ({
  pack_id: 'asr-vi',
  version: '1.0.0',
  kind: 'asr',
  languages: ['vi'],
  directions: [],
  engine_type: 'sherpa_offline_transducer',
  min_tier: 'minimum',
  size_bytes: 123456789,
  integrity: 'ok',
  license_name: 'CC-BY-4.0',
  bundled: false,
  ...over,
})

export const MT = installedPack({
  pack_id: 'mt-envit5',
  kind: 'mt',
  languages: ['en', 'vi'],
  directions: [
    { source_lang: 'en', target_lang: 'vi' },
    { source_lang: 'vi', target_lang: 'en' },
  ],
  engine_type: 'ct2_seq2seq',
  size_bytes: 1500,
})
export const VAD = installedPack({ pack_id: 'vad-silero', kind: 'vad', languages: [], engine_type: 'silero_vad', size_bytes: 2_000_000 })
export const PUNCT = installedPack({ pack_id: 'punct-en', kind: 'punct', languages: ['en'], directions: [], engine_type: 'onnx_token_classifier', size_bytes: 3_000_000 })

export const importResult = (over: Record<string, unknown> = {}) => ({
  pack_id: 'asr-vi',
  version: '1.0.0',
  replaced_version: null,
  files_verified: 7,
  ...over,
})

export const checkReport = (over: Record<string, unknown> = {}) => ({
  pack_id: 'asr-vi',
  ok: true,
  files_checked: 5,
  files_failed: [],
  reason: null,
  ...over,
})

export const licenseEntry = (over: Record<string, unknown> = {}) => ({
  pack_id: 'asr-vi',
  component_name: 'Zipformer-vi',
  license_name: 'CC-BY-NC-SA-4.0',
  attribution_text: 'Model by the authors.',
  license_text: 'Full license text\nline two',
  upstream_url: 'https://example.org/model',
  ...over,
})

export function build(handler: (call: HttpCall) => Transport = () => ok([]), native: FakeNativePort = new FakeNativePort()) {
  const http = new FakeHttp(handler)
  const upload = new FakeUpload()
  const packsChanged = fakeSignal()
  let changedCount = 0
  packsChanged.source.subscribe(() => {
    changedCount += 1
  })
  const adapters = createManagePacksUiAdapters({ http, upload, packsChanged: packsChanged.publisher, native }, MANAGE_PACKS_UI_CONFIGS)
  const services = createManagePacksUiServices(adapters, MANAGE_PACKS_UI_CONFIGS, MESSAGES)
  const routers = createManagePacksUiRouters(services)
  return { http, upload, native, adapters, services, routers, changed: () => changedCount }
}

export const file = (name = 'pack.zip', text = 'zip bytes') => ({ fileName: name, content: new Blob([text]) })
export { labelled, ok }
