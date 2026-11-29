"""Character creation archetypes, badges, caps, startup configuration, and profile synthesis."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from .models import PlayerProfile, Position, Ratings


class BadgeTier(StrEnum):
    BRONZE = "BRONZE"
    SILVER = "SILVER"
    GOLD = "GOLD"
    HALL_OF_FAME = "HALL_OF_FAME"


@dataclass(frozen=True, slots=True)
class Badge:
    id: str
    name: str
    tier: BadgeTier = BadgeTier.BRONZE


@dataclass(frozen=True, slots=True)
class Archetype:
    id: str
    name: str
    description: str
    rating_weights: dict[str, int]
    potential_caps: dict[str, int]


@dataclass(frozen=True, slots=True)
class DifficultyConfig:
    realism: int = 50
    injury_frequency: int = 50
    referee_strictness: int = 50
    progression_speed: int = 50

    def __post_init__(self) -> None:
        for name in ("realism", "injury_frequency", "referee_strictness", "progression_speed"):
            value = getattr(self, name)
            if not 0 <= value <= 100:
                raise ValueError(f"{name} must be between 0 and 100")


ARCHETYPE_LIBRARY: dict[str, Archetype] = {
    "offensive_threat": Archetype("offensive_threat", "Offensive Threat", "Balanced scoring creator with strong shot versatility.", {"inside_scoring": 3, "mid_range": 3, "three_point": 3, "ball_handle": 2}, {"inside_scoring": 92, "mid_range": 92, "three_point": 90, "ball_handle": 90}),
    "sharpshooter": Archetype("sharpshooter", "Sharpshooter", "Elite spacing threat built around shooting.", {"three_point": 5, "mid_range": 3, "free_throw": 3}, {"three_point": 96, "mid_range": 92, "free_throw": 95, "speed": 85}),
    "lockdown_defender": Archetype("lockdown_defender", "Lockdown Defender", "Disruptive on-ball defender and stopper.", {"perimeter_def": 5, "interior_def": 3, "speed": 3, "strength": 2}, {"perimeter_def": 96, "interior_def": 88, "speed": 90, "three_point": 82}),
    "playmaking_slasher": Archetype("playmaking_slasher", "Playmaking Slasher", "Pressure creator who combines passing and rim attacks.", {"ball_handle": 4, "passing": 4, "inside_scoring": 3, "speed": 2}, {"ball_handle": 94, "passing": 94, "inside_scoring": 91, "three_point": 85}),
    "glass_rim_protector": Archetype("glass_rim_protector", "Glass-Cleaning Rim Protector", "Interior defender who rebounds and protects the paint.", {"rebounding": 5, "interior_def": 5, "strength": 4, "inside_scoring": 2}, {"rebounding": 96, "interior_def": 96, "strength": 94, "three_point": 72}),
    "post_scorer": Archetype("post_scorer", "Post Scorer", "Back-to-the-basket and low-post scoring specialist.", {"inside_scoring": 5, "strength": 4, "rebounding": 3, "free_throw": 2}, {"inside_scoring": 95, "strength": 94, "rebounding": 92, "three_point": 75}),
    "stretch_playmaker": Archetype("stretch_playmaker", "Stretch Playmaker", "Versatile handler who can shoot and facilitate.", {"passing": 4, "three_point": 4, "mid_range": 3, "basketball_iq": 3}, {"passing": 94, "three_point": 92, "mid_range": 90, "basketball_iq": 96}),
}


BADGES: dict[str, Badge] = {
    "corner_specialist": Badge("corner_specialist", "Corner Specialist"),
    "clamp_defender": Badge("clamp_defender", "Clamp Defender"),
    "dimer": Badge("dimer", "Dimer"),
    "posterizer": Badge("posterizer", "Posterizer"),
    "glass_cleaner": Badge("glass_cleaner", "Glass Cleaner"),
    "backdown_punisher": Badge("backdown_punisher", "Backdown Punisher"),
    "post_feather": Badge("post_feather", "Post Feather"),
    "triple_threat": Badge("triple_threat", "Triple Threat"),
}


POSITION_ATTRIBUTES: dict[Position, dict[str, int]] = {
    Position.PG: {"ball_handle": 8, "passing": 7, "speed": 5, "three_point": 4},
    Position.SG: {"three_point": 8, "mid_range": 7, "speed": 5, "perimeter_def": 4},
    Position.SF: {"mid_range": 6, "three_point": 5, "perimeter_def": 6, "speed": 4},
    Position.PF: {"inside_scoring": 7, "rebounding": 7, "interior_def": 6, "strength": 4},
    Position.C: {"interior_def": 8, "rebounding": 8, "strength": 7, "inside_scoring": 5},
}


@dataclass(slots=True)
class CharacterCreation:
    name: str
    hometown: str
    nationality: str
    position: Position
    height_inches: int
    weight_lbs: int
    wingspan_inches: int
    primary_archetype: str
    secondary_archetype: str
    starting_badges: list[str] = field(default_factory=list)
    allocated_points: dict[str, int] = field(default_factory=dict)
    difficulty: DifficultyConfig = field(default_factory=DifficultyConfig)
    starting_tier: str = "HIGH_SCHOOL_FRESHMAN"


@dataclass(slots=True)
class CharacterCreationResult:
    player: PlayerProfile


STARTING_ATTRIBUTE_POOL = 100


def physical_caps(height_inches: int) -> dict[str, int]:
    if not 69 <= height_inches <= 87:
        raise ValueError("Height must be between 5'9\" and 7'3\"")
    short = max(0, 72 - height_inches)
    tall = max(0, height_inches - 72)
    return {
        "speed": 96,
        "ball_handle": 94 - tall,
        "three_point": 94 - tall,
        "interior_def": 78 + min(tall, 18),
        "rebounding": 80 + min(tall, 16),
        "strength": 82 + min(tall, 8),
        "inside_scoring": 82 + min(tall, 8),
        "perimeter_def": 94 - tall,
    }


def available_badges(primary_id: str, secondary_id: str) -> list[Badge]:
    ids = {primary_id, secondary_id}
    if "sharpshooter" in ids:
        eligible = ["corner_specialist", "triple_threat"]
    elif "lockdown_defender" in ids:
        eligible = ["clamp_defender", "posterizer"]
    elif "glass_rim_protector" in ids or "post_scorer" in ids:
        eligible = ["glass_cleaner", "backdown_punisher", "post_feather"]
    elif "playmaking_slasher" in ids or "stretch_playmaker" in ids:
        eligible = ["dimer", "triple_threat", "posterizer"]
    else:
        eligible = ["corner_specialist", "dimer", "posterizer", "glass_cleaner"]
    return [BADGES[badge_id] for badge_id in eligible]


def create_player(config: CharacterCreation) -> CharacterCreationResult:
    """Validate the character wizard and produce a serializable PlayerProfile."""
    if not config.name.strip():
        raise ValueError("Name cannot be empty")
    if not config.hometown.strip():
        raise ValueError("Hometown cannot be empty")
    if not config.nationality.strip():
        raise ValueError("Nationality cannot be empty")
    if not isinstance(config.position, Position):
        config.position = Position(config.position)

    if config.primary_archetype not in ARCHETYPE_LIBRARY:
        raise ValueError(f"Unknown primary archetype: {config.primary_archetype}")
    if config.secondary_archetype not in ARCHETYPE_LIBRARY:
        raise ValueError(f"Unknown secondary archetype: {config.secondary_archetype}")
    if config.primary_archetype == config.secondary_archetype:
        raise ValueError("Primary and secondary archetypes must be different")

    wingspan_modifier = config.wingspan_inches - config.height_inches
    if not -4 <= wingspan_modifier <= 8:
        raise ValueError("Wingspan must be within 4 inches shorter to 8 inches longer than height")
    if config.starting_tier not in {"HIGH_SCHOOL_FRESHMAN", "PREP_SCHOOL_TRYOUT"}:
        raise ValueError("Starting tier must be high-school freshman or prep-school tryout")

    if len(config.starting_badges) != 2 or len(set(config.starting_badges)) != 2:
        raise ValueError("Choose exactly two different starting badges")
    eligible_ids = {badge.id for badge in available_badges(config.primary_archetype, config.secondary_archetype)}
    if not set(config.starting_badges) <= eligible_ids:
        raise ValueError("One or more starting badges are not eligible for this archetype pairing")

    if sum(config.allocated_points.values()) != STARTING_ATTRIBUTE_POOL:
        raise ValueError(f"Attribute allocations must total exactly {STARTING_ATTRIBUTE_POOL} points")

    ratings = Ratings()
    for name, points in config.allocated_points.items():
        if name not in ratings.__dataclass_fields__:
            raise ValueError(f"Unknown attribute: {name}")
        if not isinstance(points, int) or isinstance(points, bool) or points < 0:
            raise ValueError(f"Allocation for {name} must be a non-negative integer")

    primary = ARCHETYPE_LIBRARY[config.primary_archetype]
    secondary = ARCHETYPE_LIBRARY[config.secondary_archetype]
    potential_caps = {name: min(100, 50 + cap // 2) for name, cap in primary.potential_caps.items()}
    for name, cap in secondary.potential_caps.items():
        potential_caps[name] = max(potential_caps.get(name, 0), min(100, 50 + cap // 2))

    physical = physical_caps(config.height_inches)
    for name, cap in physical.items():
        potential_caps[name] = min(potential_caps.get(name, 100), cap)
    if wingspan_modifier >= 4:
        for name in ("interior_def", "rebounding"):
            potential_caps[name] = min(100, potential_caps.get(name, 100) + 3)

    for name, points in config.allocated_points.items():
        base = POSITION_ATTRIBUTES[config.position].get(name, 0)
        archetype_boost = primary.rating_weights.get(name, 0) + secondary.rating_weights.get(name, 0) // 2
        value = min(potential_caps.get(name, 100), 50 + base + archetype_boost + points)
        setattr(ratings, name, value)

    player = PlayerProfile(
        name=config.name.strip(),
        age=14,
        position=config.position,
        height_inches=config.height_inches,
        weight_lbs=config.weight_lbs,
        archetype=f"{primary.name} / {secondary.name}",
        nationality=config.nationality.strip(),
        ratings=ratings,
        potential_caps=potential_caps,
        gpa=3.0,
        hometown=config.hometown.strip(),
        wingspan_inches=config.wingspan_inches,
        starting_badges=list(config.starting_badges),
        starting_tier=config.starting_tier,
        difficulty_realism=config.difficulty.realism,
        difficulty_injury_frequency=config.difficulty.injury_frequency,
        difficulty_referee_strictness=config.difficulty.referee_strictness,
        difficulty_progression_speed=config.difficulty.progression_speed,
    )
    return CharacterCreationResult(player)
