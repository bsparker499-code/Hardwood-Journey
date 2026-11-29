"""Postseason bracket, championship, aging, and free-agency tests."""

import pytest

from hardwood_journey.postseason import (
    FreeAgencyOffer,
    StandingsEntry,
    progress_offseason,
    seed_playoff_teams,
    sign_free_agent,
    simulate_best_of_seven,
    simulate_playoffs,
)
from hardwood_journey.pro_leagues import ProPlayer
from hardwood_journey.roster import RosterManager


def _standings():
    return [
        StandingsEntry(f"E{i}", "East", 60 - i, i, 80 - i) for i in range(8)
    ] + [
        StandingsEntry(f"W{i}", "West", 60 - i, i, 79 - i) for i in range(8)
    ]


def test_seeding_best_of_seven_and_championship_finals_mvp():
    standings = _standings()
    seeds = seed_playoff_teams(standings)
    assert seeds["East"][0].team == "E0"
    series = simulate_best_of_seven(seeds["East"][0], seeds["East"][7], seed=10)
    assert len(series.games) in {4, 5, 6, 7}
    assert sum("E0 wins" in game for game in series.games) == 4 or series.winner.team == "E7"

    manager = RosterManager()
    roster = manager.create_team("E0")
    roster.add_player(ProPlayer("star", "Star", 28, "PG", 95, team="E0"))
    result = simulate_playoffs(standings, seed=23, rosters=manager)
    assert result.champion.seed >= 1
    assert result.finals_mvp.team == result.champion.team
    assert len(result.series) == 15


def test_offseason_progression_ages_and_is_seeded():
    player = ProPlayer("p", "Player", 19, "SG", 70)
    report = progress_offseason(player, seed=4)
    assert report.new_age == 20
    assert report.overall_change >= 0
    older = ProPlayer("v", "Veteran", 34, "C", 80)
    decline = progress_offseason(older, seed=4)
    assert decline.new_age == 35
    assert decline.overall_change <= 0
    with pytest.raises(ValueError):
        progress_offseason(player, seed=1, development=11)


def test_free_agency_selects_best_available_offer_and_updates_roster():
    manager = RosterManager()
    manager.create_team("A")
    manager.create_team("B")
    player = ProPlayer("free", "Free Agent", 25, "SF", 78)
    result = sign_free_agent(player, [
        FreeAgencyOffer("A", 1_000_000, role="BENCH"),
        FreeAgencyOffer("B", 1_200_000, role="ROTATION"),
    ], manager, minimum_salary=500_000)
    assert result.signed and result.team == "B"
    assert manager.roster("B").players["free"] is player
    assert player.salary == 1_200_000
