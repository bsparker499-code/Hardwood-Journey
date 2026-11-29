"""Interactive and scripted character creator helpers."""

from __future__ import annotations

from .character_creation import (
    ARCHETYPE_LIBRARY,
    CharacterCreation,
    DifficultyConfig,
    available_badges,
    create_player,
)
from .models import Position


def create_example_player(name: str = "Alex Parker") -> CharacterCreation:
    return CharacterCreation(
        name=name,
        hometown="Chicago, Illinois",
        nationality="United States",
        position=Position.PG,
        height_inches=74,
        weight_lbs=180,
        wingspan_inches=76,
        primary_archetype="playmaking_slasher",
        secondary_archetype="stretch_playmaker",
        starting_badges=["dimer", "triple_threat"],
        allocated_points={
            "three_point": 20,
            "ball_handle": 25,
            "passing": 20,
            "speed": 15,
            "stamina": 10,
            "basketball_iq": 10,
        },
        difficulty=DifficultyConfig(realism=60, injury_frequency=45, referee_strictness=50, progression_speed=55),
        starting_tier="HIGH_SCHOOL_FRESHMAN",
    )


def print_character_creation_summary(config: CharacterCreation) -> None:
    print("Archetypes:")
    for archetype_id in (config.primary_archetype, config.secondary_archetype):
        archetype = ARCHETYPE_LIBRARY[archetype_id]
        print(f"- {archetype.name}: {archetype.description}")
    print("Eligible badges:")
    for badge in available_badges(config.primary_archetype, config.secondary_archetype):
        print(f"- {badge.name}")
