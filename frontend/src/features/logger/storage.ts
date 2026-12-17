import type { WorkoutDraft } from './draft'

export const DRAFT_KEY = 'hybridly.draft.v1'
/** Separate slot for correcting a saved workout, so an in-progress workout is never overwritten. */
export const EDIT_KEY = 'hybridly.edit.v1'

/** Persist the in-progress workout. */
export function saveDraft(d: WorkoutDraft, s: Storage = localStorage, key = DRAFT_KEY): void {
  s.setItem(key, JSON.stringify(d))
}

/** Restore the in-progress workout; null if missing, corrupt or from another version. */
export function loadDraft(s: Storage = localStorage, key = DRAFT_KEY): WorkoutDraft | null {
  const raw = s.getItem(key)
  if (!raw) return null
  try {
    const parsed = JSON.parse(raw)
    return parsed?.version === 1 && Array.isArray(parsed.exercises) ? (parsed as WorkoutDraft) : null
  } catch {
    return null
  }
}

/** Forget the in-progress workout. */
export function clearDraft(s: Storage = localStorage, key = DRAFT_KEY): void {
  s.removeItem(key)
}
