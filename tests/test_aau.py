"""Tests for Phase 3 bracket helpers and tournament structures."""

from hardwood_journey.high_school import (
    CLASSIFICATION_SCHEDULES,
    AauTeam,
    SchoolClassification,
    advance_double_elimination_double_elimination,
    pool_tournament_games,
)


def test_regular_season_lengths_by_classification():
    assert CLASSIFICATION_SCHEDULES[SchoolClassification.A1] == 15
    assert CLASSIFICATION_SCHEDULES[SchoolClassification.A6] == 25
    assert CLASSIFICATION_SCHEDULES[SchoolClassification.PREP] == 30


def test_true_double_elimination_reset():
    assert advance_double_elimination_double_elimination("A", "B", winner_bracket_has_lost=False) == "A"
    assert advance_double_elimination_double_elimination("A", "B", winner_bracket_has_lost=True) == "B"


def test_pool_tournament_factory():
    tournament = pool_tournament_games(8, 4)
    assert tournament.team_count == 8
    assert tournament.guaranteed_games == 4
