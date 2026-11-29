"""Endorsement and footwear deals layered on top of player finances."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class DealCategory(StrEnum):
    ENDORSEMENT = "ENDORSEMENT"
    SHOE = "SHOE"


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

    def __post_init__(self) -> None:
        if not self.brand.strip():
            raise ValueError("Brand name cannot be empty")
        if min(self.annual_value, self.signing_bonus, self.performance_bonus, self.required_hype) < 0:
            raise ValueError("Deal amounts and requirements cannot be negative")
        if self.years < 1:
            raise ValueError("Deal must last at least one year")


@dataclass(frozen=True, slots=True)
class DealEvaluation:
    accepted: bool
    reason: str


def evaluate_brand_deal(deal: BrandDeal, hype: int, active_deals: tuple[BrandDeal, ...] = ()) -> DealEvaluation:
    if not 0 <= hype <= 100:
        raise ValueError("Hype must be between 0 and 100")
    if hype < deal.required_hype:
        return DealEvaluation(False, "Hype requirement not met")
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
    active_deals: list[BrandDeal] | None = None

    def __post_init__(self) -> None:
        if self.cash < 0:
            raise ValueError("Cash cannot be negative")
        if self.active_deals is None:
            self.active_deals = []

    def sign(self, deal: BrandDeal, hype: int) -> DealEvaluation:
        result = evaluate_brand_deal(deal, hype, tuple(self.active_deals or ()))
        if result.accepted:
            self.active_deals.append(deal)
        return result

    def settle_season(self, season: int, *, performance_bonus_earned: bool = False) -> int:
        income = sum(
            brand_deal_income(deal, season=season, performance_bonus_earned=performance_bonus_earned)
            for deal in self.active_deals or ()
        )
        self.cash += income
        return income
