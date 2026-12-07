from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.muscles import Muscle


class ExerciseIn(BaseModel):
    """Editable exercise fields."""

    name: str = Field(min_length=1, max_length=120)
    aliases: list[str] = []
    primary_muscles: list[Muscle]
    secondary_muscles: list[Muscle] = []
    measure: Literal["reps", "time", "distance"] = "reps"
    load_factor: float = Field(default=1.0, ge=0)
    increment_kg: float = Field(default=2.5, ge=0)
    is_bodyweight: bool = False
    per_side: bool = False
    grips: list[Annotated[str, Field(min_length=1, max_length=40)]] = []
    # Set counts used when the exercise is added to a workout outside a template.
    default_sets: int = Field(default=3, ge=1, le=20)
    default_warmup_sets: int = Field(default=0, ge=0, le=10)
    default_drop_sets: int = Field(default=0, ge=0, le=5)
    note: str | None = None


class ExerciseOut(ExerciseIn):
    """Exercise as returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    archived: bool
