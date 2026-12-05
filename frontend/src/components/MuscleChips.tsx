import type { ExerciseOut } from '../api/types'
import { muscleLabel } from '../lib/muscles'

/** Whether an exercise matches a primary-muscle filter (null = no filter). */
export const hasPrimary = (e: ExerciseOut, muscle: string | null) => !muscle || e.primary_muscles.includes(muscle)

/** Toggleable chip per primary muscle found among the exercises; tapping the active one clears it. */
export default function MuscleChips(props: {
  exercises: ExerciseOut[]
  value: string | null
  onChange: (muscle: string | null) => void
}) {
  const muscles = [...new Set(props.exercises.flatMap((e) => e.primary_muscles))].sort((a, b) =>
    muscleLabel(a).localeCompare(muscleLabel(b)),
  )
  return (
    <div className="chips">
      {muscles.map((m) => (
        <button
          key={m}
          className={`chip${props.value === m ? ' on' : ''}`}
          onClick={() => props.onChange(props.value === m ? null : m)}
        >
          {muscleLabel(m)}
        </button>
      ))}
    </div>
  )
}
