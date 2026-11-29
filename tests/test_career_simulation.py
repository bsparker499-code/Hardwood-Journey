"""Automated integration tests for a multi-season career simulation."""

from hardwood_journey.character_creation import create_player
from hardwood_journey.creator import create_example_player
from hardwood_journey.career_simulation import CareerSeasonPlan, run_career_simulation
from hardwood_journey.economy import BrandDeal, DealCategory, MarketTier
from hardwood_journey.finance import ContractOffer, SalaryCapRules, TeamPayroll
from hardwood_journey.healthcare import MedicalStaff
from hardwood_journey.media import PressResponse
from hardwood_journey.records import RecordScope


def test_multi_season_simulation_integrates_career_modules():
    creation = create_example_player("Avery")
    pro_offer = ContractOffer("City Comets", 5_000_000, 2, 2)
    local_nil = BrandDeal("Hometown Sports", DealCategory.NIL, 25_000, 2, 5_000, 2_000, 0)
    shoe_deal = BrandDeal(
        "CourtStar", DealCategory.SHOE, 100_000, 2, 10_000, 20_000,
        0, True, MarketTier.GLOBAL,
    )
    plans = [
        CareerSeasonPlan(
            "2028", "Northside", "HIGH_SCHOOL", "HIGH_SCHOOL", games=8,
            brand_deals=(local_nil,), press_response=PressResponse.TEAM_FIRST,
        ),
        CareerSeasonPlan(
            "2029", "City Comets", "NBA", "PRO", games=10,
            contract_offer=pro_offer,
            salary_cap_rules=SalaryCapRules(cap=10_000_000, hard_cap=15_000_000),
            initial_payroll=TeamPayroll("City Comets", (2_000_000,)),
            brand_deals=(shoe_deal,), press_response=PressResponse.ACCOUNTABLE,
            high_profile=True, championship=True, all_star=True, mvp_award=True,
            minutes_per_game=32, contact_level=0.4,
        ),
    ]
    result = run_career_simulation(creation, plans, seed=121, medical_staff=MedicalStaff(80, 85, 90, 75))

    assert result.player.name == "Avery"
    assert result.player.age == 14  # creation remains immutable across simulation seasons
    assert len(result.seasons) == 2
    assert result.seasons[0].games_played <= 8
    assert result.seasons[1].contract_accepted
    assert result.total_gross_salary == 5_000_000
    assert result.final_cash > 0
    assert result.endorsement_income > 0
    assert result.player.media_pressure >= 0
    assert 0 <= result.player.fan_approval <= 100
    assert len(result.games) == 18
    assert result.records.leaders("points", scope=RecordScope.SINGLE_GAME)
    assert result.records.leaders("points", scope=RecordScope.SINGLE_SEASON)
    assert result.records.franchise_timeline("City Comets")
    assert result.records.award_milestones(
        player_id=result.player.id, player_name=result.player.name, season="2030",
        career_points=sum(season.points for season in result.seasons),
    ) == ()


def test_same_seed_produces_same_career_outputs():
    plan = [CareerSeasonPlan("2028", "Northside", "HIGH_SCHOOL", "HIGH_SCHOOL", games=5)]
    first = run_career_simulation(create_example_player("Jordan"), plan, seed=55)
    second = run_career_simulation(create_example_player("Jordan"), plan, seed=55)
    assert [(g.points, g.rebounds, g.assists) for g in first.games] == [
        (g.points, g.rebounds, g.assists) for g in second.games
    ]
