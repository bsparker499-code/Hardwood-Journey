from hardwood_journey.college import (
    COLLEGE_RULES,
    CollegeDivision,
    CollegeProgram,
    Conference,
    RecruitingProfile,
    academic_eligible,
    evaluate_recruiting_offer,
    offseason_decision,
    remaining_college_eligibility,
)
from hardwood_journey.postseason import create_march_madness_bracket, seeded_matchups


def test_college_schedules_and_eligibility():
    assert COLLEGE_RULES[CollegeDivision.D1]["games"] == 32
    assert COLLEGE_RULES[CollegeDivision.JUCO]["games"] == 20
    assert remaining_college_eligibility(CollegeDivision.JUCO, 2) == 0
    assert remaining_college_eligibility(CollegeDivision.D1, 1) == 3


def test_d1_scholarship_and_walk_on_gates():
    conference = Conference("acc", "Test Conference", CollegeDivision.D1)
    elite = CollegeProgram("elite", "Elite University", conference, CollegeDivision.D1, 3.6)
    profile = RecruitingProfile(star_rating=4, gpa=3.0)
    assert not evaluate_recruiting_offer(profile, elite).scholarship
    assert evaluate_recruiting_offer(profile, elite).walk_on
    assert evaluate_recruiting_offer(RecruitingProfile(4, 3.7), elite).scholarship


def test_juco_has_no_gpa_floor():
    conference = Conference("juco", "Test JuCo", CollegeDivision.JUCO)
    juco = CollegeProgram("juco", "City JuCo", conference, CollegeDivision.JUCO, 2.0)
    assert evaluate_recruiting_offer(RecruitingProfile(3, 1.5), juco).scholarship


def test_academic_and_offseason_options():
    assert academic_eligible(2.0)
    assert not academic_eligible(1.9)
    decisions = offseason_decision(CollegeDivision.D1, 2, 35.0)
    assert "RETURN_TO_SCHOOL" in {decision.action for decision in decisions}
    assert "DECLARE_DRAFT" in {decision.action for decision in decisions}


def test_64_team_bracket():
    teams = [f"team-{number}" for number in range(64)]
    bracket = create_march_madness_bracket(teams)
    assert len(bracket.team_ids) == 64
    assert bracket.automatic_bids == 10
    matchups = seeded_matchups(teams)
    assert len(matchups) == 32
    assert matchups[0] == ("team-0", "team-63")
