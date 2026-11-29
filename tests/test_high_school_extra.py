from hardwood_journey.high_school import HighSchool, SchoolClassification
from hardwood_journey.high_school_extra import (
    SummerChoice,
    enter_prep_tryout,
    offseason_summer_choice,
    transfer_to_school,
)


def test_prep_tryout_and_fallback():
    prep = HighSchool("prep", "Elite Prep", SchoolClassification.PREP, True, False)
    result = enter_prep_tryout(prep, 75)
    assert result.accepted
    cut = enter_prep_tryout(prep, 40)
    assert not cut.accepted


def test_invite_only_prep_tryout():
    prep = HighSchool("prep", "National Prep", SchoolClassification.PREP, True, True)
    try:
        enter_prep_tryout(prep, 99)
    except ValueError:
        pass
    else:
        raise AssertionError("Invite-only prep schools must reject open tryouts")


def test_offseason_transfer():
    local = HighSchool("six", "Central 6A", SchoolClassification.A6)
    result = transfer_to_school(local, 80)
    assert result.accepted
    assert result.school is local


def test_summer_training_choice():
    solo = offseason_summer_choice(SummerChoice.SKIP_AAU_TRAIN)
    aau = offseason_summer_choice(SummerChoice.JOIN_AAU)
    assert solo["attribute_xp_multiplier"] > aau["attribute_xp_multiplier"]
    assert solo["scout_exposure"] == 0
    assert aau["scout_exposure"] == 1
