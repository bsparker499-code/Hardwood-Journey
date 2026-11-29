"""Contract, salary-cap, NIL, and endorsement-system tests."""

import pytest

from hardwood_journey.economy import (
    BrandDeal, DealCategory, MarketTier, PlayerEconomy,
    signature_shoe_eligible, suggest_market_tier,
)
from hardwood_journey.finance import (
    CapException, ContractKind, ContractOffer, SalaryCapRules, TeamPayroll,
    evaluate_team_signing, negotiate_contract,
)


def test_contract_structures_and_player_options():
    offer = ContractOffer(
        "Harbor City", 12_000_000, 4, 2, signing_bonus=1_000_000,
        player_option_years=1, contract_kind=ContractKind.STANDARD,
        no_trade_clause=True, buyout_amount=500_000,
    )
    assert offer.guaranteed_value == 25_000_000
    assert offer.total_nominal_value == 49_000_000
    with pytest.raises(ValueError, match="Option years"):
        ContractOffer("Harbor City", 1, 3, 2, team_option_years=2)


def test_salary_cap_space_exceptions_and_hard_cap():
    payroll = TeamPayroll("Harbor City", salaries=(90_000_000,))
    rules = SalaryCapRules(cap=100_000_000, mid_level_exception=12_000_000, hard_cap=115_000_000)
    under_cap = ContractOffer("Harbor City", 8_000_000, 2, 2)
    assert evaluate_team_signing(under_cap, payroll, rules).allowed
    exception_offer = ContractOffer(
        "Harbor City", 12_000_000, 1, 1, cap_exception=CapException.MID_LEVEL
    )
    assert evaluate_team_signing(exception_offer, payroll, rules).allowed
    too_large = ContractOffer("Harbor City", 30_000_000, 1, 1, cap_exception=CapException.MID_LEVEL)
    assert not evaluate_team_signing(too_large, payroll, rules).allowed
    hard_cap_offer = ContractOffer(
        "Harbor City", 30_000_000, 1, 1, cap_exception=CapException.BIRD
    )
    assert not evaluate_team_signing(hard_cap_offer, payroll, rules).allowed


def test_negotiation_returns_counteroffer_or_accepts_fair_value():
    offer = ContractOffer("Harbor City", 1_000_000, 2, 1)
    result = negotiate_contract(offer, player_value=5_000_000, agent_leverage=40)
    assert not result.accepted
    assert result.counteroffer is not None
    assert result.counteroffer.annual_salary > offer.annual_salary
    accepted = negotiate_contract(
        ContractOffer("Harbor City", 5_000_000, 2, 2), player_value=5_000_000
    )
    assert accepted.accepted


def test_brand_deal_stage_awards_exclusivity_and_income():
    nil = BrandDeal("Local Auto", DealCategory.NIL, 20_000, 1, required_hype=20)
    economy = PlayerEconomy()
    assert economy.sign(nil, 30, career_stage="COLLEGE").accepted
    assert economy.settle_season(1) == 20_000
    with pytest.raises(ValueError, match="already been settled"):
        economy.settle_season(1)

    exclusive = BrandDeal("ShoeCo", DealCategory.SHOE, 200_000, 3, required_hype=60, exclusivity=True)
    assert economy.sign(exclusive, 80, career_stage="PRO").accepted
    rival = BrandDeal("Other Shoe", DealCategory.SHOE, 100_000, 1)
    assert not economy.sign(rival, 80, career_stage="PRO").accepted


def test_signature_shoe_and_market_tier_benchmarks():
    assert not signature_shoe_eligible(all_star_selections=0, mvp_awards=0)
    assert signature_shoe_eligible(all_star_selections=1, mvp_awards=0)
    assert suggest_market_tier(20) is MarketTier.LOCAL
    assert suggest_market_tier(70) is MarketTier.NATIONAL
    assert suggest_market_tier(30, mvp_awards=1) is MarketTier.GLOBAL
