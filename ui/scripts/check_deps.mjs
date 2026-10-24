// Import-path rules of the iWCA dependency matrix, checked on resolved file paths:
// R1, R2, R3, R6, R8, R9, R14 and the "no style file in screens" part of R10.
// Usage: node scripts/check_deps.mjs [srcDir]   (exit 1 on any violation)
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs'
import { dirname, join, relative, resolve, sep } from 'node:path'
import { fileURLToPath } from 'node:url'

const here = dirname(fileURLToPath(import.meta.url))
const srcDir = resolve(process.argv[2] ?? join(here, '..', 'src'))

const EXTENSIONS = ['', '.ts', '.tsx', '.css', '.json', '/index.ts', '/index.tsx']
const UI_LIBRARIES = /^(react|react-dom)(\/.*)?$/

function walk(dir) {
  const out = []
  for (const name of readdirSync(dir)) {
    const full = join(dir, name)
    if (statSync(full).isDirectory()) out.push(...walk(full))
    else if (/\.(ts|tsx)$/.test(name)) out.push(full)
  }
  return out
}

// Returns [{ spec, typeOnly }] for every import / re-export / dynamic import in the source.
function readImports(text) {
  const found = []
  const stripped = text.replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '')
  const statement = /\b(import|export)\s+(type\s+)?([^'";]*?)\s*from\s*['"]([^'"]+)['"]/g
  for (const m of stripped.matchAll(statement)) {
    const clause = m[3] ?? ''
    const braces = clause.match(/^\{([\s\S]*)\}$/)
    const allInlineTypes =
      braces !== null &&
      (braces[1] ?? '').split(',').map((s) => s.trim()).filter(Boolean).every((s) => /^type\s/.test(s))
    found.push({ spec: m[4], typeOnly: m[2] !== undefined || allInlineTypes })
  }
  for (const m of stripped.matchAll(/\bimport\s*['"]([^'"]+)['"]/g)) found.push({ spec: m[1], typeOnly: false })
  for (const m of stripped.matchAll(/\bimport\(\s*['"]([^'"]+)['"]\s*\)/g)) found.push({ spec: m[1], typeOnly: false })
  return found
}

function resolveRelative(fromFile, spec) {
  const base = resolve(dirname(fromFile), spec)
  for (const ext of EXTENSIONS) {
    const candidate = base + ext
    if (existsSync(candidate) && statSync(candidate).isFile()) return candidate
  }
  return null
}

const rel = (file) => relative(srcDir, file).split(sep).join('/')
const isTest = (r) => /(^|\/)tests\//.test(r) || /\.test\.(ts|tsx)$/.test(r)
const workflowOf = (r) => r.match(/^logic\/workflows\/([^/]+)\//)?.[1] ?? null
const isWorkflowConfigs = (r) => /^logic\/workflows\/[^/]+\/configs\.ts$/.test(r)
const isLayerConfigs = (r) => r.startsWith('configs/')

const violations = []
const report = (file, rule, message, spec) => violations.push(`${rule} ${rel(file)}: ${message} (import '${spec}')`)

for (const file of walk(srcDir)) {
  const from = rel(file)
  const inLogic = from.startsWith('logic/')
  const inKit = from.startsWith('kit/')
  const inScreens = from.startsWith('screens/')
  const isMain = from === 'main.tsx'
  const wf = workflowOf(from)
  const text = readFileSync(file, 'utf8')

  for (const { spec, typeOnly } of readImports(text)) {
    if (!spec.startsWith('.')) {
      if (inLogic && UI_LIBRARIES.test(spec)) report(file, 'R1', 'logic zone must not depend on the UI library', spec)
      continue
    }
    const target = resolveRelative(file, spec)
    if (target === null) {
      report(file, 'RESOLVE', 'relative import does not resolve to a file', spec)
      continue
    }
    const to = rel(target)
    const toLogic = to.startsWith('logic/')
    const toKit = to.startsWith('kit/')
    const toScreens = to.startsWith('screens/')
    const toMain = to === 'main.tsx'

    if (inLogic && (toKit || toScreens || toMain)) report(file, 'R1', 'logic zone must not import kit, screens or Main', spec)
    if (wf !== null && !(to.startsWith(`logic/workflows/${wf}/`) || to.startsWith('logic/shared/'))) {
      report(file, 'R2', `workflow ${wf} may import only itself and logic/shared`, spec)
    }
    if (from.startsWith('logic/shared/') && to.startsWith('logic/workflows/')) {
      report(file, 'R3', 'logic/shared must not import logic/workflows', spec)
    }
    if (inKit && (toLogic || toScreens || toMain)) report(file, 'R6', 'kit zone must not import logic, screens or Main', spec)
    if (inScreens && toLogic) {
      if (!/^logic\/workflows\/[^/]+\/routers\.ts$/.test(to)) report(file, 'R8', 'screens may import only logic/workflows/*/routers', spec)
      else if (!typeOnly) report(file, 'R8', 'screens may import only types from Routers', spec)
    }
    if (inScreens && toKit && to !== 'kit/index.ts') report(file, 'R9', 'screens may import kit only through kit/index', spec)
    if (inScreens && /\.css$/.test(to)) report(file, 'R10', 'screens must not import style files', spec)
    if (inScreens && toMain) report(file, 'MAIN', 'nothing imports Main', spec)
    if (!isMain && !isTest(from) && (isWorkflowConfigs(to) || isLayerConfigs(to)) && !typeOnly) {
      report(file, 'R14', 'only Main (and tests) may import values from Configs', spec)
    }
  }
}

if (violations.length > 0) {
  console.error(violations.join('\n'))
  console.error(`\ncheck_deps: ${violations.length} violation(s)`)
  process.exit(1)
}
console.log('check_deps: ok')
