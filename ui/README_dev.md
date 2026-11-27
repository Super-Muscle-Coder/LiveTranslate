# ui — developer notes

Layer `ui` of Live Translate: React + TypeScript (Vite). Runs in a browser against the local engine; the packaged app only adds a window around it.

## Requirements

- Node and npm (the versions the last reports were run with: Node 24.x, npm 11.x).
- `npm ci` in `ui/` (never `npm install`: it can change the lock file).
- No settings in `localStorage`; the engine keeps them (`manage_settings`). The token is in `sessionStorage`.

## Commands (run in `ui/`)

| What | Command |
|---|---|
| Tests (once) | `npm test -- --run` |
| Types + lint | `npm run lint` |
| Style lint | `npm run lint:style` |
| Import rules (iWCA) | `npm run lint:deps` |
| Build (`ui/dist`) | `npm run build` |

A release build must always be `npm run build` first: the installer script reuses `ui/dist` by mtime.

## Run in web mode with the engine

Start the engine from the repo root: `engine\.venv\Scripts\python engine\main.py --mode web` (it opens the browser). See `engine/README_dev.md` for options; do not copy them here.

## iWCA rules that `lint:deps` guards

The layer has three zones: `logic/` (workflows with Configs, Entities, Adapters, Services, Routers), `kit/` (components and tokens) and `screens/`, plus `main.tsx`.

- **R1** — `logic/` imports no React, no kit, no screens, no Main.
- **R2** — a workflow imports only itself and `logic/shared`.
- **R8** — `screens/` reaches `logic/` only through `logic/workflows/*/routers`, and only for **types**. Values come from the Routers that Main hands down (`useLogic()`).
- **R9** — `screens/` imports the kit only through `kit/index`.
- Rules about what the page shows that need no React (reducers, parsing, formatting) belong in the workflow Services, not in `screens/`. A mapping to a kit type (e.g. `record_state.ts`) stays in `screens/`.
- Tests of screens that need those rules in fakes use `src/tests/mic_rules_support.ts`, outside `screens/`.

## Do not run in parallel

Do not run the ui tests at the same time as engine tests that load models: both use all cores and the timing tests of the subtitle board (about 8 s) can fail on a loaded machine.
