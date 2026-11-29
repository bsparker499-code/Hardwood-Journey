"""Collegiate divisions, conferences, recruiting, and eligibility systems."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class CollegeDivision(StrEnum):
    D1 = "D1"
    D2 = "D2"
    D3 = "D3"
    JUCO = "JUCO"


COLLEGE_RULES: dict[CollegeDivision, dict[str, float | int]] = {
    CollegeDivision.D1: {"games": 32, "eligibility_years": 4, "minimum_gpa": 2.3},
    CollegeDivision.D2: {"games": 28, "eligibility_years": 4, "minimum_gpa": 2.0},
    CollegeDivision.D3: {"games": 24, "eligibility_years": 4, "minimum_gpa": 2.0},
    CollegeDivision.JUCO: {"games": 20, "eligibility_years": 2, "minimum_gpa": 0.0},
}


@dataclass(frozen=True, slots=True)
class Conference:
    id: str
    name: str
    division: CollegeDivision


@dataclass(frozen=True, slots=True)
class CollegeProgram:
    id: str
    name: str
    conference: Conference
    division: CollegeDivision
    admissions_gpa: float


@dataclass(frozen=True, slots=True)
class RecruitingProfile:
    star_rating: int
    gpa: float
    draft_stock: float


@dataclass(frozen=True, slots=True)
class OfferResult:
    scholarship: bool
    walk_on: bool
    reason: str


def evaluate_recruiting_offer(
    profile: RecruitingProfile,
    program: CollegeProgram,
) -> OfferResult:
    if not 1 <= profile.star_rating <= 5:
        raise ValueError("Recruiting star rating must be between 1 and 5")
    if not 0 <= profile.gpa <= 4:
        raise ValueError("GPA must be between 0.0 and 4.0")

    rules = COLLEGE_RULES[program.division]
    minimum_gpa = float(rules["minimum_gpa"])
    if program.division is CollegeDivision.D1:
        if profile.gpa >= minimum_gpa and profile.star_rating >= 2:
            return OfferResult(True, False, "Scholarship offer")
        if profile.gpa >= program.admissions_gpa:
            return OfferResult(False, True, "Admissions-based walk-on tryout")
        return OfferResult(False, False, "No offer")

    if profile.gpa >= minimum_gpa and profile.star_rating >= 2:
        return OfferResult(True, False, "Scholarship offer")
    if profile.gpa >= program.admissions_gpa:
        return OfferResult(False, True, "Admissions-based walk-on tryout")
    return OfferResult(False, False, "No offer")


def academic_eligible(gpa: float | None) -> bool:
    return gpa is not None and gpa >= 2.0


def remaining_college_eligibility(division: CollegeDivision, seasons_played: int) -> int:
    maximum = int(COLLEGE_RULES[division]["eligibility_years"])
    return max(0, maximum - seasons_played)


@dataclass(frozen=True, slots=True)
class PortalDecision:
    action: str
    professional_tryout_probability: float


def offseason_decision(
    division: CollegeDivision,
    seasons_played: int,
    draft_probability: float,
) -> list[PortalDecision]:
    if not 0 <= draft_probability <= 100:
        raise ValueError("Draft probability must be between 0 and 100")
    decisions = [PortalDecision("TRANSFER_PORTAL", draft_probability * 0.25)]
    if remaining_college_eligibility(division, seasons_played) > 0:
        decisions.insert(0, PortalDecision("RETURN_TO_SCHOOL", draft_probability * 0.5))
    decisions.extend([
        PortalDecision("DECLARE_DRAFT", draft_probability),
        PortalDecision("SIGN_GLEAGUE", 55.0),
        PortalDecision("SIGN_OVERSEAS", 65.0),
        PortalDecision("SIGN_ABA", 75.0),
    ])
    return decisions
