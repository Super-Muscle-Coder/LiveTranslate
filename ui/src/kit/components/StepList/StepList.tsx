import styles from './StepList.module.css'

export type StepListProps = { steps: readonly string[] }

// Numbered steps (a native ordered list, so a screen reader says "list, 4 items" and the number of each step).
export function StepList({ steps }: StepListProps) {
  return (
    <ol className={styles.list}>
      {steps.map((step) => (
        <li key={step} className={styles.step}>
          {step}
        </li>
      ))}
    </ol>
  )
}
