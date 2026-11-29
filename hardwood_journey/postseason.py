"""Postseason brackets, championships, offseason development, and free agency."""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from .pro_leagues import ProPlayer
from .roster import RosterManager, TeamRoster


@dataclass(frozen=True, slots=True)
class StandingsEntry:
    team: str
    conference: str
    wins: int
    losses: int
    rating: float

    def __post_init__(self) -> None:
        if not self.team.strip() or not self.conference.strip():
            raise ValueError("Standings entries require team and conference")
        if self.wins < 0 or self.losses < 0:
            raise ValueError("Wins and losses cannot be negative")
        if not 0 <= self.rating <= 100:
            raise ValueError("Team rating must be between 0 and 100")


@dataclass(frozen=True, slots=True)
class SeededTeam:
    team: str
    conference: str
    seed: int
    wins: int
    losses: int
    rating: float


@dataclass(frozen=True, slots=True)
class SeriesResult:
    round_name: str
    conference: str
    higher_seed: SeededTeam
    lower_seed: SeededTeam
    games: tuple[str, ...]
    winner: SeededTeam
    loser: SeededTeam


@dataclass(frozen=True, slots=True)
class FinalsMVP:
    player_id: str
    player_name: str
    team: str
    average_points: float
    average_rebounds: float
    average_assists: float


@dataclass(frozen=True, slots=True)
class PlayoffResult:
    seeds: dict[str, tuple[SeededTeam, ...]]
    series: tuple[SeriesResult, ...]
    champion: SeededTeam
    runner_up: SeededTeam
    finals_mvp: FinalsMVP


def seed_playoff_teams(
    standings: list[StandingsEntry] | tuple[StandingsEntry, ...], *, teams_per_conference: int = 8
) -> dict[str, tuple[SeededTeam, ...]]:
    """Rank each conference by wins, win percentage, rating, then team name."""
    if teams_per_conference < 1:
        raise ValueError("At least one playoff team per conference is required")
    if len({entry.team for entry in standings}) != len(standings):
        raise ValueError("Standings cannot contain duplicate teams")
    conferences: dict[str, list[StandingsEntry]] = {}
    for entry in standings:
        conferences.setdefault(entry.conference, []).append(entry)
    seeded: dict[str, tuple[SeededTeam, ...]] = {}
    for conference, entries in conferences.items():
        ranked = sorted(
            entries,
            key=lambda row: (
                -(row.wins / (row.wins + row.losses) if row.wins + row.losses else 0),
                -row.wins,
                -row.rating,
                row.team,
            ),
        )[:teams_per_conference]
        seeded[conference] = tuple(
            SeededTeam(row.team, conference, index + 1, row.wins, row.losses, row.rating)
            for index, row in enumerate(ranked)
        )
    return seeded


def simulate_best_of_seven(
    team_a: SeededTeam,
    team_b: SeededTeam,
    *,
    seed: int,
    round_name: str = "SERIES",
) -> SeriesResult:
    """Play a deterministic seven-game maximum series with a 2-2-1-1-1 home pattern."""
    if team_a.conference != team_b.conference and round_name != "FINALS":
        raise ValueError("Conference playoff series must use teams from the same conference")
    if team_a.team == team_b.team:
        raise ValueError("A team cannot play itself")
    higher, lower = sorted((team_a, team_b), key=lambda team: (team.seed, team.team))
    rng = random.Random(seed)
    wins = {higher.team: 0, lower.team: 0}
    game_results: list[str] = []
    home_pattern = (higher.team, higher.team, lower.team, lower.team, higher.team, lower.team, higher.team)
    while max(wins.values()) < 4:
        game_number = len(game_results)
        home = home_pattern[game_number]
        advantage = (higher.rating - lower.rating) / 100 + (0.055 if home == higher.team else -0.025)
        higher_chance = max(0.15, min(0.85, 0.5 + advantage))
        higher_wins = rng.random() < higher_chance
        winner = higher if higher_wins else lower
        wins[winner.team] += 1
        game_results.append(f"Game {game_number + 1}: {winner.team} wins (home: {home})")
    winner = higher if wins[higher.team] == 4 else lower
    loser = lower if winner is higher else higher
    return SeriesResult(round_name, winner.conference, higher, lower, tuple(game_results), winner, loser)


def _bracket_round(teams: tuple[SeededTeam, ...], round_name: str, seed: int) -> tuple[list[SeededTeam], list[SeriesResult]]:
    if len(teams) % 2:
        raise ValueError("Bracket round must contain an even number of teams")
    winners: list[SeededTeam] = []
    series: list[SeriesResult] = []
    for match_index in range(len(teams) // 2):
        high = teams[match_index]
        low = teams[-(match_index + 1)]
        result = simulate_best_of_seven(high, low, seed=seed + match_index, round_name=round_name)
        winners.append(result.winner)
        series.append(result)
    return winners, series


def _simulate_finals_mvp(
    champion: SeededTeam,
    runner_up: SeededTeam,
    rosters: RosterManager | None,
    rng: random.Random,
) -> FinalsMVP:
    candidates: list[ProPlayer] = []
    if rosters is not None:
        candidates.extend(rosters.roster(champion.team).players.values())
    if candidates:
        # Seeded series production: star quality drives expected output, with bounded variance.
        stats = [
            (player, rng.gauss(0.42 * player.overall, 3.0), rng.gauss(0.12 * player.overall, 2.0),
             rng.gauss(0.16 * player.overall, 2.0))
            for player in candidates
        ]
        player, points, rebounds, assists = max(
            stats, key=lambda row: row[1] + 0.7 * row[2] + 0.8 * row[3]
        )
        return FinalsMVP(
            player.player_id, player.name, champion.team,
            round(max(0, points), 1), round(max(0, rebounds), 1), round(max(0, assists), 1),
        )
    return FinalsMVP(
        f"{champion.team}:team", f"{champion.team} Team", champion.team,
        round(champion.rating * 0.42, 1), round(champion.rating * 0.12, 1),
        round(champion.rating * 0.16, 1),
    )


def simulate_playoffs(
    standings: list[StandingsEntry] | tuple[StandingsEntry, ...],
    *,
    seed: int = 1,
    teams_per_conference: int = 8,
    rosters: RosterManager | None = None,
) -> PlayoffResult:
    """Seed and simulate a two-conference, elimination-style best-of-seven bracket."""
    seeds = seed_playoff_teams(standings, teams_per_conference=teams_per_conference)
    if len(seeds) != 2:
        raise ValueError("A championship bracket requires exactly two conferences")
    if any(len(teams) != teams_per_conference for teams in seeds.values()):
        raise ValueError("Each conference must have enough teams to fill the playoff bracket")
    all_series: list[SeriesResult] = []
    conference_champions: list[SeededTeam] = []
    for conference_index, (conference, entries) in enumerate(sorted(seeds.items())):
        advancing = list(entries)
        round_number = 1
        while len(advancing) > 1:
            advancing, results = _bracket_round(
                tuple(advancing), f"{conference} ROUND {round_number}", seed + conference_index * 1000 + round_number * 100,
            )
            all_series.extend(results)
            round_number += 1
        conference_champions.append(advancing[0])
    finals = simulate_best_of_seven(
        conference_champions[0], conference_champions[1], seed=seed + 10_000, round_name="FINALS"
    )
    all_series.append(finals)
    finals_mvp = _simulate_finals_mvp(finals.winner, finals.loser, rosters, random.Random(seed + 20_000))
    return PlayoffResult(seeds, tuple(all_series), finals.winner, finals.loser, finals_mvp)


@dataclass(frozen=True, slots=True)
class ProgressionReport:
    player_id: str
    old_age: int
    new_age: int
    old_overall: int
    new_overall: int
    overall_change: int
    retired: bool


def progress_offseason(
    player: ProPlayer,
    *,
    seed: int,
    development: int = 0,
    decline_start_age: int = 30,
    retirement_age: int = 40,
) -> ProgressionReport:
    """Age a player one year and apply deterministic seeded development or aging decline."""
    if not 0 <= player.overall <= 100:
        raise ValueError("Player overall must be between 0 and 100")
    if development < -10 or development > 10:
        raise ValueError("Development modifier must be between -10 and 10")
    if decline_start_age < 18 or retirement_age <= decline_start_age:
        raise ValueError("Aging thresholds are invalid")
    old_age, old_overall = player.age, player.overall
    player.age += 1
    rng = random.Random(seed)
    if player.age < decline_start_age:
        change = rng.randint(0, 3) + development
    elif player.age <= decline_start_age + 2:
        change = rng.randint(-1, 1) + development
    else:
        decline = min(5, 1 + (player.age - decline_start_age - 3) // 2)
        change = rng.randint(-decline, 0) + development
    player.overall = max(25, min(99, old_overall + change))
    return ProgressionReport(
        player.player_id, old_age, player.age, old_overall, player.overall,
        player.overall - old_overall, player.age >= retirement_age,
    )


@dataclass(frozen=True, slots=True)
class FreeAgencyOffer:
    team: str
    salary: int
    years: int = 1
    role: str = "ROTATION"
    guaranteed: bool = True

    def __post_init__(self) -> None:
        if not self.team.strip() or self.salary < 0 or self.years < 1:
            raise ValueError("Free-agency offer requires a team, non-negative salary, and positive term")
        if self.role not in {"STAR", "STARTER", "ROTATION", "BENCH", "DEVELOPMENT"}:
            raise ValueError("Unknown roster role")


@dataclass(frozen=True, slots=True)
class FreeAgencyResult:
    signed: bool
    player_id: str
    team: str | None
    salary: int
    reason: str


def sign_free_agent(
    player: ProPlayer,
    offers: list[FreeAgencyOffer] | tuple[FreeAgencyOffer, ...],
    rosters: RosterManager,
    *,
    minimum_salary: int = 0,
) -> FreeAgencyResult:
    """Choose the best feasible offer, sign the player, and add them to the roster."""
    if minimum_salary < 0:
        raise ValueError("Minimum salary cannot be negative")
    if player.team is not None:
        return FreeAgencyResult(False, player.player_id, player.team, player.salary, "Player is already under team control")
    if not offers:
        return FreeAgencyResult(False, player.player_id, None, 0, "No offers received")
    ranked = sorted(
        offers,
        key=lambda offer: (
            offer.salary + (100_000 if offer.guaranteed else 0)
            + {"STAR": 500_000, "STARTER": 300_000, "ROTATION": 150_000, "BENCH": 50_000, "DEVELOPMENT": 0}[offer.role],
            offer.years,
            offer.team,
        ),
        reverse=True,
    )
    for offer in ranked:
        if offer.salary < minimum_salary:
            continue
        try:
            roster = rosters.roster(offer.team)
        except ValueError:
            continue
        if len(roster.players) >= roster.maximum_size:
            continue
        player.salary = offer.salary
        roster.add_player(player)
        return FreeAgencyResult(True, player.player_id, offer.team, offer.salary, "Signed the best available roster-eligible offer")
    return FreeAgencyResult(False, player.player_id, None, 0, "No offer met minimum salary and roster availability")
