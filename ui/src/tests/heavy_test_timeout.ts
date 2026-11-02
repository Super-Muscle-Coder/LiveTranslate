// The time a test that builds 3000 lines in jsdom may take (U-006e). It runs in about 1.3 s with the console window in front and 3-4 times
// slower when Windows slows a window that is covered, so the 5000 ms default of vitest is too tight for it; this is not a performance threshold.
export const HEAVY_TEST_TIMEOUT_MS = 60_000
