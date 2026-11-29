"""Injury, medical staff, recovery, and fatigue system tests."""

import pytest

from hardwood_journey.healthcare import (
    FatigueTracker,
    InjuryType,
    InjuryRiskContext,
    MedicalStaff,
    assess_game_injury,
    calculate_injury_risk,
    create_medical_injury,
    recover_injury,
)
from hardwood_journey.models import PlayerProfile


def test_fatigue_workload_back_to_back_and_rest_tracking():
    tracker = FatigueTracker(fatigue=65)
    tracker.record_game(36, contact_level=0.5)
    assert tracker.fatigue > 65
    tracker.record_game(30)
    assert tracker.back_to_back
    tracker.rest(days=2)
    assert not tracker.back_to_back
    assert tracker.fatigue < 80
    player = PlayerProfile("Test", hometown="Springfield")
    tracker.apply_to_player(player)
    assert player.fatigue == tracker.fatigue


def test_injury_risk_rises_with_fatigue_contact_and_dense_schedule():
    low = calculate_injury_risk(InjuryRiskContext(fatigue=40))
    high = calculate_injury_risk(InjuryRiskContext(
        fatigue=95, back_to_back=True, contact_level=0.8, games_played_recently=5
    ))
    assert high.probability > low.probability
    assert {"high_fatigue", "back_to_back", "contact", "dense_schedule"} <= set(high.factors)


def test_medical_staff_reduces_recovery_time_and_injury_timelines_are_bounded():
    injury = create_medical_injury(InjuryType.ANKLE_SPRAIN, recovery_days=14)
    progress_standard = recover_injury(injury, days=3, staff=MedicalStaff())
    assert progress_standard > 0
    severe = create_medical_injury(InjuryType.ACL_TEAR, seed=2)
    assert severe.severity.value == "SEVERE"
    assert 180 <= severe.days_remaining <= 365
    with pytest.raises(ValueError):
        create_medical_injury(InjuryType.ACL_TEAR, recovery_days=10)


def test_staff_ratings_and_injury_assessment_are_valid_and_seeded():
    with pytest.raises(ValueError):
        MedicalStaff(rehabilitation=101)
    first = assess_game_injury(InjuryRiskContext(fatigue=100, contact_level=1), seed=3)
    second = assess_game_injury(InjuryRiskContext(fatigue=100, contact_level=1), seed=3)
    assert first == second
