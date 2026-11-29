"""Competition rules and scenario timing by career tier."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True, slots=True)
class RuleSet:
    id: str
    level: Literal["HS", "JUCO", "COLLEGE", "GLEAGUE", "FIBA", "NBA", "ABA"]
    periods: Literal[2, 4]
    period_minutes: Literal[8, 10, 12, 20]
    shot_clock_seconds: int | None
    foul_out_limit: Literal[5, 6, 7]
    bonus_threshold: int
    pace_factor: float
    offensive_rebound_reset: int | None = None

    @property
    def game_minutes(self) -> int:
        return self.periods * self.period_minutes

    @property
    def scenarios_per_period(self) -> tuple[int, ...]:
        if self.periods == 2:
            return (4, 6)
        return (2, 2, 3, 3)


RULESETS: dict[str, RuleSet] = {
    "HS": RuleSet("HS", "HS", 4, 8, None, 5, 7, 1.8),
    "JUCO": RuleSet("JUCO", "JUCO", 2, 20, 30, 5, 7, 1.8, 20),
    "COLLEGE": RuleSet("COLLEGE", "COLLEGE", 2, 20, 30, 5, 7, 1.8, 20),
    "GLEAGUE": RuleSet("GLEAGUE", "GLEAGUE", 4, 12, 24, 6, 5, 1.55, 14),
    "FIBA": RuleSet("FIBA", "FIBA", 4, 10, 24, 5, 5, 1.65, 14),
    "NBA": RuleSet("NBA", "NBA", 4, 12, 24, 6, 5, 1.55, 14),
    "ABA": RuleSet("ABA", "ABA", 4, 12, 24, 7, 5, 1.7, 7),
}


def get_ruleset(level: str) -> RuleSet:
    try:
        return RULESETS[level.upper()]
    except KeyError as exc:
        raise ValueError(f"Unknown competition level: {level}") from exc
