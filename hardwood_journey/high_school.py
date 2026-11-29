"""High-school school, roster, tryout, call-up, and academic systems."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from random import Random


class RosterLevel(StrEnum):
    FRESHMAN = "FRESHMAN"
    JV = "JV"
    VARSITY = "VARSITY"


class SchoolClassification(StrEnum):
    A1 = "1A"
    A2 = "2A"
    A3 = "3A"
    A4 = "4A"
    A5 = "5A"
    A6 = "6A"
    PREP = "PREP"


@dataclass(frozen=True, slots=True)
class HighSchool:
    id: str
    name: str
    classification: SchoolClassification
    prep: bool = False
    invite_only: bool = False


@dataclass(slots=True)
class TryoutResult:
    score: float
    roster_level: RosterLevel


@dataclass(slots=True)
class RosterStatus:
    school: HighSchool
    roster_level: RosterLevel
    minutes: int


CLASSIFICATION_SCHEDULES: dict[SchoolClassification, int] = {
    SchoolClassification.A1: 15,
    SchoolClassification.A2: 15,
    SchoolClassification.A3: 20,
    SchoolClassification.A4: 20,
    SchoolClassification.A5: 25,
    SchoolClassification.A6: 25,
    SchoolClassification.PREP: 30,
}


def tryout_roster(score: float, *, prep: bool = False) -> RosterLevel:
    if not 0 <= score <= 100:
        raise ValueError("Tryout score must be between 0 and 100")
    if prep:
        if score < 65:
            raise ValueError("The player was cut from the prep-school tryout")
        return RosterLevel.VARSITY
    if score >= 75:
        return RosterLevel.VARSITY
    if score >= 55:
        return RosterLevel.JV
    return RosterLevel.FRESHMAN


def minutes_for_tryout(score: float, level: RosterLevel) -> int:
    base = {RosterLevel.FRESHMAN: 12, RosterLevel.JV: 18, RosterLevel.VARSITY: 24}[level]
    return max(0, min(40, base + round(max(0, min(100, score) - 50) * 0.12)))


def evaluate_academic_eligibility(gpa: float | None) -> bool:
    return gpa is not None and gpa > 2.0


def classify_rolling_call_up(ppg: float, *, injury_replacement_available: bool = False) -> RosterLevel | str:
    if ppg >= 25:
        return RosterLevel.VARSITY
    if ppg >= 20:
        return RosterLevel.VARSITY
    if ppg >= 15:
        return RosterLevel.JV
    if ppg >= 10:
        return "TEMPORARY_INJURY_REPLACEMENT" if injury_replacement_available else "NONE"
    return "NONE"


@dataclass(slots=True)
class FiveGameCallUpTracker:
    scores: list[float] = field(default_factory=list)

    def add_game(self, points: int) -> None:
        if points < 0:
            raise ValueError("Points cannot be negative")
        self.scores.append(float(points))
        if len(self.scores) > 5:
            self.scores.pop(0)

    @property
    def rolling_ppg(self) -> float:
        return sum(self.scores) / len(self.scores) if self.scores else 0.0


@dataclass(slots=True)
class AauTeam:
    id: str
    name: str
    tier: int


@dataclass(slots=True)
class AauSeason:
    team: AauTeam
    tournament_games: int = 0
    wins: int = 0
    losses: int = 0


def aau_tier1_invite_only(player_rating: float, recruiting_rating: float) -> bool:
    if player_rating < 0 or recruiting_rating < 0:
        raise ValueError("Ratings cannot be negative")
    return player_rating >= 78 and recruiting_rating >= 4


def enter_aau_tryout(team: AauTeam, tryout_score: float, *, seed: int | None = None) -> bool:
    if team.tier not in {2, 3}:
        raise ValueError("Tier 1 teams require invitations")
    if not 0 <= tryout_score <= 100:
        raise ValueError("Tryout score must be between 0 and 100")
    rng = Random(seed)
    return tryout_score + rng.uniform(-5, 5) >= 60


@dataclass(frozen=True, slots=True)
class AauPoolTournament:
    team_count: int
    guaranteed_games: int


def pool_tournament_games(team_count: int, guaranteed_games: int) -> AauPoolTournament:
    if team_count < 4:
        raise ValueError("Pool tournaments require at least 4 teams")
    if guaranteed_games < 1:
        raise ValueError("Pool tournaments require at least one game")
    return AauPoolTournament(team_count, guaranteed_games)


def advance_double_elimination_double_elimination(
    winner: str,
    loser: str,
    *,
    winner_bracket_has_lost: bool,
) -> str:
    """Resolve a true double-elimination bracket reset.

    The championship finalist from the winner's bracket must win twice if that team
    loses the first championship match; the loser-bracket finalist needs to win once.
    """
    if winner_bracket_has_lost:
        return loser
    return winner


@dataclass(frozen=True, slots=True)
class CallUpThreshold:
    minimum_ppg: float
    outcome: str


CALL_UP_THRESHOLDS = (
    CallUpThreshold(25.0, "GUARANTEED_STARTING_CALL_UP"),
    CallUpThreshold(20.0, "GUARANTEED_CALL_UP"),
    CallUpThreshold(15.0, "PROBABILISTIC_BENCH_CALL_UP"),
    CallUpThreshold(10.0, "TEMPORARY_INJURY_REPLACEMENT_ONLY"),
)
