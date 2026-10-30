import type { FrameSource, NoticeCodeName, StreamFrame } from '../../../shared/frames'
import type { MachinePort, SelectionSettings, SettingsPort, Transport } from '../../../shared/resources'
import { FakeHttp, MESSAGES, fakeSignal, SESSION_ID, labelled, ok, sessionStarted } from '../../../shared/tests/fakes'
import type { HttpCall } from '../../../shared/tests/fakes'
import { createChooseSessionAdapters } from '../adapters'
import { CHOOSE_SESSION_CONFIGS } from '../configs'
import { createChooseSessionRouters } from '../routers'
import { createChooseSessionServices } from '../services'

export const device = (name: string, hostApi = 'Windows WASAPI', isDefault = false) => ({
  name,
  host_api: hostApi,
  max_input_channels: 1,
  default_sample_rate: 48000,
  is_default: isDefault,
})

export const pack = (over: Record<string, unknown>) => ({
  pack_id: 'p',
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

export const VI_ASR = pack({ pack_id: 'asr-vi', kind: 'asr', languages: ['vi'] })
export const EN_ASR = pack({ pack_id: 'asr-en', kind: 'asr', languages: ['en'], engine_type: 'sherpa_streaming' })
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
export const VAD = pack({ pack_id: 'vad', kind: 'vad', languages: [], engine_type: 'silero_vad' })

export type Routes = {
  devices?: () => Transport
  packs?: () => Transport
  state?: () => Transport
  probe?: (call: HttpCall) => Transport
  start?: (call: HttpCall) => Transport
  stop?: (call: HttpCall) => Transport
}

export function build(
  routes: Routes = {},
  over: { saved?: SelectionSettings | null; ensure?: () => Promise<boolean> } = {},
) {
  const http = new FakeHttp((c) => {
    switch (`${c.method} ${c.path}`) {
      case 'GET /audio/devices':
        return routes.devices?.() ?? ok([device('Mic A', 'Windows WASAPI', true), device('Mic B', 'MME')])
      case 'GET /packs':
        return routes.packs?.() ?? ok([VAD, VI_ASR, EN_ASR, MT])
      case 'GET /session/current':
        return routes.state?.() ?? ok({ active: false, current: null })
      case 'POST /audio/probe':
        return routes.probe?.(c) ?? ok({ status: 'ok', rms_dbfs: -20, native_sample_rate: 48000, low_quality_bluetooth_suspected: false })
      case 'POST /session/start':
        return routes.start?.(c) ?? ok(sessionStarted({ log_text: (c.body as { log_text?: boolean } | null)?.log_text ?? false }))
      case 'POST /session/stop':
        return (
          routes.stop?.(c) ??
          ok({
            session_id: SESSION_ID,
            ended_reason: 'user_stop',
            error_code: null,
            audio_duration_ms: 1000,
            final_segment_count: 4,
            translated_segment_count: 4,
            chunks_dropped: 0,
            log_path: 'x',
          })
        )
      default:
        return labelled(404, { code: 'ERR_NOT_FOUND', message: 'm', details: null })
    }
  })
  const listeners = new Set<(f: StreamFrame) => void>()
  const frames: FrameSource = {
    subscribe: (l) => {
      listeners.add(l)
      return () => listeners.delete(l)
    },
  }
  const saved = over.saved === undefined ? null : over.saved
  const savedSelections: Array<Omit<SelectionSettings, 'measurementMode'>> = []
  const settings: SettingsPort = {
    load: () => Promise.resolve(saved),
    saveSelection: (s) => {
      savedSelections.push(s)
      return Promise.resolve(true)
    },
  }
  let ensureCalls = 0
  const machine: MachinePort = {
    ensureProfile: () => {
      ensureCalls += 1
      return over.ensure === undefined ? Promise.resolve(true) : over.ensure()
    },
  }
  const packsChanged = fakeSignal()
  const adapters = createChooseSessionAdapters({ http, frames, settings, machine, packsChanged: packsChanged.source }, CHOOSE_SESSION_CONFIGS)
  const services = createChooseSessionServices(adapters, CHOOSE_SESSION_CONFIGS, MESSAGES)
  const routers = createChooseSessionRouters(services, /^[a-z]{2}>[a-z]{2}$/)
  const noticeFrame = (code: NoticeCodeName, session = SESSION_ID): StreamFrame => ({
    seq: 1,
    channel: 'notice',
    engine_wall_ms: 1,
    subtitle: null,
    notice: { session_id: session, level: 'info', code, detail: null, stream_ms: null },
  })
  return {
    http,
    adapters,
    services,
    routers,
    savedSelections,
    packsChanged: packsChanged.fire,
    ensureCalls: () => ensureCalls,
    frame: (f: StreamFrame) => {
      for (const l of listeners) l(f)
    },
    noticeFrame,
    calls: (path: string) => http.calls.filter((c) => c.path === path),
  }
}
