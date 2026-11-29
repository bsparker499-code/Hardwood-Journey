from hardwood_journey.models import PlayerProfile, Ratings
from hardwood_journey.rules import get_ruleset


def test_ruleset_periods_and_game_lengths():
    assert get_ruleset("HS").game_minutes == 32
    assert get_ruleset("NBA").game_minutes == 48
    assert get_ruleset("FIBA").game_minutes == 40
    assert get_ruleset("COLLEGE").shot_clock_seconds == 30


def test_player_profile_validation():
    try:
        PlayerProfile("", age=14)
    except ValueError as error:
        assert "name" in str(error).lower()
    else:
        raise AssertionError("Expected empty name validation")

    try:
        Ratings(three_point=101)
    except ValueError as error:
        assert "three_point" in str(error)
    else:
        raise AssertionError("Expected rating validation")
