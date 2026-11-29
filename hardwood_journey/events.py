"""Injury recovery, media choices, and locker-room chemistry events."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class InjurySeverity(StrEnum):
    MINOR = "MINOR"
    MODERATE = "MODERATE"
    SEVERE = "SEVERE"


_RECOVERY_DAYS = {
    InjurySeverity.MINOR: (3, 10),
    InjurySeverity.MODERATE: (14, 35),
    InjurySeverity.SEVERE: (45, 120),
}


@dataclass(slots=True)
class Injury:
    name: str
    severity: InjurySeverity
    days_remaining: int

    def __post_init__(self) -> None:
        if not self.name.strip() or self.days_remaining < 0:
            raise ValueError("Injury requires a name and non-negative recovery days")

    @property
    def recovered(self) -> bool:
        return self.days_remaining == 0


def create_injury(name: str, severity: InjurySeverity, *, recovery_days: int | None = None) -> Injury:
    low, high = _RECOVERY_DAYS[severity]
    days = (low + high) // 2 if recovery_days is None else recovery_days
    if not low <= days <= high:
        raise ValueError(f"{severity.value} injury recovery must be between {low} and {high} days")
    return Injury(name, severity, days)


def recover_injury(injury: Injury, days: int) -> int:
    if days < 0:
        raise ValueError("Recovery days cannot be negative")
    recovered = min(days, injury.days_remaining)
    injury.days_remaining -= recovered
    return recovered


def recovery_days_with_care(days: int, treatment_quality: int) -> int:
    if days < 0 or not 0 <= treatment_quality <= 100:
        raise ValueError("Invalid recovery duration or treatment quality")
    return max(0, round(days * (1.0 - treatment_quality * 0.003)))


@dataclass(frozen=True, slots=True)
class PressConferenceResult:
    morale_delta: int
    hype_delta: int
    chemistry_delta: int
    headline: str


def postgame_press_conference(choice: str, *, won: bool, standout: bool = False) -> PressConferenceResult:
    outcomes = {
        "TEAM_FIRST": (4, 1, 5, "Player credits the team"),
        "CONFIDENT": (2, 5, -1, "Player makes a confident statement"),
        "ACCOUNTABLE": (3, 2, 2, "Player takes responsibility"),
    }
    if choice not in outcomes:
        raise ValueError("Unknown press-conference response")
    morale, hype, chemistry, headline = outcomes[choice]
    if not won:
        morale -= 2
        hype -= 1
    if standout:
        hype += 2
    return PressConferenceResult(morale, hype, chemistry, headline)


@dataclass(frozen=True, slots=True)
class ChemistryEvent:
    title: str
    choice: str
    chemistry_delta: int
    morale_delta: int


def resolve_chemistry_event(event: str, choice: str) -> ChemistryEvent:
    choices = {
        ("TEAM_DINNER", "ATTEND"): (5, 2),
        ("TEAM_DINNER", "SKIP"): (-2, 0),
        ("PRACTICE_CONFLICT", "MEDIATE"): (6, 1),
        ("PRACTICE_CONFLICT", "ESCALATE"): (-6, -2),
        ("ROOKIE_MENTORING", "MENTOR"): (4, 3),
        ("ROOKIE_MENTORING", "IGNORE"): (-1, 0),
    }
    key = (event, choice)
    if key not in choices:
        raise ValueError("Unknown chemistry event choice")
    chemistry, morale = choices[key]
    return ChemistryEvent(event.replace("_", " ").title(), choice, chemistry, morale)
