import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { apiGet } from '../../api/client'
import { useDeleteWorkout, useWorkout, useWorkoutInsights } from '../../api/hooks'
import type { ExerciseOut } from '../../api/types'
import { dateTime, durationMin, kg } from '../../lib/format'
import { draftFromWorkout } from '../logger/draft'
import { EDIT_KEY, loadDraft, saveDraft } from '../logger/storage'
import SendToStrava from './SendToStrava'
import { InsightSummary, MuscleVolumeCard, type InsightMode } from './WorkoutInsights'

export default function WorkoutDetailPage() {
  const id = Number(useParams().id)
  const query = useWorkout(id)
  const insights = useWorkoutInsights(id).data
  const [mode, setMode] = useState<InsightMode>('volume')
  const [editError, setEditError] = useState<string | null>(null)
  const remove = useDeleteWorkout()
  const navigate = useNavigate()
  const w = query.data

  if (query.isError) return <div className="page banner">{query.error.message}</div>
  if (!w) return <div className="page muted">Loading…</div>

  const minutes = durationMin(w.started_at, w.ended_at)
  /** Delete after confirmation and go back to the list. */
  const onDelete = () => {
    if (!window.confirm('Delete this workout?')) return
    remove.mutate(w.id, { onSuccess: () => navigate('/history', { replace: true }) })
  }

  /** Open the logger on this workout; unsaved corrections of the same workout are resumed. */
  const onEdit = async () => {
    setEditError(null)
    if (loadDraft(localStorage, EDIT_KEY)?.editingId !== w.id) {
      try {
        const catalog = await apiGet<ExerciseOut[]>('/exercises?include_archived=true')
        saveDraft(draftFromWorkout(w, catalog), localStorage, EDIT_KEY)
      } catch (e) {
        setEditError(e instanceof Error ? e.message : String(e))
        return
      }
    }
    navigate(`/history/${w.id}/edit`)
  }

  return (
    <div className="page stack">
      <div className="row spread">
        <button className="btn-small" onClick={() => navigate('/history')}>
          ‹ History
        </button>
        <button className="btn-small" onClick={() => void onEdit()}>
          Edit
        </button>
      </div>
      {editError && <div className="banner">{editError}</div>}
      <div>
        <h1>{w.title ?? 'Workout'}</h1>
        <div className="muted">
          {dateTime(w.started_at)}
          {minutes !== null && ` · ${minutes} min`}
          {w.source === 'gravitus' && ' · imported from Gravitus'}
        </div>
      </div>
      {insights && <MuscleVolumeCard muscles={insights.muscles} />}
      {insights && (
        <div className="row spread">
          <span className="muted section-label">Workout</span>
          <div className="chips">
            {(['best', 'volume'] as const).map((m) => (
              <button key={m} className={`chip${mode === m ? ' on' : ''}`} onClick={() => setMode(m)}>
                {m === 'best' ? 'Best set' : 'Volume'}
              </button>
            ))}
          </div>
        </div>
      )}
      {w.exercises.map((ex, i) => {
        let working = 0
        return (
          <div key={`${ex.exercise_id}-${i}`} className="card">
            <div className="row spread">
              <div>
                <Link to={`/exercises/${ex.exercise_id}/progress`}>
                  <strong>{ex.exercise_name}</strong>
                  {ex.grip && <span className="muted"> · {ex.grip}</span>}
                </Link>
                {ex.per_side && <span className="badge"> per side</span>}
              </div>
              <InsightSummary insight={insights?.exercises[i] ?? null} mode={mode} />
            </div>
            <table className="sets">
              <thead>
                <tr>
                  <th>#</th>
                  <th>kg</th>
                  <th>{ex.sets.some((s) => s.distance_m !== null) ? 'm' : ex.sets.some((s) => s.seconds !== null) ? 's' : 'reps'}</th>
                  <th>e1RM</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {ex.sets.map((s) => (
                  <tr key={s.set_index} className={s.is_warmup ? 'muted' : ''}>
                    <td>{s.is_warmup ? 'W' : s.is_drop ? 'D' : ++working}</td>
                    <td>{kg(s.weight_kg)}</td>
                    <td>{s.reps ?? s.seconds ?? (s.distance_m !== null ? kg(s.distance_m) : '–')}</td>
                    <td>{s.e1rm_kg === null ? '–' : kg(s.e1rm_kg)}</td>
                    <td>{s.is_pr && <span className="badge badge-pr">PR</span>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )
      })}
      <SendToStrava workoutId={w.id} sentTo={w.strava_activity_id} />
      <button className="btn-danger btn-block" disabled={remove.isPending} onClick={onDelete}>
        Delete workout
      </button>
    </div>
  )
}
