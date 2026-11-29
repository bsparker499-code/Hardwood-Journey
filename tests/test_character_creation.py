"""Character creation tests covering archetypes, physical bounds, badges, and persistence fields."""

import pytest

from hardwood_journey.character_creation import (
    ARCHETYPE_LIBRARY,
    STARTING_ATTRIBUTE_POOL,
    CharacterCreation,
    DifficultyConfig,
    available_badges,
    create_player,
)
from hardwood_journey.creator import create_example_player
from hardwood_journey.models import Position, PlayerProfile


def test_archetype_pair_and_badge_creation():
    config = create_example_player("Jordan")
    result = create_player(config)
    player = result.player
    assert player.name == "Jordan"
    assert player.position is Position.PG
    assert player.nationality == "United States"
    assert player.potential_caps
    assert player.starting_badges == ["dimer", "triple_threat"]
    assert player.hometown == "Chicago"
    assert player.wingspan_inches == 76


def test_attribute_pool_must_equal_100():
    config = create_example_player()
    config.allocated_points = {"speed": 50}
    with pytest.raises(ValueError, match="100"):
        create_player(config)


def test_badge_selection_must_be_eligible_and_unique():
    config = create_example_player()
    config.starting_badges = ["clamp_defender", "clamp_defender"]
    with pytest.raises(ValueError, match="exactly two different"):
        create_player(config)


def test_archetype_position_and_wingspan_bounds():
    config = create_example_player()
    config.position = Position.C
    config.wingspan_inches = 90
    with pytest.raises(ValueError, match="Wingspan"):
        create_player(config)


def test_primary_and_secondary_archetypes_must_differ():
    config = create_example_player()
    config.secondary_archetype = config.primary_archetype
    with pytest.raises(ValueError, match="must be different"):
        create_player(config)


def test_player_profile_round_trips_creation_metadata():
    config = create_example_player("Jordan")
    player = create_player(config).player
    assert player.hometown
    assert player.wingspan_inches == 76
    assert player.starting_tier == "HIGH_SCHOOL_FRESHMAN"


def test_all_archetypes_are_listed_and_can_be_selected():
    assert len(ARCHETYPE_LIBRARY) == 7
    assert STARTING_ATTRIBUTE_POOL == 100
