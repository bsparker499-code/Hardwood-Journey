"""NBA Draft combine scoring, eligibility, and two-round draft pool."""

from __future__ import annotations

from dataclasses import dataclass

from .pro_leagues import NBA_TEAMS, ProPlayer


@dataclass(frozen=True, slots=True)
class CombineResults:
    athleticism: float = 50.0
    shooting: float = 50.0
    skills: float = 50.0
    scrimmage: float = 50.0
    workouts: float = 50.0

    def __post_init__(self) -> None:
        for value in (self.athleticism, self.shooting, self.skills, self.scrimmage, self.workouts):
            if not 0 <= value <= 100:
                raise ValueError("Combine scores must be between 0 and 100")

    @property
    def score(self) -> float:
        return (
            self.athleticism * 0.20 + self.shooting * 0.20 + self.skills * 0.20
            + self.scrimmage * 0.25 + self.workouts * 0.15
        )


@dataclass(frozen=True, slots=True)
class DraftPick:
    overall_pick: int
    round: int
    team: str
    player_id: str
    guaranteed: bool
    rookie_scale_years: int


def draft_eligible(player: ProPlayer) -> bool:
    return player.years_removed_from_high_school >= 1 and player.age >= 18


def projection_score(player: ProPlayer, combine: CombineResults, season_efficiency: float = 0.0) -> float:
    if not 0 <= player.overall <= 100:
        raise ValueError("Player overall must be between 0 and 100")
    return player.overall * 0.65 + combine.score * 0.25 + max(-20.0, min(20.0, season_efficiency)) * 0.10


def run_draft(
    prospects: list[ProPlayer],
    combines: dict[str, CombineResults] | None = None,
    *,
    lottery_order: list[str] | None = None,
) -> list[DraftPick]:
    """Create a 60-pick draft order; lottery_order may provide picks 1–14 team order."""
    combines = combines or {}
    eligible = [player for player in prospects if draft_eligible(player)]
    ranked = sorted(
        eligible,
        key=lambda player: projection_score(player, combines.get(player.player_id, CombineResults())),
        reverse=True,
    )[:60]
    if lottery_order is not None:
        if len(lottery_order) != 14 or len(set(lottery_order)) != 14:
            raise ValueError("Lottery order must contain 14 unique teams")
        if any(team not in NBA_TEAMS for team in lottery_order):
            raise ValueError("Lottery order contains an unknown NBA team")
        lottery_teams = lottery_order
    else:
        lottery_teams = list(NBA_TEAMS[:14])

    remaining_teams = [team for team in NBA_TEAMS if team not in lottery_teams]
    picks: list[DraftPick] = []
    for index, player in enumerate(ranked):
        overall_pick = index + 1
        if overall_pick <= 14:
            team = lottery_teams[overall_pick - 1]
        else:
            team = remaining_teams[(overall_pick - 15) % len(remaining_teams)]
        round_number = 1 if overall_pick <= 30 else 2
        picks.append(DraftPick(
            overall_pick=overall_pick,
            round=round_number,
            team=team,
            player_id=player.player_id,
            guaranteed=round_number == 1,
            rookie_scale_years=4 if round_number == 1 else 0,
        ))
    return picks


def undrafted_paths(player: ProPlayer) -> tuple[str, ...]:
    return ("UDFA", "TWO_WAY", "EXHIBIT_10", "SUMMER_LEAGUE", "G_LEAGUE", "OVERSEAS", "ABA")
