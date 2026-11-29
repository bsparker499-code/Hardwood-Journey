"""Phase 7 dashboard, economy, events, records, and balance tests."""

import pytest

from hardwood_journey.dashboard import (
    ActionPointPool,
    CalendarColor,
    CareerDashboard,
    DashboardTab,
    fatigue_meter,
)
from hardwood_journey.economy import BrandDeal, DealCategory, PlayerEconomy, evaluate_brand_deal
from hardwood_journey.events import (
    InjurySeverity,
    create_injury,
    postgame_press_conference,
    recover_injury,
    resolve_chemistry_event,
)
from hardwood_journey.records import RecordBook, RecordEntry
from hardwood_journey.validation import hall_of_fame_eligible, run_balance_suite


def test_dashboard_tabs_calendar_fatigue_and_action_points():
    dashboard = CareerDashboard()
    assert len(dashboard.tabs) == 6
    dashboard.navigate(DashboardTab.SCHEDULE)
    dashboard.load_schedule([
        {"date": "2026-12-03", "title": "Game", "type": "GAME"},
        {"date": "2026-12-01", "title": "Practice", "type": "PRACTICE"},
    ])
    assert dashboard.schedule[0].color is CalendarColor.PRACTICE
    assert fatigue_meter(75).label == "Exhausted"
    pool = ActionPointPool(available=3, maximum=5)
    pool.spend(2)
    assert pool.refresh() == 4
    assert pool.available == 5
    with pytest.raises(ValueError):
        pool.spend(6)


def test_endorsement_and_shoe_deal_income():
    shoe = BrandDeal("HoopCo", DealCategory.SHOE, 100_000, 2, 25_000, 10_000, 40, True)
    economy = PlayerEconomy()
    assert not economy.sign(shoe, hype=20).accepted
    assert economy.sign(shoe, hype=50).accepted
    assert economy.settle_season(1, performance_bonus_earned=True) == 135_000
    rival = BrandDeal("Rival", DealCategory.SHOE, 50_000, 1, required_hype=0)
    assert not evaluate_brand_deal(rival, 80, tuple(economy.active_deals)).accepted


def test_injury_recovery_media_and_chemistry_events():
    injury = create_injury("Ankle sprain", InjurySeverity.MINOR, recovery_days=5)
    assert recover_injury(injury, 2) == 2
    assert injury.days_remaining == 3
    press = postgame_press_conference("TEAM_FIRST", won=True)
    assert press.chemistry_delta > 0
    event = resolve_chemistry_event("PRACTICE_CONFLICT", "MEDIATE")
    assert event.chemistry_delta == 6


def test_records_and_hall_of_fame_criteria():
    book = RecordBook()
    book.add("points", RecordEntry("p1", "Jordan", 30, "2025", "A"))
    book.add("points", RecordEntry("p2", "Bird", 28, "2025", "B"))
    assert book.leaders("points")[0].player_name == "Jordan"
    assert book.nominate_hall_of_fame(
        "p1", career_points=21_000, championships=0, all_star_selections=2, mvp_awards=1
    )
    assert not hall_of_fame_eligible(
        career_points=1_000, championships=0, all_star_selections=1, mvp_awards=0
    )


def test_twenty_seeded_full_career_cycles_have_no_progression_bottleneck():
    report = run_balance_suite(cycles=20, seed=2026)
    assert len(report.cycles) == 20
    assert report.progression_bottlenecks == 0
    assert 0 <= report.draft_rate <= 1
    assert 0 <= report.hall_of_fame_rate <= 1
    assert all(cycle.final_overall >= 55 for cycle in report.cycles)
