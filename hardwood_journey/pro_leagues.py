"""NBA and G League teams, schedules, contracts, and call-up rules."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum


NBA_TEAMS: tuple[str, ...] = (
    "Atlanta Hawks", "Boston Celtics", "Brooklyn Nets", "Charlotte Hornets", "Chicago Bulls",
    "Cleveland Cavaliers", "Dallas Mavericks", "Denver Nuggets", "Detroit Pistons", "Golden State Warriors",
    "Houston Rockets", "Indiana Pacers", "Los Angeles Clippers", "Los Angeles Lakers", "Memphis Grizzlies",
    "Miami Heat", "Milwaukee Bucks", "Minnesota Timberwolves", "New Orleans Pelicans", "New York Knicks",
    "Oklahoma City Thunder", "Orlando Magic", "Philadelphia 76ers", "Phoenix Suns", "Portland Trail Blazers",
    "Sacramento Kings", "San Antonio Spurs", "Toronto Raptors", "Utah Jazz", "Washington Wizards",
)

GLEAGUE_TEAMS: tuple[str, ...] = (
    "Austin Spurs", "Birmingham Squadron", "Capital City Go-Go", "Cleveland Charge",
    "College Park Skyhawks", "Delaware Blue Coats", "Grand Rapids Gold", "Greensboro Swarm",
    "Iowa Wolves", "Maine Celtics", "Memphis Hustle", "Mexico City Capitanes",
    "Motor City Cruise", "Osceola Magic", "Raptors 905", "Rio Grande Valley Vipers",
    "Salt Lake City Stars", "San Diego Clippers", "Santa Cruz Warriors", "Sioux Falls Skyforce",
    "South Bay Lakers", "Stockton Kings", "Texas Legends", "Westchester Knicks",
    "Windy City Bulls", "Wisconsin Herd", "Long Island Nets", "Oklahoma City Blue",
    "Rip City Remix", "Skyhawks affiliate", "Valley Suns",
)


class ContractType(StrEnum):
    STANDARD = "STANDARD"
    TWO_WAY = "TWO_WAY"
    TEN_DAY = "TEN_DAY"
    EXHIBIT_10 = "EXHIBIT_10"
    SUMMER_LEAGUE = "SUMMER_LEAGUE"


@dataclass(frozen=True, slots=True)
class LeagueSchedule:
    regular_season_games: int
    tip_off_games: int = 0
    showcase_games: int = 0
    playoff_teams_per_conference: int = 0


NBA_SCHEDULE = LeagueSchedule(regular_season_games=82, playoff_teams_per_conference=8)
GLEAGUE_SCHEDULE = LeagueSchedule(
    regular_season_games=50,
    tip_off_games=14,
    showcase_games=7,
    playoff_teams_per_conference=8,
)


@dataclass(slots=True)
class PlayerPerformance:
    points_per_game: float = 0.0
    rebounds_per_game: float = 0.0
    nba_games_played: int = 0
    nba_points_per_game: float = 0.0
    nba_rebounds_per_game: float = 0.0


def qualifies_for_two_way(performance: PlayerPerformance) -> bool:
    return performance.points_per_game >= 20 or (
        performance.points_per_game >= 15 and performance.rebounds_per_game >= 10
    )


def qualifies_for_standard_callup(performance: PlayerPerformance, contract: ContractType) -> bool:
    if contract not in {ContractType.TWO_WAY, ContractType.TEN_DAY}:
        return False
    minimum_games = 6 if contract is ContractType.TWO_WAY else 5
    return performance.nba_games_played >= minimum_games and (
        performance.nba_points_per_game >= 10 or performance.nba_rebounds_per_game >= 7
    )


def make_ten_day_contract() -> dict[str, int | str]:
    return {"type": ContractType.TEN_DAY.value, "nba_games": 5}


def g_league_direct_from_high_school_draft_eligible(seasons_in_gleague: int) -> bool:
    """HS direct-entry players enter the draft pool after their first G League season."""
    return seasons_in_gleague >= 1


@dataclass(slots=True)
class ProPlayer:
    player_id: str
    name: str
    age: int
    position: str
    overall: int
    salary: int = 0
    contract: ContractType | None = None
    team: str | None = None
    years_removed_from_high_school: int = 0
    g_league_stats: PlayerPerformance = field(default_factory=PlayerPerformance)


@dataclass(frozen=True, slots=True)
class PlayInResult:
    seed: int
    qualified: bool


def nba_play_in_result(seed: int, wins: int) -> PlayInResult:
    if seed not in {7, 8, 9, 10}:
        raise ValueError("Play-in seed must be between 7 and 10")
    if wins not in {0, 1, 2}:
        raise ValueError("Wins must be 0, 1, or 2")
    if seed in {7, 8}:
        qualified = wins >= 1
    else:
        qualified = wins >= 2
    return PlayInResult(seed, qualified)
