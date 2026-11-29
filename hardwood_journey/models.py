"""Serializable core player, stat, game, and state schemas."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import StrEnum
from typing import Any
from uuid import uuid4


class Position(StrEnum):
    PG = "PG"
    SG = "SG"
    SF = "SF"
    PF = "PF'
    C = "C"


class ScenarioCategory(StrEnum):
    OFFENSE = "OFFENSE"
    DEFENSE = "DEFENSE"
    HUSTLE = "HUSTLE"
    IQ = "IQ"
    CHEMISTRY = "CHEMISTRY"


@dataclass(slots=True)
class Ratings:
    inside_scoring: int = 50
    mid_range: int = 50
    three_point: int = 50
    free_throw: int = 50
    ball_handle: int = 50
    passing: int = 50
    perimeter_def: int = 50
    interior_def: int = 50
    rebounding: int = 50
    speed: int = 50
    strength: int = 50
    stamina: int = 50
    basketball_iq: int = 50

    def __post_init__(self) -> None:
        for name, value in asdict(self).items():
            if not isinstance(value, int) or isinstance(value, bool) or not 0 <= value <= 100:
                raise ValueError(f"{name} must be an integer from 0 to 100")


@dataclass(slots=True)
class SeasonStats:
    season: str
    games_played: int = 0
    points: int = 0
    rebounds: int = 0
    assists: int = 0
    wins: int = 0


@dataclass(slots=True)
class PlayerProfile:
    name: str
    age: int = 14
    position: Position = Position.PG
    height_inches: int = 72
    weight_lbs: int = 180
    wingspan_inches: int = 72
    hometown: str = "Unknown"
    archetype: str = "Playmaking Slasher"
    nationality: str = "United States"
    starting_badges: list[str] = field(default_factory=list)
    starting_tier: str = "HIGH_SCHOOL_FRESHMAN"
    difficulty_realism: int = 50
    difficulty_injury_frequency: int = 50
    difficulty_referee_strictness: int = 50
    difficulty_progression_speed: int = 50
    ratings: Ratings = field(default_factory=Ratings)
    potential_caps: dict[str, int] = field(default_factory=dict)
    fatigue: int = 0
    morale: int = 50
    coach_trust: int = 50
    hype: int = 0
    fan_approval: int = 50
    media_pressure: int = 0
    gpa: float | None = 3.0
    career_stats: list[SeasonStats] = field(default_factory=list)
    id: str = field(default_factory=lambda: str(uuid4()))

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("Player name cannot be empty")
        if not 14 <= self.age <= 60:
            raise ValueError("Age must be between 14 and 60")
        if not 69 <= self.height_inches <= 87:
            raise ValueError("Height must be between 5'9\" and 7'3\"")
        if not 100 <= self.weight_lbs <= 400:
            raise ValueError("Weight must be between 100 and 400 lbs")
        modifier = self.wingspan_inches - self.height_inches
        if not -4 <= modifier <= 8:
            raise ValueError("Wingspan must be within 4 inches shorter to 8 inches longer than height")
        if not self.hometown.strip():
            raise ValueError("Hometown cannot be empty")
        for name in ("fatigue", "morale", "coach_trust", "hype", "fan_approval", "media_pressure"):
            value = getattr(self, name)
            if not 0 <= value <= 100:
                raise ValueError(f"{name} must be between 0 and 100")
        for name in (
            "difficulty_realism", "difficulty_injury_frequency", "difficulty_referee_strictness",
            "difficulty_progression_speed",
        ):
            value = getattr(self, name)
            if not 0 <= value <= 100:
                raise ValueError(f"{name} must be between 0 and 100")
        if self.gpa is not None and not 0.0 <= self.gpa <= 4.0:
            raise ValueError("GPA must be between 0.0 and 4.0")
        if not isinstance(self.position, Position):
            self.position = Position(self.position)


@dataclass(slots=True)
class StatDelta:
    points: int = 0
    rebounds: int = 0
    assists: int = 0
    steals: int = 0
    blocks: int = 0


@dataclass(slots=True)
class ScenarioChoice:
    label: str
    primary_attr: str
    base_difficulty: float = 50.0
    points_on_success: int = 2
    points_on_failure: int = 0
    turnover_on_failure: bool = False


@dataclass(slots=True)
class GameScenario:
    id: str
    period: int
    clock_display: str
    category: ScenarioCategory
    prompt_text: str
    choices: list[ScenarioChoice]
    success_probability: float


@dataclass(slots=True)
class BoxScore:
    points: int = 0
    rebounds: int = 0
    assists: int = 0
    steals: int = 0
    blocks: int = 0
    turnovers: int = 0
    fouls: int = 0
    field_goals_made: int = 0
    field_goals_attempted: int = 0
    threes_made: int = 0
    threes_attempted: int = 0
    free_throws_made: int = 0
    free_throws_attempted: int = 0


@dataclass(slots=True)
class GameResult:
    player_score: int
    opponent_score: int
    player_box_score: BoxScore
    opponent_box_score: BoxScore
    scenarios: list[GameScenario]
    scenario_outcomes: list[bool]
    seed: int
    ruleset_id: str

    @property
    def player_won(self) -> bool:
        return self.player_score > self.opponent_score


@dataclass(slots=True)
class GameState:
    player: PlayerProfile
    career_stage: str = "HIGH_SCHOOL"
    league_context: dict[str, Any] = field(default_factory=dict)
    season_schedule: list[dict[str, Any]] = field(default_factory=list)
    narrative_flags: list[str] = field(default_factory=list)
    version: int = 3

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> GameState:
        player_data = dict(data["player"])
        player_data["position"] = Position(player_data.get("position", "PG"))
        player_data["ratings"] = Ratings(**player_data.get("ratings", {}))
        player_data["career_stats"] = [SeasonStats(**item) for item in player_data.get("career_stats", [])]
        legacy_height = player_data.get("height_inches", 72)
        player_data.setdefault("wingspan_inches", legacy_height)
        player_data.setdefault("hometown", "Unknown")
        player_data.setdefault("starting_badges", [])
        player_data.setdefault("starting_tier", "HIGH_SCHOOL_FRESHMAN")
        player_data.setdefault("fan_approval", 50)
        player_data.setdefault("media_pressure", 0)
        return cls(
            player=PlayerProfile(**player_data),
            career_stage=data.get("career_stage", "HIGH_SCHOOL"),
            league_context=data.get("league_context", {}),
            season_schedule=data.get("season_schedule", []),
            narrative_flags=data.get("narrative_flags", []),
            version=data.get("version", 3),
        )
