// Layer-level configuration (iWCA I2). Only Main imports values from here (R14).
export const LAYER_CONFIGS = {
  // [UI-ONLY] U-006a Q2-Q3: the pages that are on. The menu shows 'session' and 'settings'. packs, glossary, diagnostics and
  // connection_status are hidden (kept, not removed): add their keys here to bring one back (the page, its logic and its tests are all
  // still there). (U-006e: the subtitles-only window and the machine page are gone.)
  enabledPages: ['session', 'settings'] as readonly string[],
  // [UI-ONLY] the subtitle panel: scrolled up and still for this long (ms), it goes back to the newest line by itself
  subtitleFollowResumeMs: 10_000,
  // [UI-ONLY] U-006c S4: the bar of the session page dances for this long (ms) after the newest source text arrived, then rests.
  // The contract has no live sound level, so this is an indicator that speech is being recognised, not a loudness.
  speechActivityHoldMs: 1200,
  // [UI-ONLY] U-006e Việc 3.5: after "Sao chép toàn bộ" the glyph is a check mark for 2 s; "Không sao chép được." stays 4 s.
  copyDoneMs: 2000,
  copyFailedMs: 4000,
  // [UI-ONLY] U-006b R5: the dialog over the page when the connection to the engine is lost. graceMs: before the connection has
  // opened once, the dialog waits this long (a normal start takes a few hundred ms); after it had opened, or when the connection
  // gave up for good, it shows at once. Its sentences are dictionary keys (lost.*).
  connectionLost: { graceMs: 3000 },
  // [UI-ONLY] startup failure screen (Main, step 1): the sentences are dictionary keys (lost.* and startup.*)
} as const

export type LayerConfigs = typeof LAYER_CONFIGS
