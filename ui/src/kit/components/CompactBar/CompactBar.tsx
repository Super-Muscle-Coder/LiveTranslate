import type { ReactNode } from 'react'
import { useRef } from 'react'
import styles from './CompactBar.module.css'
import { useBlockMorph } from './use_block_morph'

// The parts of the main cluster that the morph knows by name: the three that stay (device, meter, and the end slot of the bar itself),
// "extra" (leaves the row when the block is compact), "enter" (is drawn only when the block is compact).
export type CompactSlotName = 'device' | 'meter' | 'extra' | 'enter'

export function CompactSlot({ slot, children }: { slot: CompactSlotName; children: ReactNode }) {
  return (
    <div className={styles.slot} data-slot={slot}>
      {children}
    </div>
  )
}

export type CompactBarProps = {
  // true: the block is one short row; false: the row plus the folded rows below it. It is ONE tree in both states (nothing is unmounted
  // and mounted again), so the parts that stay are the same elements before and after.
  compact: boolean
  // the name of the row, for assistive technology (given only while it is compact)
  label: string
  // the cluster at the start of the row: CompactSlot children. Each child keeps its size; when the window is narrow the cluster wraps.
  main: ReactNode
  // the right group, before the end: CompactSlot children drawn only while compact (the languages or the pair, the clock of the session)
  trail?: ReactNode
  // what ends the row, always at its right end (the Start / Stop button)
  end: ReactNode
  // the rows that fold away when compact (their height goes 1fr -> 0fr)
  fold: ReactNode
  // what is told under the block (a reason, a refusal); fades in last when the block opens
  after?: ReactNode
}

// One block that is a row when compact and a form when not. The choreography between the two states is use_block_morph.ts (transform and
// opacity of the parts, one grid-template-rows for the folded rows); with no motion allowed, or on the first draw, the state just is.
export function CompactBar({ compact, label, main, trail, end, fold, after }: CompactBarProps) {
  const rootRef = useRef<HTMLDivElement>(null)
  useBlockMorph(rootRef, compact)
  return (
    <div ref={rootRef} className={styles.block} data-compact-bar="true" data-layout={compact ? 'compact' : 'expanded'}>
      <div className={styles.bar} role={compact ? 'group' : undefined} aria-label={compact ? label : undefined}>
        <div className={styles.cluster}>{main}</div>
        <div className={styles.right}>
          {trail}
          <div className={styles.end} data-slot="end">
            {end}
          </div>
        </div>
      </div>
      <div className={styles.fold} data-fold="true">
        <div className={styles.foldInner} data-fold-inner="true" inert={compact}>
          <div className={styles.foldContent} data-fold-content="true">
            {fold}
          </div>
        </div>
      </div>
      <div className={styles.after} data-after="true">
        {after}
      </div>
    </div>
  )
}
