"""Draft participation, trade execution, and roster depth-chart tests."""

import pytest

from hardwood_journey.draft import DraftPick
from hardwood_journey.pro_leagues import ProPlayer
from hardwood_journey.roster import RosterManager
from hardwood_journey.trades import TradeAsset, TradeProposal


def test_drafted_prospect_joins_team_and_depth_chart():
    manager = RosterManager()
    roster = manager.create_team("Comets")
    player = ProPlayer("rookie", "Rookie", 19, "PG", 80)
    pick = DraftPick(1, 1, "Comets", "rookie", True, 4)
    signing = manager.apply_draft_pick(pick, player)
    assert signing.player.team == "Comets"
    roster.set_depth_chart("PG", ["rookie"])
    assert roster.get_depth_chart("PG")[0].name == "Rookie"
    assert roster.best_lineup()["PG"].player_id == "rookie"


def test_trade_execution_transfers_players_and_updates_depth_charts():
    manager = RosterManager()
    team_a = manager.create_team("A")
    team_b = manager.create_team("B")
    a_player = ProPlayer("a", "A Player", 25, "PG", 80, salary=1_000_000, team="A")
    b_player = ProPlayer("b", "B Player", 26, "SG", 78, salary=1_000_000, team="B")
    team_a.add_player(a_player)
    team_b.add_player(b_player)
    team_a.set_depth_chart("PG", ["a"])
    team_b.set_depth_chart("SG", ["b"])
    proposal = TradeProposal(
        "A", "B", (TradeAsset("a", 1_000_000, 80),),
        (TradeAsset("b", 1_000_000, 78),), 0, 0,
    )
    result = manager.execute_trade(proposal)
    assert result.completed
    assert team_a.players["b"].team == "A"
    assert team_b.players["a"].team == "B"
    assert not team_a.depth_chart["PG"]
    assert not team_b.depth_chart["SG"]


def test_invalid_or_roster_full_trade_does_not_partially_mutate():
    manager = RosterManager()
    a = manager.create_team("A", maximum_size=1)
    b = manager.create_team("B", maximum_size=2)
    a.add_player(ProPlayer("a", "A Player", 25, "PG", 80, salary=100, team="A"))
    b.add_player(ProPlayer("b", "B Player", 25, "SG", 80, salary=100, team="B"))
    # A has room after sending one and receiving one, so this one-for-one is legal.
    legal = TradeProposal("A", "B", (TradeAsset("a", 100, 80),), (TradeAsset("b", 100, 80),), 0, 0)
    assert manager.execute_trade(legal).completed
    assert set(a.players) == {"b"}

    invalid = TradeProposal("A", "B", (TradeAsset("missing", 0, 50),), (), 1000, 1000)
    before_a, before_b = set(a.players), set(b.players)
    result = manager.execute_trade(invalid)
    assert not result.completed
    assert set(a.players) == before_a
    assert set(b.players) == before_b


def test_depth_chart_rejects_duplicate_and_unknown_players():
    roster = RosterManager().create_team("Comets")
    with pytest.raises(ValueError):
        roster.set_depth_chart("PG", ["unknown"])
    roster.add_player(ProPlayer("p", "Player", 20, "PG", 70))
    with pytest.raises(ValueError):
        roster.set_depth_chart("PG", ["p", "p"])
