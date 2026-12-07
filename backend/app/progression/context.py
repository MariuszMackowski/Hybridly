from datetime import datetime, timedelta

from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.exercises.models import Exercise
from app.exercises.schemas import ExerciseOut
from app.progression.suggest import (
    PrevSet,
    Suggestion,
    SuggestionKind,
    effort_verdict,
    start_from_max,
    suggest_by_effort,
    suggest_sets,
)
from app.time import utc_now
from app.workouts.models import Workout, WorkoutExercise, WorkoutSet

# A target-RIR exercise not done for this long restarts from the recent max.
RESTART_AFTER = timedelta(days=28)
# How far back the max used for a restart may come from.
MAX_WINDOW = timedelta(weeks=12)


class PreviousSet(BaseModel):
    """A set from the most recent session of the exercise."""

    weight_kg: float | None
    reps: int | None
    seconds: int | None
    distance_m: float | None
    is_warmup: bool
    is_drop: bool
    effort: str | None


class PreviousSession(BaseModel):
    """Most recent session of the exercise."""

    workout_id: int
    started_at: datetime
    sets: list[PreviousSet]


class SuggestionOut(BaseModel):
    """Suggested target for one working set."""

    weight_kg: float
    reps: int
    kind: SuggestionKind
    reason: str | None = None  # "fatigued" when held back, "from_max" for a restart weight


FATIGUED_RECOVERY_PCT = 40
FATIGUED_MUSCLE_LEVEL = 0.7


def _hold_if_fatigued(db: Session, exercise: Exercise, suggestions, working) -> list[SuggestionOut]:
    """Turn weight increases into holds while the body or the exercise's muscles are fatigued."""
    from app.load.service import current_state  # local: load depends on workouts

    out = [SuggestionOut(**vars(s)) for s in suggestions]
    if not any(s.kind == SuggestionKind.increase for s in out) or not working:
        return out
    state = current_state(db)
    tired = state.recovery_pct < FATIGUED_RECOVERY_PCT or any(
        state.muscles.get(m, 0) >= FATIGUED_MUSCLE_LEVEL for m in exercise.primary_muscles
    )
    if not tired:
        return out
    held = []
    for i, s in enumerate(out):
        prev = working[min(i, len(working) - 1)]
        if s.kind == SuggestionKind.increase:
            s = SuggestionOut(
                weight_kg=prev.weight_kg,
                reps=prev.reps,
                kind=SuggestionKind.hold,
                reason="fatigued",
            )
        held.append(s)
    return held


class ExerciseContext(BaseModel):
    """Everything the logger needs to render one exercise card."""

    exercise: ExerciseOut
    grip: str | None
    previous: PreviousSession | None
    suggestions: list[SuggestionOut]


def _last_grip(db: Session, exercise: Exercise) -> str | None:
    """Grip used the last time the exercise was logged with one of its current grips."""
    return db.scalar(
        select(WorkoutExercise.grip)
        .join(Workout)
        .where(
            WorkoutExercise.exercise_id == exercise.id,
            WorkoutExercise.grip.in_(exercise.grips),
        )
        .order_by(Workout.started_at.desc())
        .limit(1)
    )


def resolve_grip(db: Session, exercise: Exercise, requested: str | None) -> str | None:
    """Requested grip if the exercise offers it, otherwise the last used one."""
    if not exercise.grips:
        return None
    if requested in exercise.grips:
        return requested
    return _last_grip(db, exercise)


def _recent_entries(
    db: Session, exercise_id: int, limit: int, grip: str | None = None
) -> list[WorkoutExercise]:
    """First occurrence of the exercise in each of its most recent workouts, newest first.

    With a grip, only entries logged with it; if there are none yet, entries logged
    without any grip (older history) stand in, so suggestions don't start from zero.
    """
    if grip is not None:
        return _recent_entries_where(
            db, exercise_id, limit, WorkoutExercise.grip == grip
        ) or _recent_entries_where(db, exercise_id, limit, WorkoutExercise.grip.is_(None))
    return _recent_entries_where(db, exercise_id, limit)


def _recent_entries_where(
    db: Session, exercise_id: int, limit: int, *conditions
) -> list[WorkoutExercise]:
    """Most recent entries of the exercise matching extra conditions, one per workout."""
    entries = db.scalars(
        select(WorkoutExercise)
        .join(Workout)
        .where(WorkoutExercise.exercise_id == exercise_id, *conditions)
        .order_by(Workout.started_at.desc(), WorkoutExercise.position)
        .options(selectinload(WorkoutExercise.sets), selectinload(WorkoutExercise.workout))
    )
    result: list[WorkoutExercise] = []
    for entry in entries:
        if result and result[-1].workout_id == entry.workout_id:
            continue
        result.append(entry)
        if len(result) == limit:
            break
    return result


def _working_rows(entry: WorkoutExercise | None) -> list[WorkoutSet]:
    """Working reps-sets of an entry; drop sets would stall progression."""
    if entry is None:
        return []
    return [s for s in entry.sets if s.reps and not s.is_warmup and not s.is_drop]


def _working_sets(entry: WorkoutExercise | None) -> list[PrevSet]:
    """Working reps-sets of an entry as suggestion input."""
    return [PrevSet(float(s.weight_kg or 0), s.reps) for s in _working_rows(entry)]


def _verdict(entry: WorkoutExercise | None) -> str | None:
    """How the entry felt overall, from the efforts marked on its working sets."""
    return effort_verdict([s.effort for s in _working_rows(entry)])


def _recent_max(db: Session, exercise_id: int) -> float | None:
    """Best e1RM of the exercise's working sets within MAX_WINDOW."""
    best = db.scalar(
        select(func.max(WorkoutSet.e1rm_kg))
        .join(WorkoutExercise, WorkoutSet.workout_exercise_id == WorkoutExercise.id)
        .join(Workout, WorkoutExercise.workout_id == Workout.id)
        .where(
            WorkoutExercise.exercise_id == exercise_id,
            Workout.started_at >= utc_now() - MAX_WINDOW,
            WorkoutSet.is_warmup.is_(False),
            WorkoutSet.is_drop.is_(False),
        )
    )
    return float(best) if best is not None else None


def _restart_from_max(
    db: Session, exercise: Exercise, last: WorkoutExercise | None, sets: int, rep_min: int, rir: int
) -> list[Suggestion] | None:
    """Starting weights from the recent max when a target-RIR exercise is new or after a break.

    Skipped for bodyweight exercises, whose e1RM includes the body itself.
    """
    if exercise.is_bodyweight or (last and utc_now() - last.workout.started_at < RESTART_AFTER):
        return None
    one_rm = _recent_max(db, exercise.id)
    if one_rm is None:
        return None
    return start_from_max(one_rm, sets, rep_min, rir, exercise.increment_kg)


def _suggest(
    db: Session,
    exercise: Exercise,
    last: WorkoutExercise | None,
    before: WorkoutExercise | None,
    sets: int,
    rep_min: int,
    rep_max: int,
    rir: int | None,
) -> tuple[list[Suggestion], str | None]:
    """Suggestions and their reason: restart from max, effort feedback, else double progression."""
    if exercise.measure != "reps":
        return [], None
    if rir is not None and (restart := _restart_from_max(db, exercise, last, sets, rep_min, rir)):
        return restart, "from_max"
    previous = _working_sets(last)
    args = (sets, rep_min, rep_max, exercise.increment_kg)
    by_effort = suggest_by_effort(previous, _verdict(last), _verdict(before), *args)
    return by_effort or suggest_sets(previous, _working_sets(before), *args), None


def build_context(
    db: Session,
    exercise: Exercise,
    sets: int,
    rep_min: int,
    rep_max: int,
    grip: str | None = None,
    rir: int | None = None,
) -> ExerciseContext:
    """Previous session plus suggestions for an exercise (and grip), aiming at `rir` if given."""
    grip = resolve_grip(db, exercise, grip)
    recent = _recent_entries(db, exercise.id, limit=2, grip=grip)
    last = recent[0] if recent else None
    before = recent[1] if len(recent) > 1 else None
    suggestions, reason = _suggest(db, exercise, last, before, sets, rep_min, rep_max, rir)
    previous = None
    if last is not None:
        previous = PreviousSession(
            workout_id=last.workout_id,
            started_at=last.workout.started_at,
            sets=[
                PreviousSet(
                    weight_kg=float(s.weight_kg) if s.weight_kg is not None else None,
                    reps=s.reps,
                    seconds=s.seconds,
                    distance_m=s.distance_m,
                    is_warmup=s.is_warmup,
                    is_drop=s.is_drop,
                    effort=s.effort,
                )
                for s in last.sets
            ],
        )
    return ExerciseContext(
        exercise=ExerciseOut.model_validate(exercise),
        grip=grip,
        previous=previous,
        suggestions=[
            s if reason is None else s.model_copy(update={"reason": reason})
            for s in _hold_if_fatigued(db, exercise, suggestions, _working_sets(last))
        ],
    )
