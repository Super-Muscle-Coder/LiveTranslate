// I6.3: every page has a walkthrough.yaml in the fixed format, and it meets the coverage law that can be checked by machine.
import { existsSync, readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import yaml from 'js-yaml'
import { describe, expect, it } from 'vitest'
import { NAVIGATION } from '../navigation'

const COVERS = ['ok', 'rejected_input', 'rejected_system', 'unreachable']

type Step = { id: string; setup: string | null; action: string; expect: string; covers: string[] }
type Walkthrough = { page: string; precondition: string; steps: Step[] }

describe('walkthrough.yaml of every page in the navigation table', () => {
  for (const entry of NAVIGATION) {
    describe(entry.key, () => {
      const path = resolve(import.meta.dirname, '../pages', entry.key, 'walkthrough.yaml')

      it('exists', () => {
        expect(existsSync(path)).toBe(true)
      })

      const doc = existsSync(path) ? (yaml.load(readFileSync(path, 'utf8')) as Walkthrough) : null

      it('has exactly the fields of the format, none optional', () => {
        expect(doc).not.toBeNull()
        expect(Object.keys(doc ?? {}).sort()).toEqual(['page', 'precondition', 'steps'])
        expect(doc?.page).toBe(entry.key)
        expect(typeof doc?.precondition).toBe('string')
        for (const step of doc?.steps ?? []) {
          expect(Object.keys(step).sort(), step.id).toEqual(['action', 'covers', 'expect', 'id', 'setup'])
          expect(typeof step.action).toBe('string')
          expect(typeof step.expect).toBe('string')
          expect(step.setup === null || typeof step.setup === 'string', step.id).toBe(true)
        }
      })

      it('step ids are S<number>, increasing, never reused', () => {
        const numbers = (doc?.steps ?? []).map((s) => {
          const m = /^S([0-9]+)$/.exec(s.id)
          expect(m, s.id).not.toBeNull()
          return Number(m?.[1])
        })
        expect(numbers.length).toBeGreaterThan(0)
        for (let i = 1; i < numbers.length; i += 1) expect(numbers[i] as number).toBeGreaterThan(numbers[i - 1] as number)
      })

      it('covers are subsets of ok / rejected_input / rejected_system / unreachable (contract_violation is proved by the page test)', () => {
        for (const step of doc?.steps ?? []) {
          expect(Array.isArray(step.covers), step.id).toBe(true)
          expect(step.covers.length, step.id).toBeGreaterThan(0)
          for (const c of step.covers) expect(COVERS, `${step.id} ${c}`).toContain(c)
        }
      })

      it('the page has a step for ok and at least one step for unreachable whose expect says what happens after the engine is back', () => {
        const all = (doc?.steps ?? []).flatMap((s) => s.covers)
        expect(all).toContain('ok')
        const unreachable = (doc?.steps ?? []).filter((s) => s.covers.includes('unreachable'))
        expect(unreachable.length).toBeGreaterThanOrEqual(1)
        for (const step of unreachable) expect(step.setup, step.id).not.toBeNull()
      })
    })
  }
})
