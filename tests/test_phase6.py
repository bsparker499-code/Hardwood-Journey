from hardwood_journey.coaching import (
    CoachingLegacy,
    CoachingSkills,
    carousel_offer,
    evaluate_job_security,
    initial_coaching_offer,
    upgrade_coaching_skill,
)
from hardwood_journey.international import (
    OLYMPICS_FORMAT,
    WORLD_CUP_FORMAT,
    NationalTeamProfile,
    calculate_tournament_years,
    evaluate_tryout,
)


def test_tournament_cycle_and_formats():
    assert calculate_tournament_years(2027) == (2027, 2028)
    assert WORLD_CUP_FORMAT.team_count == 32
    assert WORLD_CUP_FORMAT.group_count == 8
    assert OLYMPICS_FORMAT.team_count == 12
    assert OLYMPICS_FORMAT.group_count == 3


def test_national_team_tryout():
    profile = NationalTeamProfile("USA", 90, 24, 18)
    result = evaluate_tryout(profile, 80)
    assert result.invited
    assert result.made_roster
    assert result.roster_spots == 12


def test_coaching_entry_and_carousel():
    elite = initial_coaching_offer(CoachingLegacy(90, 4, True))
    assert elite.role == "HEAD_COACH"
    assert elite.tier == "NBA"
    assert evaluate_job_security(0.60, True) == "SECURE"
    assert evaluate_job_security(0.40, False) == "HOT_SEAT"
    offer = carousel_offer("HOT_SEAT", 55)
    assert offer.role in {"HEAD_COACH", "ASSISTANT_COACH"}


def test_coaching_skill_upgrade():
    skills = CoachingSkills()
    upgraded = upgrade_coaching_skill(skills, "defense", 15)
    assert upgraded.defense == 65
    assert skills.defense == 50
