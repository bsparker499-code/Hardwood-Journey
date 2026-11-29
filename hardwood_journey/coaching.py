"""Post-playing coaching career, skill tree, and coaching carousel."""

from __future__ import annotations

from dataclasses import dataclass


COACHING_TIER_ORDER = (
    "HIGH_SCHOOL",
    "JUCO",
    "COLLEGE",
    "G_LEAGUE",
    "ABA",
    "OVERSEAS",
    "NBA",
    "NATIONAL_TEAM",
)


@dataclass(frozen=True, slots=True)
class CoachingLegacy:
    publicity: float
    championships: int
    hall_of_fame: bool


@dataclass(frozen=True, slots=True)
class CoachingSkills:
    offense: int = 50
    defense: int = 50
    player_development: int = 50
    recruiting: int = 50
    game_management: int = 50

    def __post_init__(self) -> None:
        for name in (
            "offense",
            "defense",
            "player_development",
            "recruiting",
            "game_management",
        ):
            if not 0 <= getattr(self, name) <= 100:
                raise ValueError(f"{name} must be between 0 and 100")


@dataclass(frozen=True, slots=True)
class CoachingOffer:
    role: str
    tier: str
    prestige: float


def initial_coaching_offer(legacy: CoachingLegacy) -> CoachingOffer:
    if legacy.publicity < 0 or legacy.championships < 0:
        raise ValueError("Legacy values cannot be negative")

    prestige = (
        legacy.publicity * 0.6
        + legacy.championships * 8
        + (25 if legacy.hall_of_fame else 0)
    )

    if prestige >= 75:
        return CoachingOffer("HEAD_COACH", "NBA", prestige)
    if prestige >= 55:
        return CoachingOffer("ASSISTANT_COACH", "COLLEGE", prestige)
    if prestige >= 35:
        return CoachingOffer("ASSISTANT_COACH", "JUCO", prestige)

    return CoachingOffer("HEAD_COACH", "HIGH_SCHOOL", prestige)


def evaluate_job_security(
    win_percentage: float,
    playoff_run: bool,
) -> str:
    if not 0 <= win_percentage <= 1:
        raise ValueError("Win percentage must be between 0 and 1")

    if win_percentage >= 0.55 and playoff_run:
        return "SECURE"
    if win_percentage >= 0.45:
        return "WATCH"

    return "HOT_SEAT"


def carousel_offer(status: str, reputation: float) -> CoachingOffer:
    if status not in {"HOT_SEAT", "WATCH", "SECURE"}:
        raise ValueError("Unknown job security status")
    if reputation < 0:
        raise ValueError("Reputation cannot be negative")

    if status == "SECURE" and reputation >= 60:
        return CoachingOffer("HEAD_COACH", "NBA", reputation)
    if reputation >= 50:
        return CoachingOffer("HEAD_COACH", "COLLEGE", reputation)
    if reputation >= 30:
        return CoachingOffer("ASSISTANT_COACH", "JUCO", reputation)

    return CoachingOffer("HEAD_COACH", "HIGH_SCHOOL", reputation)


def upgrade_coaching_skill(
    skills: CoachingSkills,
    skill: str,
    xp: int,
) -> CoachingSkills:
    valid = {
        "offense",
        "defense",
        "player_development",
        "recruiting",
        "game_management",
    }

    if skill not in valid:
        raise ValueError(f"Unknown coaching skill: {skill}")
    if xp < 0:
        raise ValueError("XP cannot be negative")

    values = {
        name: getattr(skills, name)
        for name in (
            "offense",
            "defense",
            "player_development",
            "recruiting",
            "game_management",
        )
    }
    values[skill] = min(100, values[skill] + xp)

    return CoachingSkills(**values)
