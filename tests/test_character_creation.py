from hardwood_journey.character_creation import (
    ARCHETYPE_LIBRARY,
    STARTING_ATTRIBUTE_POOL,
    CharacterCreation,
    DifficultyConfig,
    available_badges,
    create_player,
)
from hardwood_journey.creator import create_example_player
from hardwood_journey.models import Position


def test_archetype_pair_and_badge_creation():
    config = create_example_player("Jordan")
    result = create_player(config)
    player = result.player
    assert player.name == "Jordan"
    assert player.position is Position.PG
    assert player.nationality == "United States"
    assert player.potential_caps
    assert player.metadata["starting_badges"] == ["dimer", "triple_threat"]


def test_attribute_pool_must_equal_100():
    config = create_example_player()
    config.allocated_points = {"speed": 50}
    try:
        create_player(config)
    except ValueError as match:
        assert "100" in str(match)
    else:
        raise AssertionError("Expected an attribute pool validation error")


def test_badge_selection_must_be_eligible_and_unique():
    config = create_example_player()
    config.starting_badges = ["clamp_defender", "clamp_defender"]
    try:
        create_player(config)
    except ValueError as match:
        assert "exactly two different" in str(match)
    else:
        raise AssertionError("Expected badge uniqueness validation")


def test_archetype_position_and_wingspan_bounds():
    config = create_example_player()
    config.position = Position.C
    config.wingspan_inches = 90
    try:
        create_player(config)
    except ValueError as match:
        assert "Wingspan" in str(match)
    else:
        raise AssertionError("Expected wingspan validation")


def test_all_archetypes_are_listed_and_can_be_selected():
    assert len(ARCHETYPE_LIBRARY) == 7
    assert STARTING_ATTRIBUTE_POOL == 100
