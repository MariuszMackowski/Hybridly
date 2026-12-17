import { useCallback, useState } from 'react'
import { fetchContext } from '../../api/hooks'
import type { TemplateOut } from '../../api/types'
import { uuid } from '../../lib/uuid'
import { createDraft, type WorkoutDraft } from './draft'
import { clearDraft, DRAFT_KEY, loadDraft, saveDraft } from './storage'

/** Draft state mirrored to localStorage (under `key`) on every change. */
export function useDraft(key = DRAFT_KEY) {
  const [draft, setDraftState] = useState<WorkoutDraft | null>(() => loadDraft(localStorage, key))
  const setDraft = useCallback((next: WorkoutDraft | null) => {
    if (next) saveDraft(next, localStorage, key)
    else clearDraft(localStorage, key)
    setDraftState(next)
  }, [key])
  const updateDraft = useCallback((fn: (d: WorkoutDraft) => WorkoutDraft) => {
    setDraftState((prev) => {
      if (!prev) return prev
      const next = fn(prev)
      saveDraft(next, localStorage, key)
      return next
    })
  }, [key])
  return { draft, setDraft, updateDraft }
}

/** Fetch contexts for every slot exercise and build a new draft. */
export async function startDraft(template: TemplateOut | null): Promise<WorkoutDraft> {
  const slots = template?.slots ?? []
  const contexts = await Promise.all(
    slots.map((s) => fetchContext(s.exercise_id, s.sets, s.rep_min, s.rep_max, null, s.target_rir)),
  )
  const byId = Object.fromEntries(contexts.map((c) => [c.exercise.id, c]))
  const draft = createDraft(template, byId, new Date(), uuid())
  saveDraft(draft)
  return draft
}
