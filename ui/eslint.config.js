// Machine checks for the iWCA dependency matrix (R1-R14). Import-path rules
// (R1, R2, R3, R6, R8, R9, R14 and the CSS part of R10) live in scripts/check_deps.mjs because
// they need resolved file paths; everything below is expressed per file zone.
import js from '@eslint/js'
import react from 'eslint-plugin-react'
import tseslint from 'typescript-eslint'

const R4_HOST = ['window', 'document', 'navigator', 'location', 'history']
const R5_NET = ['fetch', 'XMLHttpRequest', 'WebSocket', 'EventSource', 'localStorage', 'sessionStorage', 'indexedDB']
const BYPASS = ['globalThis', 'self']

const names = (list) => list.map((name) => ({ name, message: `forbidden global in this zone: ${name}` }))
const globalsRule = (list) => ['error', ...names(list)]

const R12_ENV = {
  selector: "MemberExpression[object.type='MetaProperty'][property.name='env']",
  message: 'R12: only Main reads launch values from the host environment (import.meta.env)',
}

export default tseslint.config(
  { ignores: ['dist/**', 'node_modules/**', 'scripts/**', 'coverage/**'] },
  js.configs.recommended,
  ...tseslint.configs.recommended,
  {
    files: ['**/*.{ts,tsx}'],
    languageOptions: {
      parserOptions: { projectService: true, tsconfigRootDir: import.meta.dirname },
    },
    rules: {
      '@typescript-eslint/switch-exhaustiveness-check': [
        'error',
        { allowDefaultCaseForExhaustiveSwitch: true, considerDefaultExhaustiveForUnions: false, requireDefaultForNonUnion: false },
      ],
      '@typescript-eslint/no-floating-promises': 'error',
      '@typescript-eslint/no-misused-promises': 'error',
      '@typescript-eslint/consistent-type-imports': ['error', { prefer: 'type-imports', fixStyle: 'inline-type-imports' }],
      'no-restricted-syntax': ['error', R12_ENV],
    },
  },
  // R4 + R5 (+ R12): the logic zone has no host or network APIs.
  {
    files: ['src/logic/**/*.ts'],
    ignores: ['src/logic/**/tests/**'],
    rules: {
      'no-restricted-globals': globalsRule([...R4_HOST, ...R5_NET, ...BYPASS]),
      'no-restricted-properties': [
        'error',
        ...[...R4_HOST, ...R5_NET].flatMap((p) => [
          { object: 'globalThis', property: p, message: `R4/R5: ${p} is a host API` },
          { object: 'window', property: p, message: `R4/R5: ${p} is a host API` },
        ]),
      ],
    },
  },
  // R5 exception: the platform workflow's adapters are the only place that touches the host.
  {
    files: ['src/logic/workflows/scaffold_ui/adapters.ts'],
    rules: {
      // localStorage and indexedDB stay forbidden here too (CLAUDE.md quy ước 12; U-001 finding F1).
      // `document` is allowed since U-004 only for createFileDownloader (a temporary <a download> to save a fetched Blob);
      // `navigator` since U-006e only for createClipboard (navigator.clipboard).
      'no-restricted-globals': globalsRule(['window', 'localStorage', 'indexedDB', ...BYPASS]),
      'no-restricted-properties': 'off',
    },
  },
  // R6 (imports in check_deps) + kit has no host or network APIs either (kit is pure presentation).
  {
    files: ['src/kit/**/*.{ts,tsx}'],
    rules: { 'no-restricted-globals': globalsRule([...R4_HOST, ...R5_NET, ...BYPASS]) },
  },
  // R10 + R11 + R12: the screens zone.
  {
    files: ['src/screens/**/*.{ts,tsx}'],
    ignores: ['src/screens/**/tests/**'],
    plugins: { react },
    settings: { react: { version: '19' } },
    rules: {
      'no-restricted-globals': globalsRule([...R4_HOST, ...R5_NET, ...BYPASS]),
      'react/forbid-component-props': ['error', { forbid: ['style', 'className'] }],
      'react/forbid-dom-props': ['error', { forbid: ['style', 'className'] }],
    },
  },
  // Only Main reads import.meta.env (R12).
  { files: ['src/main.tsx', 'src/**/tests/**/*.{ts,tsx}', 'src/tests/**/*.{ts,tsx}'], rules: { 'no-restricted-syntax': 'off' } },
  // Test files: free to touch globals and Configs values (they play the role of Main).
  { files: ['**/*.test.{ts,tsx}'], rules: { '@typescript-eslint/no-explicit-any': 'off' } },
)
