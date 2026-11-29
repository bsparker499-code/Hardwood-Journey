"""Phase 5 tests: pro leagues, draft, trade evaluation, and finances."""

import pytest

from hardwood_journey.draft import CombineResults, draft_eligible, run_draft
from hardwood_journey.finance import ContractOffer, TaxProfile, calculate_net_income, evaluate_contract_offer
from hardwood_journey.pro_leagues import (
    ContractType,
    GLEAGUE_TEAMS,
    NBA_TEAMS,
    PlayerPerformance,
    ProPlayer,
    qualifies_for_standard_callup,
    qualifies_for_two_way,
)
from hardwood_journey.trades import TradeAsset, TradeProposal, evaluate_trade


def test_league_rosters_and_direct_high_school_draft_gate():
    assert len(NBA_TEAMS) == 30
    assert len(GLEAGUE_TEAMS) == 31
    assert not draft_eligible(ProPlayer("hs", "HS Player", 18, "PG", 80, years_removed_from_high_school=0))
    assert draft_eligible(ProPlayer("pro", "Eligible", 19, "SG", 80, years_removed_from_high_school=1))


def test_two_way_and_standard_callup_thresholds():
    assert qualifies_for_two_way(PlayerPerformance(points_per_game=20))
    assert qualifies_for_two_way(PlayerPerformance(points_per_game=15, rebounds_per_game=10))
    assert not qualifies_for_two_way(PlayerPerformance(points_per_game=14, rebounds_per_game=10))
    two_way = PlayerPerformance(nba_games_played=6, nba_points_per_game=10)
    assert qualifies_for_standard_callup(two_way, ContractType.TWO_WAY)
    ten_day = PlayerPerformance(nba_games_played=5, nba_rebounds_per_game=7)
    assert qualifies_for_standard_callup(ten_day, ContractType.TEN_DAY)


def test_draft_runs_two_rounds_and_first_round_guarantees():
    prospects = [
        ProPlayer(str(i), f"Prospect {i}", 19, "PG", 95 - i, years_removed_from_high_school=1)
        for i in range(60)
    ]
    picks = run_draft(prospects, {"0": CombineResults(90, 90, 90, 90, 90)})
    assert len(picks) == 60
    assert picks[0].overall_pick == 1
    assert picks[0].guaranteed
    assert not picks[30].guaranteed
    assert picks[30].round == 2


def test_trades_enforce_salary_room_and_consent():
    star = TradeAsset("star", 30_000_000, 90, no_trade_clause=True)
    role = TradeAsset("role", 8_000_000, 75)
    proposal = TradeProposal("A", "B", (star,), (role,), 0, 0)
    result = evaluate_trade(proposal)
    assert not result.accepted
    assert any("no-trade" in reason for reason in result.reasons)

    salary_matched = TradeProposal("A", "B", (role,), (TradeAsset("other", 8_000_000, 74),), 0, 0)
    assert evaluate_trade(salary_matched).accepted


def test_finance_net_income_and_contract_validation():
    net = calculate_net_income(1_000_000, TaxProfile(0.20, 0.05, 0.0, 0.04, 0.01))
    assert net.net_income == 700_000
    offer = ContractOffer("Team", 2_000_000, 2, 1, player_option_years=1)
    assert evaluate_contract_offer(offer, minimum_salary=1_000_000)
    with pytest.raises(ValueError):
        ContractOffer("Team", 1, 2, 2, player_option_years=1)
