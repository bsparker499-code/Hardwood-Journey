"""NIL, endorsement, and signature-shoe deals with eligibility and payouts."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum


class DealCategory(StrEnum):
    ENDORSEMENT = "ENDORSEMENT"
    SHOE = "SHOE"
    NIL = "NIL"


class MarketTier(StrEnum):
    LOCAL = "LOCAL"
    REGIONAL = "REGIONAL"
    NATIONAL = "NATIONAL"
    GLOBAL = "GLOBAL"


@dataclass(frozen=True, slots=True)
class BrandDeal:
    brand: str
    category: DealCategory
    annual_value: int
    years: int
    signing_bonus: int = 0
    performance_bonus: int = 0
    required_hype: int = 0
    exclusivity: bool = False
    market_tier: MarketTier = MarketTier.LOCAL
    required_all_star_selections: int = 0
    required_mvp_awards: int = 0
    signature_shoe: bool = False
    colorways: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.brand.strip():
            raise ValueError("Brand name cannot be empty")
        if min(self.annual_value, self.signing_bonus, self.performance_bonus, self.required_hype,
               self.required_all_star_selections, self.required_mvp_awards) < 0:
            raise ValueError("Deal amounts and requirements cannot be negative")
        if self.years < 1:
            raise ValueError("Deal must last at least one year")
        if self.category is DealCategory.SHOE and self.signature_shoe and self.market_tier is not MarketTier.GLOBAL:
            raise ValueError("Signature shoe deals must be global-market deals")


@dataclass(frozen=True, slots=True)
class DealEvaluation:
    accepted: bool
    reason: str


def evaluate_brand_deal(
    deal: BrandDeal,
    hype: int,
    active_deals: tuple[BrandDeal, ...] = (),
    *,
    career_stage: str = "PRO",
    all_star_selections: int = 0,
    mvp_awards: int = 0,
) -> DealEvaluation:
    if not 0 <= hype <= 100:
        raise ValueError("Hype must be between 0 and 100")
    if min(all_star_selections, mvp_awards) < 0:
        raise ValueError("Awards cannot be negative")
    stage = career_stage.upper()
    amateur = stage in {"HIGH_SCHOOL", "HIGH_SCHOOL_FRESHMAN", "COLLEGE", "D1", "D2", "D3", "JUCO"}
    if amateur and deal.category not in {DealCategory.NIL, DealCategory.ENDORSEMENT}:
        return DealEvaluation(False, "Amateur players may earn NIL or endorsement income, not salary")
    if hype < deal.required_hype:
        return DealEvaluation(False, "Hype requirement not met")
    if all_star_selections < deal.required_all_star_selections or mvp_awards < deal.required_mvp_awards:
        return DealEvaluation(False, "Performance benchmark not met")
    if any(
        existing.category == deal.category
        and (existing.exclusivity or deal.exclusivity)
        and existing.brand != deal.brand
        for existing in active_deals
    ):
        return DealEvaluation(False, "Conflicts with an active exclusive deal")
    return DealEvaluation(True, "Offer accepted")


def brand_deal_income(deal: BrandDeal, *, season: int, performance_bonus_earned: bool = False) -> int:
    if season < 1 or season > deal.years:
        return 0
    return deal.annual_value + (deal.performance_bonus if performance_bonus_earned else 0) + (
        deal.signing_bonus if season == 1 else 0
    )


@dataclass(slots=True)
class PlayerEconomy:
    cash: int = 0
    active_deals: list[BrandDeal] = field(default_factory=list)
    settled_seasons: set[int] = field(default_factory=set)

    def __post_init__(self) -> None:
        if self.cash < 0:
            raise ValueError("Cash cannot be negative")
        if any(season < 1 for season in self.settled_seasons):
            raise ValueError("Settled season numbers must be positive")

    def sign(
        self,
        deal: BrandDeal,
        hype: int,
        *,
        career_stage: str = "PRO",
        all_star_selections: int = 0,
        mvp_awards: int = 0,
    ) -> DealEvaluation:
        result = evaluate_brand_deal(
            deal, hype, tuple(self.active_deals), career_stage=career_stage,
            all_star_selections=all_star_selections, mvp_awards=mvp_awards,
        )
        if result.accepted:
            self.active_deals.append(deal)
        return result

    def settle_season(self, season: int, *, performance_bonus_earned: bool = False) -> int:
        if season < 1:
            raise ValueError("Season must be positive")
        if season in self.settled_seasons:
            raise ValueError(f"Season {season} has already been settled")
        income = sum(
            brand_deal_income(deal, season=season, performance_bonus_earned=performance_bonus_earned)
            for deal in self.active_deals
        )
        self.cash += income
        self.settled_seasons.add(season)
        return income


def signature_shoe_eligible(*, all_star_selections: int, mvp_awards: int) -> bool:
    if min(all_star_selections, mvp_awards) < 0:
        raise ValueError("Awards cannot be negative")
    return all_star_selections >= 1 or mvp_awards >= 1


def suggest_market_tier(hype: int, *, all_star_selections: int = 0, mvp_awards: int = 0) -> MarketTier:
    if not 0 <= hype <= 100 or min(all_star_selections, mvp_awards) < 0:
        raise ValueError("Invalid marketability inputs")
    if mvp_awards or all_star_selections >= 3 or hype >= 85:
        return MarketTier.GLOBAL
    if all_star_selections or hype >= 65:
        return MarketTier.NATIONAL
    if hype >= 35:
        return MarketTier.REGIONAL
    return MarketTier.LOCAL
