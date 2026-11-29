"""Historical records, career milestones, Hall of Fame, and franchise history."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import StrEnum
from typing import Any


class RecordScope(StrEnum):
    SINGLE_GAME = "SINGLE_GAME"
    SINGLE_SEASON = "SINGLE_SEASON"
    CAREER = "CAREER"


@dataclass(frozen=True, slots=True)
class RecordEntry:
    player_id: str
    player_name: str
    value: float
    season: str
    team: str = ""
    scope: RecordScope = RecordScope.CAREER
    league: str = ""
    detail: str = ""

    def __post_init__(self) -> None:
        if not self.player_id.strip() or not self.player_name.strip():
            raise ValueError("Record entry requires a player ID and name")
        if not self.season.strip():
            raise ValueError("Record entry requires a season")
        if not isinstance(self.value, (int, float)) or isinstance(self.value, bool):
            raise ValueError("Record value must be numeric")
        if self.value < 0:
            raise ValueError("Record value cannot be negative")
        if not isinstance(self.scope, RecordScope):
            object.__setattr__(self, "scope", RecordScope(self.scope))


@dataclass(frozen=True, slots=True)
class HistoricalBenchmark:
    league: str
    category: str
    value: float
    holder: str
    season: str = ""


# Selected authentic milestones named in the design specification. These are comparison
# benchmarks, not assumed to be exhaustive or current records for every league.
HISTORICAL_BENCHMARKS: tuple[HistoricalBenchmark, ...] = (
    HistoricalBenchmark("HIGH_SCHOOL", "single_game_points", 135, "Danny Heater", "1960"),
    HistoricalBenchmark("COLLEGE_D1", "single_game_points", 100, "Frank Selvy", "1954"),
    HistoricalBenchmark("COLLEGE_D1", "career_points", 3667, "Pete Maravich", "1967–70"),
    HistoricalBenchmark("NBA", "single_game_points", 100, "Wilt Chamberlain", "1962"),
    HistoricalBenchmark("NBA", "single_season_ppg", 50.4, "Wilt Chamberlain", "1961–62"),
    HistoricalBenchmark("NBA", "career_points", 40000, "LeBron James", "active benchmark"),
    HistoricalBenchmark("EUROLEAGUE", "single_game_points", 50, "Nigel Hayes-Davis", "2024"),
)


@dataclass(frozen=True, slots=True)
class MilestoneAward:
    player_id: str
    player_name: str
    milestone: str
    threshold: int
    achieved_value: int
    season: str
    league: str = ""


CAREER_POINT_MILESTONES = (1_000, 5_000, 10_000, 20_000, 30_000, 40_000)
CAREER_REBOUND_MILESTONES = (500, 1_000, 5_000, 10_000, 15_000)
CAREER_ASSIST_MILESTONES = (500, 1_000, 5_000, 10_000, 15_000)


def earned_milestones(
    *, player_id: str, player_name: str, season: str, career_points: int = 0,
    career_rebounds: int = 0, career_assists: int = 0, league: str = "",
) -> tuple[MilestoneAward, ...]:
    values = {
        "career_points": (career_points, CAREER_POINT_MILESTONES),
        "career_rebounds": (career_rebounds, CAREER_REBOUND_MILESTONES),
        "career_assists": (career_assists, CAREER_ASSIST_MILESTONES),
    }
    if min(career_points, career_rebounds, career_assists) < 0:
        raise ValueError("Career totals cannot be negative")
    awards = []
    for category, (value, thresholds) in values.items():
        awards.extend(
            MilestoneAward(player_id, player_name, category, threshold, value, season, league)
            for threshold in thresholds if value >= threshold
        )
    return tuple(awards)


@dataclass(frozen=True, slots=True)
class HallOfFameProfile:
    player_id: str
    player_name: str
    career_points: int = 0
    career_rebounds: int = 0
    career_assists: int = 0
    championships: int = 0
    all_star_selections: int = 0
    mvp_awards: int = 0
    finals_mvp_awards: int = 0
    defensive_awards: int = 0
    record_holders: int = 0
    fan_approval: int = 50
    international_medals: int = 0

    def __post_init__(self) -> None:
        if not self.player_id.strip() or not self.player_name.strip():
            raise ValueError("Hall of Fame profile requires player identity")
        if min(
            self.career_points, self.career_rebounds, self.career_assists,
            self.championships, self.all_star_selections, self.mvp_awards,
            self.finals_mvp_awards, self.defensive_awards, self.record_holders,
            self.international_medals,
        ) < 0:
            raise ValueError("Hall of Fame achievements cannot be negative")
        if not 0 <= self.fan_approval <= 100:
            raise ValueError("Fan approval must be between 0 and 100")

    @property
    def legacy_score(self) -> int:
        return (
            min(self.career_points // 1000, 40)
            + min(self.career_rebounds // 500, 20)
            + min(self.career_assists // 500, 20)
            + self.championships * 8
            + self.all_star_selections * 3
            + self.mvp_awards * 12
            + self.finals_mvp_awards * 8
            + self.defensive_awards * 5
            + self.record_holders * 6
            + self.international_medals * 3
            + self.fan_approval // 10
        )

    @property
    def eligible(self) -> bool:
        # Preserve simple, transparent induction gates while also allowing a holistic
        # legacy route for players whose impact spans categories.
        direct_criteria = (
            self.championships >= 3
            or self.all_star_selections >= 8
            or (self.career_points >= 20_000 and self.mvp_awards >= 1)
        )
        return direct_criteria or self.legacy_score >= 100


@dataclass(frozen=True, slots=True)
class HallOfFameInduction:
    player_id: str
    player_name: str
    induction_year: str
    legacy_score: int
    citation: str


@dataclass(frozen=True, slots=True)
class FranchiseHistoryEvent:
    team: str
    season: str
    event_type: str
    description: str
    player_id: str = ""
    player_name: str = ""
    value: float | None = None

    def __post_init__(self) -> None:
        if not self.team.strip() or not self.season.strip() or not self.event_type.strip():
            raise ValueError("Franchise history needs a team, season, and event type")
        if not self.description.strip():
            raise ValueError("Franchise history event requires a description")
        if self.value is not None and self.value < 0:
            raise ValueError("History event value cannot be negative")


@dataclass(slots=True)
class RecordBook:
    records: dict[str, list[RecordEntry]] = field(default_factory=dict)
    hall_of_fame: set[str] = field(default_factory=set)
    milestone_awards: list[MilestoneAward] = field(default_factory=list)
    inductions: list[HallOfFameInduction] = field(default_factory=list)
    franchise_history: dict[str, list[FranchiseHistoryEvent]] = field(default_factory=dict)

    def add(self, category: str, entry: RecordEntry, *, limit: int = 10) -> None:
        if not category.strip():
            raise ValueError("Record category is required")
        if limit < 1:
            raise ValueError("Record list limit must be positive")
        entries = self.records.setdefault(category, [])
        # Keep a player's best result per season/scope; this prevents repeated game
        # submissions from duplicating the same record line.
        entries[:] = [
            old for old in entries
            if not (old.player_id == entry.player_id and old.season == entry.season and old.scope == entry.scope)
        ]
        entries.append(entry)
        entries.sort(key=lambda item: (-item.value, item.season, item.player_id))
        del entries[limit:]

    def leaders(
        self, category: str, *, limit: int = 10, scope: RecordScope | str | None = None,
        league: str | None = None,
    ) -> tuple[RecordEntry, ...]:
        if limit < 1:
            raise ValueError("Record list limit must be positive")
        entries = self.records.get(category, ())
        if scope is not None:
            scope = RecordScope(scope)
            entries = [entry for entry in entries if entry.scope is scope]
        if league is not None:
            entries = [entry for entry in entries if entry.league == league]
        return tuple(entries[:limit])

    def compare_benchmark(self, league: str, category: str, value: float) -> HistoricalBenchmark | None:
        if value < 0:
            raise ValueError("Record value cannot be negative")
        candidates = [b for b in HISTORICAL_BENCHMARKS if b.league == league and b.category == category]
        if not candidates:
            return None
        # Benchmark values represent record marks: return it only when matched or exceeded.
        benchmark = candidates[0]
        return benchmark if value >= benchmark.value else None

    def award_milestones(
        self, *, player_id: str, player_name: str, season: str,
        career_points: int = 0, career_rebounds: int = 0, career_assists: int = 0, league: str = "",
    ) -> tuple[MilestoneAward, ...]:
        newly_earned = earned_milestones(
            player_id=player_id, player_name=player_name, season=season,
            career_points=career_points, career_rebounds=career_rebounds,
            career_assists=career_assists, league=league,
        )
        existing = {(award.player_id, award.milestone, award.threshold) for award in self.milestone_awards}
        new = tuple(
            award for award in newly_earned
            if (award.player_id, award.milestone, award.threshold) not in existing
        )
        self.milestone_awards.extend(new)
        return new

    def nominate_hall_of_fame(
        self,
        player_id: str,
        *,
        career_points: int,
        championships: int,
        all_star_selections: int,
        mvp_awards: int,
        career_rebounds: int = 0,
        career_assists: int = 0,
        finals_mvp_awards: int = 0,
        defensive_awards: int = 0,
        record_holders: int = 0,
        fan_approval: int = 50,
        international_medals: int = 0,
        player_name: str | None = None,
        induction_year: str = "",
    ) -> bool:
        profile = HallOfFameProfile(
            player_id, player_name or player_id, career_points, career_rebounds, career_assists,
            championships, all_star_selections, mvp_awards, finals_mvp_awards,
            defensive_awards, record_holders, fan_approval, international_medals,
        )
        if not profile.eligible:
            return False
        self.hall_of_fame.add(player_id)
        if not any(item.player_id == player_id for item in self.inductions):
            self.inductions.append(HallOfFameInduction(
                player_id, profile.player_name, induction_year, profile.legacy_score,
                _induction_citation(profile),
            ))
        return True

    def add_franchise_event(self, event: FranchiseHistoryEvent) -> None:
        events = self.franchise_history.setdefault(event.team, [])
        if event not in events:
            events.append(event)
            events.sort(key=lambda item: (item.season, item.event_type, item.player_name))

    def franchise_timeline(self, team: str) -> tuple[FranchiseHistoryEvent, ...]:
        return tuple(self.franchise_history.get(team, ()))

    def to_dict(self) -> dict[str, Any]:
        return {
            "records": {
                category: [
                    {**asdict(entry), "scope": entry.scope.value}
                    for entry in entries
                ]
                for category, entries in self.records.items()
            },
            "hall_of_fame": sorted(self.hall_of_fame),
            "milestone_awards": [asdict(item) for item in self.milestone_awards],
            "inductions": [asdict(item) for item in self.inductions],
            "franchise_history": {
                team: [asdict(item) for item in events]
                for team, events in self.franchise_history.items()
            },
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RecordBook:
        records = {
            category: [
                RecordEntry(**{**item, "scope": RecordScope(item.get("scope", "CAREER"))})
                for item in entries
            ]
            for category, entries in data.get("records", {}).items()
        }
        return cls(
            records=records,
            hall_of_fame=set(data.get("hall_of_fame", [])),
            milestone_awards=[MilestoneAward(**item) for item in data.get("milestone_awards", [])],
            inductions=[HallOfFameInduction(**item) for item in data.get("inductions", [])],
            franchise_history={
                team: [FranchiseHistoryEvent(**item) for item in events]
                for team, events in data.get("franchise_history", {}).items()
            },
        )


def _induction_citation(profile: HallOfFameProfile) -> str:
    achievements = []
    if profile.mvp_awards:
        achievements.append(f"{profile.mvp_awards} MVP award(s)")
    if profile.championships:
        achievements.append(f"{profile.championships} championship(s)")
    if profile.all_star_selections:
        achievements.append(f"{profile.all_star_selections} All-Star selection(s)")
    if profile.career_points:
        achievements.append(f"{profile.career_points:,} career points")
    if profile.record_holders:
        achievements.append(f"{profile.record_holders} record(s)")
    return "; ".join(achievements) or f"Legacy score {profile.legacy_score}"
