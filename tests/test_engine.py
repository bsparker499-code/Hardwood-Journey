from hardwood_journey.engine import simulate_game
from hardwood_journey.models import PlayerProfile, Ratings
from hardwood_journey.rules import get_ruleset


def players():
    return (
        PlayerProfile("Test Player", ratings=Ratings(three_point=70, ball_handle=75, stamina=80)),
        PlayerProfile("Opponent", ratings=Ratings(three_point=55, perimeter_def=60)),
    )


def test_game_is_reproducible_for_same_seed():
    player, opponent = players()
    first = simulate_game(player, opponent, get_ruleset("NBA"), seed=42)
    second = simulate_game(player, opponent, get_ruleset("NBA"), seed=42)
    assert first.player_score == second.player_score
    assert first.opponent_score == second.opponent_score
    assert first.player_box_score == second.player_box_score
    assert first.scenario_outcomes == second.scenario_outcomes


def test_game_has_exactly_ten_scenarios_with_expected_period_distribution():
    player, opponent = players()
    result = simulate_game(player, opponent, get_ruleset("HS"), seed=3)
    assert len(result.scenarios) == 10
    assert [sum(s.period == period for s in result.scenarios) for period in range(1, 5)] == [2, 2, 3, 3]
    result = simulate_game(player, opponent, get_ruleset("COLLEGE"), seed=3)
    assert [sum(s.period == period for s in result.scenarios) for period in range(1, 3)] == [4, 6]


def test_scenario_selector_is_invoked_for_all_scenarios_and_invalid_selection_fails():
    player, opponent = players()
    seen = []
    simulate_game(player, opponent, get_ruleset("FIBA"), seed=9, choose_scenario=lambda scenario: seen.append(scenario.id) or 0)
    assert len(seen) == 10
    try:
        simulate_game(player, opponent, get_ruleset("FIBA"), seed=9, choose_scenario=lambda _: 99)
    except ValueError as error:
        assert "invalid" in str(error)
    else:
        raise AssertionError("Expected invalid choice to raise ValueError")


def test_fatigue_is_bounded_in_success_probability():
    player, opponent = players()
    player.fatigue = 100
    result = simulate_game(player, opponent, get_ruleset("HS"), seed=5)
    assert all(0.10 <= scenario.success_probability <= 0.95 for scenario in result.scenarios)
