"""Phase 3 tests for high-school rosters, academics, call-ups, and AAU."""

from hardwood_journey.high_school import (
    AauTeam,
    FiveGameCallUpTracker,
    RosterLevel,
    SchoolClassification,
    aau_tier1_invite_only,
    classify_rolling_call_up,
    enter_aau_tryout,
    evaluate_academic_eligibility,
    minutes_for_tryout,
    tryout_roster,
)


def test_tryout_places_player_on_expected_roster():
    assert tryout_roster(80) is RosterLevel.VARSITY
    assert tryout_roster(60) is RosterLevel.JV
    assert tryout_roster(40) is RosterLevel.FRESHMAN
    assert tryout_roster(70, prep=True) is RosterLevel.VARSITY


def test_five_game_call_up_tracker_updates_rolling_average():
    tracker = FiveGameCallUpTracker()
    for points in (20, 24, 26, 28, 30):
        tracker.add_game(points)
    assert tracker.rolling_ppg == 25.6
    assert classify_rolling_call_up(tracker.rolling_ppg) is RosterLevel.VARSITY


def test_only_freshman_sixth_thresholds_are_enforced():
    assert classify_rolling_call_up(25) is RosterLevel.VARSITY
    assert classify_rolling_call_up(22) is RosterLevel.VARSITY
    assert classify_rolling_call_up(17) is RosterLevel.JV
    assert classify_rolling_call_up(12, injury_replacement_available=True) == "TEMPORARY_INJURY_REPLACEMENT"
    assert classify_rolling_call_up(9) == "NONE"


def test_academic_gate_and_minute_adjustment():
    assert evaluate_academic_eligibility(2.1)
    assert not evaluate_academic_eligibility(2.0)
    assert not evaluate_academic_eligibility(None)
    assert minutes_for_tryout(90, RosterLevel.VARSITY) == 29


def test_aau_tier_entry_rules():
    assert not aau_tier1_invite_only(75, 5)
    assert aau_tier1_invite_only(80, 4)
    assert enter_aau_tryout(AauTeam("local", "Local Hawks", 3), 75, seed=1)
    try:
        enter_aau_tryout(AauTeam("shoe", "National Shoe", 1), 95)
    except ValueError:
        pass
    else:
        raise AssertionError("Tier 1 roster entry must require an invitation")
