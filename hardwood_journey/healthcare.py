"""Injury risk, medical staffing, recovery plans, and fatigue management."""

from __future__ import annotations

import random
from dataclasses import dataclass
from enum import StrEnum

from .models import PlayerProfile


class InjurySeverity(StrEnum):
    MINOR = "MINOR"
    MODERATE = "MODERATE"
    SEVERE = "SEVERE"


class InjuryType(StrEnum):
    MUSCLE_STRAIN = "MUSCLE_STRAIN"
    ANKLE_SPRAIN = "ANKLE_SPRAIN"
    KNEE_SPRAIN = "KNEE_SPRAIN"
    CONCUSSION = "CONCUSSION"
    FRACTURE = "FRACTURE"
    ACL_TEAR = "ACL_TEAR"
    ACHILLES_TEAR = "ACHILLES_TEAR"


_RECOVERY_RANGES: dict[InjuryType, tuple[InjurySeverity, int, int]] = {
    InjuryType.MUSCLE_STRAIN: (InjurySeverity.MINOR, 3, 14),
    InjuryType.ANKLE_SPRAIN: (InjurySeverity.MINOR, 3, 21),
    InjuryType.KNEE_SPRAIN: (InjurySeverity.MODERATE, 14, 56),
    InjuryType.CONCUSSION: (InjurySeverity.MODERATE, 7, 28),
    InjuryType.FRACTURE: (InjurySeverity.SEVERE, 42, 140),
    InjuryType.ACL_TEAR: (InjurySeverity.SEVERE, 180, 365),
    InjuryType.ACHILLES_TEAR: (InjurySeverity.SEVERE, 180, 365),
}


@dataclass(frozen=True, slots=True)
class MedicalStaff:
    """Team medical and performance staff quality scores, each rated 0–100."""

    athletic_training: int = 50
    sports_medicine: int = 50
    rehabilitation: int = 50
    strength_conditioning: int = 50

    def __post_init__(self) -> None:
        for name in ("athletic_training", "sports_medicine", "rehabilitation", "strength_conditioning"):
            value = getattr(self, name)
            if not isinstance(value, int) or isinstance(value, bool) or not 0 <= value <= 100:
                raise ValueError(f"{name} must be an integer from 0 to 100")

    @property
    def overall_quality(self) -> float:
        return (self.athletic_training + self.sports_medicine + self.rehabilitation + self.strength_conditioning) / 4


@dataclass(frozen=True, slots=True)
class InjuryRiskContext:
    fatigue: int
    injury_frequency: int = 50
    back_to_back: bool = False
    contact_level: float = 0.0
    games_played_recently: int = 0
    staff: MedicalStaff = MedicalStaff()

    def __post_init__(self) -> None:
        if not 0 <= self.fatigue <= 100:
            raise ValueError("Fatigue must be between 0 and 100")
        if not 0 <= self.injury_frequency <= 100:
            raise ValueError("Injury frequency must be between 0 and 100")
        if not 0 <= self.contact_level <= 1:
            raise ValueError("Contact level must be between 0 and 1")
        if self.games_played_recently < 0:
            raise ValueError("Recent games played cannot be negative")


@dataclass(frozen=True, slots=True)
class InjuryRisk:
    probability: float
    factors: tuple[str, ...]


def calculate_injury_risk(context: InjuryRiskContext) -> InjuryRisk:
    """Calculate an auditable per-game injury probability.

    Base chance is 0.7%; fatigue above 80 has a quadratic/exponential-like ramp.
    Frequency is a user realism modifier, while back-to-backs/contact add risk.
    Better prevention staff provides a bounded reduction, never eliminating risk.
    """
    probability = 0.007 * (0.25 + context.injury_frequency / 50)
    factors: list[str] = []
    if context.fatigue > 80:
        excess = context.fatigue - 80
        probability += 0.0007 * excess * excess
        factors.append("high_fatigue")
    if context.back_to_back:
        probability += 0.012
        factors.append("back_to_back")
    if context.contact_level:
        probability += 0.025 * context.contact_level
        factors.append("contact")
    if context.games_played_recently >= 4:
        probability += min(0.015, (context.games_played_recently - 3) * 0.003)
        factors.append("dense_schedule")

    prevention = context.staff.athletic_training * 0.00004 + context.staff.strength_conditioning * 0.00003
    probability *= max(0.55, 1 - prevention)
    return InjuryRisk(round(max(0.0, min(0.25, probability)), 5), tuple(factors))


@dataclass(slots=True)
class MedicalInjury:
    injury_type: InjuryType
    severity: InjurySeverity
    days_remaining: int
    games_remaining: int
    initial_days: int
    permanent_rating_loss: int = 0
    treated_days: int = 0

    def __post_init__(self) -> None:
        if self.days_remaining < 0 or self.games_remaining < 0 or self.initial_days < 1:
            raise ValueError("Injury recovery durations are invalid")
        if self.permanent_rating_loss < 0 or self.treated_days < 0:
            raise ValueError("Injury effects cannot be negative")
        if self.days_remaining > self.initial_days:
            raise ValueError("Remaining days cannot exceed initial recovery duration")

    @property
    def recovered(self) -> bool:
        return self.days_remaining == 0 and self.games_remaining == 0

    @property
    def return_to_play_eligible(self) -> bool:
        return self.recovered


def create_medical_injury(
    injury_type: InjuryType,
    *,
    recovery_days: int | None = None,
    seed: int | None = None,
) -> MedicalInjury:
    severity, low, high = _RECOVERY_RANGES[injury_type]
    days = random.Random(seed).randint(low, high) if recovery_days is None else recovery_days
    if not low <= days <= high:
        raise ValueError(f"{injury_type.value} recovery must be between {low} and {high} days")
    # Approximate schedule availability at 3.5 days per game; at least one missed game.
    games = max(1, (days + 3) // 4)
    return MedicalInjury(injury_type, severity, days, games, days)


@dataclass(frozen=True, slots=True)
class InjuryAssessment:
    risk: InjuryRisk
    injury: MedicalInjury | None


def assess_game_injury(
    context: InjuryRiskContext,
    *,
    seed: int,
) -> InjuryAssessment:
    risk = calculate_injury_risk(context)
    rng = random.Random(seed)
    if rng.random() >= risk.probability:
        return InjuryAssessment(risk, None)
    # Higher contact and fatigue increase severity weighting.
    severity_roll = rng.random() + max(0, context.fatigue - 70) / 150 + context.contact_level * 0.15
    if severity_roll < 0.78:
        injury_type = rng.choice((InjuryType.MUSCLE_STRAIN, InjuryType.ANKLE_SPRAIN))
    elif severity_roll < 1.15:
        injury_type = rng.choice((InjuryType.KNEE_SPRAIN, InjuryType.CONCUSSION))
    else:
        injury_type = rng.choice((InjuryType.FRACTURE, InjuryType.ACL_TEAR, InjuryType.ACHILLES_TEAR))
    return InjuryAssessment(risk, create_medical_injury(injury_type, seed=rng.randrange(2**32)))


def recover_injury(
    injury: MedicalInjury,
    *,
    days: int,
    staff: MedicalStaff = MedicalStaff(),
    physical_therapy: bool = False,
    rest: bool = False,
) -> int:
    """Advance recovery by calendar days, with treatment quality shortening recovery."""
    if days < 0:
        raise ValueError("Recovery days cannot be negative")
    if injury.recovered or days == 0:
        return 0
    quality = staff.rehabilitation * 0.55 + staff.sports_medicine * 0.45
    treatment_bonus = 0.10 if physical_therapy else 0.0
    rest_bonus = 0.08 if rest else 0.0
    recovery_rate = min(1.75, 1 + quality / 250 + treatment_bonus + rest_bonus)
    progress = min(injury.days_remaining, max(1, round(days * recovery_rate)))
    injury.days_remaining -= progress
    injury.treated_days += days
    # Games-out count follows elapsed recovery; do not clear games merely by treating once.
    games_elapsed = max(1, round(progress / 4))
    injury.games_remaining = max(0, injury.games_remaining - games_elapsed)
    if injury.days_remaining == 0:
        injury.games_remaining = 0
    return progress


def fatigue_injury_modifier(fatigue: int) -> float:
    """Return the fatigue-related multiplicative injury risk modifier."""
    if not 0 <= fatigue <= 100:
        raise ValueError("Fatigue must be between 0 and 100")
    if fatigue <= 80:
        return 1.0
    return round(1 + ((fatigue - 80) / 20) ** 2, 3)


@dataclass(slots=True)
class FatigueTracker:
    fatigue: int = 0
    consecutive_game_days: int = 0
    games_in_last_seven_days: int = 0

    def __post_init__(self) -> None:
        if not 0 <= self.fatigue <= 100:
            raise ValueError("Fatigue must be between 0 and 100")
        if self.consecutive_game_days < 0 or self.games_in_last_seven_days < 0:
            raise ValueError("Game tracking values cannot be negative")

    def record_game(self, minutes: int, *, contact_level: float = 0.0) -> int:
        if minutes < 0 or not 0 <= contact_level <= 1:
            raise ValueError("Invalid game workload")
        self.consecutive_game_days += 1
        self.games_in_last_seven_days += 1
        gain = round(minutes * 0.22 + contact_level * 12)
        self.fatigue = min(100, self.fatigue + gain)
        return self.fatigue

    def record_training(self, intensity: int = 1) -> int:
        if intensity < 0:
            raise ValueError("Training intensity cannot be negative")
        self.fatigue = min(100, self.fatigue + 15 * intensity)
        return self.fatigue

    def rest(self, *, days: int = 1, recovery_per_day: int = 18) -> int:
        if days < 0 or recovery_per_day < 0:
            raise ValueError("Rest inputs cannot be negative")
        self.fatigue = max(0, self.fatigue - days * recovery_per_day)
        self.consecutive_game_days = 0
        self.games_in_last_seven_days = max(0, self.games_in_last_seven_days - days)
        return self.fatigue

    @property
    def back_to_back(self) -> bool:
        return self.consecutive_game_days >= 2

    def apply_to_player(self, player: PlayerProfile) -> None:
        player.fatigue = self.fatigue

    @classmethod
    def from_player(cls, player: PlayerProfile) -> FatigueTracker:
        return cls(fatigue=player.fatigue)
