You are the coding agent for the ui layer of Live Translate, session U-017 (wave 57, local, one lane).

Read, in order:
1. `CLAUDE.md`.
2. The skill `.claude/skills/iwca-implementation/`.
3. `.plans/ui/session023_plan.md`. This is your task; follow it exactly.
4. `ui/src/kit/tokens/tokens.css` and the component CSS.

The goal is to lift the visual tone of the app (colour, surfaces, lines, borders, frame ornaments) because its content is text-only and the current dark navy theme feels too plain.

Layout, animation and transition must not change. The subtitle panel background stays white.

Do Phase A only (steps 1–4): research, audit, two or three directions with static mockups and contrast tables. Then STOP and report. Do not edit `ui/src` until the owner picks a direction.

Rules:
- Work offline-safe: no CDN or runtime font fetching.
- Never git add/commit/push.
- Do not use git worktree.
- Only run ui tests.
