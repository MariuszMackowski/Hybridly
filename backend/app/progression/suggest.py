from dataclasses import dataclass
from enum import StrEnum

from app.progression.e1rm import weight_for_reps


@dataclass(frozen=True)
class PrevSet:
    """A working set from an earlier session."""

    weight_kg: float
    reps: int


class SuggestionKind(StrEnum):
    increase = "increase"
    hold = "hold"
    reduce = "reduce"


@dataclass(frozen=True)
class Suggestion:
    """Target weight and reps for one set."""

    weight_kg: float
    reps: int
    kind: SuggestionKind


def _suggest_one(
    prev: PrevSet, before: PrevSet | None, rep_min: int, rep_max: int, increment_kg: float
) -> Suggestion:
    """Suggest one set when the exercise is not ready for a weight increase."""
    if prev.reps <= rep_min - 2:
        return Suggestion(max(0.0, prev.weight_kg - increment_kg), rep_min, SuggestionKind.reduce)
    if before is not None and before.weight_kg == prev.weight_kg and prev.reps <= before.reps - 2:
        return Suggestion(prev.weight_kg, prev.reps, SuggestionKind.hold)
    return Suggestion(prev.weight_kg, min(prev.reps + 1, rep_max), SuggestionKind.hold)


def suggest_sets(
    previous: list[PrevSet],
    before_previous: list[PrevSet],
    sets: int,
    rep_min: int,
    rep_max: int,
    increment_kg: float,
) -> list[Suggestion]:
    """Double progression: all sets at top of range -> add weight, else chase +1 rep."""
    if not previous:
        return []
    if increment_kg <= 0 and all(s.reps >= rep_max for s in previous):
        # No weight step (e.g. bodyweight core): progress by reps only.
        result = [Suggestion(s.weight_kg, s.reps + 1, SuggestionKind.increase) for s in previous]
    elif all(s.reps >= rep_max for s in previous):
        result = [
            Suggestion(s.weight_kg + increment_kg, rep_min, SuggestionKind.increase)
            for s in previous
        ]
    else:
        result = [
            _suggest_one(
                prev,
                before_previous[i] if i < len(before_previous) else None,
                rep_min,
                rep_max,
                increment_kg,
            )
            for i, prev in enumerate(previous)
        ]
    if len(result) < sets:
        result += [result[-1]] * (sets - len(result))
    return result[:sets]


def effort_verdict(efforts: list[str | None]) -> str | None:
    """Session feel from per-set efforts: 'hard' if any set was, 'easy' if even the last one was."""
    if "hard" in efforts:
        return "hard"
    if efforts and efforts[-1] == "easy":
        return "easy"
    return None


def suggest_by_effort(
    previous: list[PrevSet],
    verdict: str | None,
    before_verdict: str | None,
    sets: int,
    rep_min: int,
    rep_max: int,
    increment_kg: float,
) -> list[Suggestion] | None:
    """Override double progression after a session marked easy or hard; None to keep it.

    Easy: more weight at the same reps (more reps when there is no weight step).
    Hard: hold the weight and reps; hard twice in a row: one increment lighter.
    """
    if not previous or verdict is None:
        return None
    if verdict == "easy":
        up = SuggestionKind.increase
        result = [
            Suggestion(s.weight_kg + increment_kg, min(max(s.reps, rep_min), rep_max), up)
            if increment_kg > 0
            else Suggestion(s.weight_kg, s.reps + 1, up)
            for s in previous
        ]
    elif before_verdict == "hard":
        result = [
            Suggestion(max(0.0, s.weight_kg - increment_kg), rep_min, SuggestionKind.reduce)
            for s in previous
        ]
    else:
        result = [Suggestion(s.weight_kg, s.reps, SuggestionKind.hold) for s in previous]
    if len(result) < sets:
        result += [result[-1]] * (sets - len(result))
    return result[:sets]


def start_from_max(
    one_rm: float, sets: int, rep_min: int, rir: int, increment_kg: float
) -> list[Suggestion]:
    """Starting weight leaving `rir` reps in reserve at rep_min, rounded down to a plate step."""
    step = increment_kg or 0.5
    weight = weight_for_reps(one_rm, rep_min + rir)
    weight = max(0.0, (weight // step) * step)
    return [Suggestion(round(weight, 2), rep_min, SuggestionKind.hold)] * sets
