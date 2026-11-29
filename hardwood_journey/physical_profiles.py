"""Typed physical profile and character metadata for creation and persistence."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from .character_creation import (
    CharacterCreation,
    DifficultyConfig,
    CharacterCreationResult,
)


@dataclass(slots=True)
class PhysicalProfile:
    """Height, weight, and wingspan measurements with derived physical modifiers."""

    height_inches: int
    weight_lbs: int
    wingspan_inches: int

    def __post_init__(self) -> None:
        if not 69 <= self.height_inches <= 87:
            raise ValueError("Height must be between 5'9\" and 7'3\"")
        if not 100 <= self.weight_lbs <= 400:
            raise ValueError("Weight must be between 100 and 400 lbs")
        modifier = self.wingspan_inches - self.height_inches
        if not -4 <= modifier <= 8:
            raise ValueError("Wingspan must be within 4 inches shorter to 8 inches longer than height")

    @property
    def wingspan_modifier(self) -> int:
        return self.wingspan_inches - self.height_inches

    def attribute_modifiers(self) -> dict[str, int]:
        short = max(0, 72 - self.height_inches)
        tall = max(0, self.height_inches - 72)
        modifiers = {
            "speed": 3 + min(short, 6),
            "ball_handle": 2 + min(short, 6),
            "three_point": 1 + min(short, 5),
            "interior_def": 2 + min(tall, 10),
            "rebounding": 2 + min(tall, 12),
            "standing_reach": min(tall + max(0, self.wingspan_modifier), 16),
            "lateral_quickness": -min(tall, 8),
        }
        if self.wingspan_modifier >= 4:
            modifiers["interior_def"] += 2
            modifiers["rebounding"] += 2
        return modifiers


@dataclass(slots=True)
class CreationMetadata:
    hometown: str
    nationality: str
    wingspan_inches: int
    starting_badges: list[str]
    difficulty: DifficultyConfig
    starting_tier: str

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["difficulty"] = asdict(self.difficulty)
        return data


def validate_character_creation(config: CharacterCreation) -> CreationMetadata:
    """Validate a creation wizard configuration before constructing a player."""
    if not config.name.strip():
        raise ValueError("Name cannot be empty")
    if not config.hometown.strip():
        raise ValueError("Hometown cannot be empty")
    if not config.nationality.strip():
        raise ValueError("Nationality cannot be empty")
    if not config.allocated_points:
        raise ValueError("Attribute allocations cannot be empty")

    PhysicalProfile(
        height_inches=config.height_inches,
        weight_lbs=config.weight_lbs,
        wingspan_inches=config.wingspan_inches,
    )

    if len(config.starting_badges) != 2:
        raise ValueError("Choose exactly two starting badges")
    if len(set(config.starting_badges)) != 2:
        raise ValueError("Starting badges must be different")
    if config.starting_tier not in {"HIGH_SCHOOL_FRESHMAN", "PREP_SCHOOL_TRYOUT"}:
        raise ValueError("Starting tier must be high-school freshman or prep-school tryout")

    return CreationMetadata(
        hometown=config.hometown.strip(),
        nationality=config.nationality.strip(),
        wingspan_inches=config.wingspan_inches,
        starting_badges=list(config.starting_badges),
        difficulty=config.difficulty,
        starting_tier=config.starting_tier,
    )


def creation_metadata_to_dict(metadata: CreationMetadata) -> dict[str, Any]:
    return metadata.to_dict()
