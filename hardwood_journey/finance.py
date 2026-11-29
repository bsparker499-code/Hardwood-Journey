"""Player contracts, taxes, agent fees, and disposable-income accounting."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TaxProfile:
    federal_rate: float = 0.22
    state_rate: float = 0.05
    local_rate: float = 0.0
    agent_rate: float = 0.04
    union_dues_rate: float = 0.01

    def __post_init__(self) -> None:
        for name in ("federal_rate", "state_rate", "local_rate", "agent_rate", "union_dues_rate"):
            value = getattr(self, name)
            if not 0 <= value <= 1:
                raise ValueError(f"{name} must be between 0 and 1")
        if self.federal_rate + self.state_rate + self.local_rate > 1:
            raise ValueError("Combined tax rates cannot exceed 100%")


@dataclass(frozen=True, slots=True)
class ContractOffer:
    team: str
    annual_salary: int
    years: int
    guaranteed_years: int
    signing_bonus: int = 0
    player_option_years: int = 0
    team_option_years: int = 0
    incentives: int = 0

    def __post_init__(self) -> None:
        if self.annual_salary < 0 or self.signing_bonus < 0 or self.incentives < 0:
            raise ValueError("Contract money values cannot be negative")
        if self.years < 1 or not 0 <= self.guaranteed_years <= self.years:
            raise ValueError("Contract years or guaranteed years are invalid")
        if self.player_option_years + self.team_option_years > self.years - self.guaranteed_years:
            raise ValueError("Option years cannot exceed non-guaranteed contract years")


@dataclass(frozen=True, slots=True)
class NetIncome:
    gross_income: int
    taxes: float
    agent_fee: float
    union_dues: float
    net_income: float


def calculate_net_income(gross_income: int, tax_profile: TaxProfile = TaxProfile()) -> NetIncome:
    if gross_income < 0:
        raise ValueError("Gross income cannot be negative")
    taxes = gross_income * (tax_profile.federal_rate + tax_profile.state_rate + tax_profile.local_rate)
    agent_fee = gross_income * tax_profile.agent_rate
    union_dues = gross_income * tax_profile.union_dues_rate
    return NetIncome(
        gross_income=gross_income,
        taxes=round(taxes, 2),
        agent_fee=round(agent_fee, 2),
        union_dues=round(union_dues, 2),
        net_income=round(gross_income - taxes - agent_fee - union_dues, 2),
    )


def evaluate_contract_offer(offer: ContractOffer, *, minimum_salary: int = 0) -> bool:
    if minimum_salary < 0:
        raise ValueError("Minimum salary cannot be negative")
    return offer.annual_salary >= minimum_salary
