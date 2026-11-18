import { Link } from 'react-router-dom'
import { useExerciseProgress } from '../../api/hooks'
import { RecentSessions, ToBeat } from '../progress/ExerciseStats'
import type { DraftExercise } from './draft'

/** Bottom sheet with an exercise's previous sessions (for the current grip), opened mid-workout. */
export default function ExerciseHistorySheet(props: { exercise: DraftExercise; onClose: () => void }) {
  const { exercise, onClose } = props
  const query = useExerciseProgress(exercise.exerciseId, exercise.grip ?? null)
  const data = query.data
  return (
    <div className="sheet-backdrop" onClick={onClose}>
      <div className="sheet stack" onClick={(e) => e.stopPropagation()}>
        <div className="row spread">
          <strong>
            {exercise.name}
            {exercise.grip && <span className="muted"> · {exercise.grip}</span>}
          </strong>
          <button className="btn-small" onClick={onClose}>
            Close
          </button>
        </div>
        <div className="sheet-list">
          {query.isPending && <div className="muted">Loading…</div>}
          {query.isError && <div className="banner">{query.error.message}</div>}
          {data && <ToBeat toBeat={data.to_beat} />}
          {data && data.recent.length === 0 && <div className="muted">No previous sessions.</div>}
          {data && <RecentSessions sessions={data.recent} />}
        </div>
        <Link to={`/exercises/${exercise.exerciseId}/progress`} className="muted">
          Full progress ›
        </Link>
      </div>
    </div>
  )
}
