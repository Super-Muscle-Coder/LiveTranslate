import { FakeHttp, MESSAGES, errorBody, labelled, ok } from '../../../shared/tests/fakes'
import type { HttpCall } from '../../../shared/tests/fakes'
import type { Transport } from '../../../shared/resources'
import { createManageGlossaryUiAdapters } from '../adapters'
import { MANAGE_GLOSSARY_UI_CONFIGS } from '../configs'
import { createManageGlossaryUiRouters } from '../routers'
import { createManageGlossaryUiServices } from '../services'

export const pack = (over: Record<string, unknown> = {}) => ({
  pack_id: 'asr-vi',
  version: '1.0.0',
  kind: 'asr',
  languages: ['vi'],
  directions: [],
  engine_type: 'sherpa_offline_transducer',
  min_tier: 'minimum',
  size_bytes: 10,
  integrity: 'ok',
  license_name: 'MIT',
  bundled: false,
  ...over,
})
export const VI_ASR = pack()
export const EN_ASR = pack({ pack_id: 'asr-en', languages: ['en'], engine_type: 'sherpa_streaming' })
export const MT = pack({
  pack_id: 'mt-envit5',
  kind: 'mt',
  languages: ['en', 'vi'],
  directions: [
    { source_lang: 'en', target_lang: 'vi' },
    { source_lang: 'vi', target_lang: 'en' },
  ],
  engine_type: 'ct2_seq2seq',
})

export const table = (source: string, target: string, entries: Array<[string, string]>) => ({
  direction: { source_lang: source, target_lang: target },
  entries: entries.map(([s, t]) => ({ source_term: s, target_term: t })),
})

export type Routes = { packs?: () => Transport; get?: (c: HttpCall) => Transport; put?: (c: HttpCall) => Transport }

export function build(routes: Routes = {}) {
  const http = new FakeHttp((c) => {
    switch (`${c.method} ${c.path}`) {
      case 'GET /packs':
        return routes.packs?.() ?? ok([VI_ASR, EN_ASR, MT])
      case 'GET /glossary':
        return routes.get?.(c) ?? ok(table(c.query?.source_lang ?? 'vi', c.query?.target_lang ?? 'en', []))
      case 'PUT /glossary':
        return routes.put?.(c) ?? ok(c.body)
      default:
        return labelled(404, errorBody('ERR_NOT_FOUND'))
    }
  })
  const services = createManageGlossaryUiServices(createManageGlossaryUiAdapters({ http }, MANAGE_GLOSSARY_UI_CONFIGS), MANAGE_GLOSSARY_UI_CONFIGS, MESSAGES)
  const routers = createManageGlossaryUiRouters(services, new RegExp(MANAGE_GLOSSARY_UI_CONFIGS.directionIdPattern))
  return { http, routers, calls: (path: string) => http.calls.filter((c) => c.path === path) }
}
