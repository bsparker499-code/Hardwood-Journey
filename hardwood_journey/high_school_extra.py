"""Remaining Phase 3 functionality: transfers, prep tryouts, and summer training."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from .high_school import HighSchool, RosterLevel, tryout_roster


class SummerChoice(StrEnum):
    SKIP_AAU_TRAIN = "SKIP_AAU_TRAIN"
    JOIN_AAU = "JOIN_AAU"


@dataclass(frozen=True, slots=True)
class TransferResult:
    accepted: bool
    school: HighSchool
    roster_level: RosterLevel


def transfer_to_school(school: HighSchool, tryout_score: float) -> TransferResult:
    if school.prep:
        if school.invite_only:
            raise ValueError("This prep school is invite-only")
        level = tryout_roster(tryout_score, prep=True)
    else:
        level = tryout_roster(tryout_score)
    return TransferResult(True, school, level)


def enter_prep_tryout(school: HighSchool, tryout_score: float) -> TransferResult:
    if not school.prep:
        raise ValueError("This school is not a prep school")
    if school.invite_only:
        raise ValueError("Prep tryout requires an invitation")
    try:
        level = tryout_roster(tryout_score, prep=True)
    except ValueError:
        return TransferResult(False, school, RosterLevel.FRESHMAN)
    return TransferResult(True, school, level)


def offseason_summer_choice(choice: SummerChoice) -> dict[str, float]:
    if choice is SummerChoice.SKIP_AAU_TRAIN:
        return {"attribute_xp_multiplier": 1.25, "fatigue_recovery": 30.0, "scout_exposure": 0.0}
    if choice is SummerChoice.JOIN_AAU:
        return {"attribute_xp_multiplier": 0.85, "fatigue_recovery": 0.0, "scout_exposure": 1.0}
    raise ValueError("Unknown summer choice")
