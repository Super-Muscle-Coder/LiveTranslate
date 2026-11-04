import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

// Build output goes to ui/dist, which the engine serves ([web].ui_dist_dir = "ui/dist").
// base './' keeps asset URLs relative: the engine port changes on every run.
export default defineConfig({
  base: './',
  plugins: [react()],
  build: { outDir: 'dist', sourcemap: false },
  test: {
    environment: 'jsdom',
    include: ['src/**/*.test.{ts,tsx}'],
    restoreMocks: true,
    unstubGlobals: true,
    setupFiles: ['src/tests/setup_language.ts'],
  },
})
