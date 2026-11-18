# Audit U-016 (ui, flaky main_u007b test) — 18/11/2026

**Conclusion: PASS.**

- Only `ui/src/tests/main_u007b.test.tsx` changed. A warm-up `beforeAll` moves the cold-start cost into the hook budget.
- No threshold or timeout was loosened, and all 40 expects are unchanged, so prohibition 11 holds.
- ui 1573 passed ×3 (agent's figure, unchanged from U-015).
- The original 5 s overrun was never reproduced, so the fix is preventive. Keep watching it in the next ui runs.
