"""International competition cycles and national team selection."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class NationalTeamProfile:
    country: str
    reputation: float
    current_season_ppg: float
    current_season_efficiency: float


@dataclass(frozen=True, slots=True)
class NationalTeamTryout:
    invited: bool
    made_roster: bool
    roster_spots: int


def calculate_tournament_years(world_cup_year: int) -> tuple[int, int]:
    if world_cup_year < 1:
        raise ValueError("World Cup year must be positive")
    return world_cup_year, world_cup_year + 1


def invite_national_team(profile: NationalTeamProfile) -> bool:
    score = profile.reputation * 0.35 + profile.current_season_ppg * 1.1 + profile.current_season_efficiency * 0.8
    return score >= 70


def evaluate_tryout(profile: NationalTeamProfile, camp_score: float) -> NationalTeamTryout:
    if not 0 <= camp_score <= 100:
        raise ValueError("Camp score must be between 0 and 100")
    invited = invite_national_team(profile)
    made_roster = invited and camp_score >= 70
    return NationalTeamTryout(invited=invited, made_roster=made_roster, roster_spots=12)


@dataclass(frozen=True, slots=True)
class TournamentFormat:
    name: str
    team_count: int
    group_count: int
    group_size: int


WORLD_CUP_FORMAT = TournamentFormat("FIBA World Cup", 32, 8, 4)
OLYMPICS_FORMAT = TournamentFormat("Summer Olympics", 12, 3, 4)
