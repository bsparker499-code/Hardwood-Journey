"""Player contracts, salary-cap accounting, negotiation, taxes, and net income."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class ContractKind(StrEnum):
    ROOKIE_SCALE = "ROOKIE_SCALE"
    VETERAN_MINIMUM = "VETERAN_MINIMUM"
    MID_LEVEL_EXCEPTION = "MID_LEVEL_EXCEPTION"
    STANDARD = "STANDARD"
    TWO_WAY = "TWO_WAY"
    OVERSEAS = "OVERSEAS"
    ABA = "ABA"


class CapException(StrEnum):
    NONE = "NONE"
    MID_LEVEL = "MID_LEVEL"
    BI_ANNUAL = "BI_ANNUAL"
    BIRD = "BIRD"
    ROOKIE_SCALE = "ROOKIE_SCALE"
    MINIMUM = "MINIMUM"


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
    contract_kind: ContractKind = ContractKind.STANDARD
    no_trade_clause: bool = False
    buyout_amount: int = 0
    cap_exception: CapException = CapException.NONE

    def __post_init__(self) -> None:
        if not self.team.strip():
            raise ValueError("Contract team cannot be empty")
        if min(self.annual_salary, self.signing_bonus, self.incentives, self.buyout_amount) < 0:
            raise ValueError("Contract money values cannot be negative")
        if self.years < 1 or not 0 <= self.guaranteed_years <= self.years:
            raise ValueError("Contract years or guaranteed years are invalid")
        if self.player_option_years < 0 or self.team_option_years < 0:
            raise ValueError("Option years cannot be negative")
        if self.player_option_years + self.team_option_years > self.years - self.guaranteed_years:
            raise ValueError("Option years cannot exceed non-guaranteed contract years")

    @property
    def guaranteed_value(self) -> int:
        return self.annual_salary * self.guaranteed_years + self.signing_bonus

    @property
    def total_nominal_value(self) -> int:
        return self.annual_salary * self.years + self.signing_bonus + self.incentives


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


@dataclass(frozen=True, slots=True)
class SalaryCapRules:
    cap: int
    floor: int = 0
    luxury_tax_threshold: int | None = None
    mid_level_exception: int = 0
    bi_annual_exception: int = 0
    minimum_contract: int = 0
    hard_cap: int | None = None

    def __post_init__(self) -> None:
        values = (self.cap, self.floor, self.mid_level_exception, self.bi_annual_exception, self.minimum_contract)
        if any(value < 0 for value in values):
            raise ValueError("Salary-cap amounts cannot be negative")
        if self.floor > self.cap:
            raise ValueError("Salary floor cannot exceed the salary cap")
        if self.luxury_tax_threshold is not None and self.luxury_tax_threshold < 0:
            raise ValueError("Luxury tax threshold cannot be negative")
        if self.hard_cap is not None and self.hard_cap < self.cap:
            raise ValueError("Hard cap cannot be below the salary cap")


@dataclass(frozen=True, slots=True)
class TeamPayroll:
    team: str
    salaries: tuple[int, ...] = ()
    exception_spent: tuple[tuple[CapException, int], ...] = ()

    def __post_init__(self) -> None:
        if not self.team.strip() or any(value < 0 for value in self.salaries):
            raise ValueError("Team payroll requires a team name and non-negative salaries")
        if any(value < 0 for _, value in self.exception_spent):
            raise ValueError("Exception spending cannot be negative")

    @property
    def total_salary(self) -> int:
        return sum(self.salaries)


@dataclass(frozen=True, slots=True)
class CapEvaluation:
    allowed: bool
    reason: str
    payroll_after_signing: int
    cap_space: int


def evaluate_team_signing(
    offer: ContractOffer,
    payroll: TeamPayroll,
    rules: SalaryCapRules,
) -> CapEvaluation:
    """Check signing legality against cap room or a configured exception allowance."""
    if offer.team != payroll.team:
        return CapEvaluation(False, "Offer team does not match payroll", payroll.total_salary, rules.cap - payroll.total_salary)
    after = payroll.total_salary + offer.annual_salary
    space = rules.cap - payroll.total_salary
    if rules.hard_cap is not None and after > rules.hard_cap:
        return CapEvaluation(False, "Signing would exceed the hard cap", after, space)
    if after <= rules.cap:
        return CapEvaluation(True, "Signing fits under the salary cap", after, space)

    allowance = {
        CapException.NONE: 0,
        CapException.MID_LEVEL: rules.mid_level_exception,
        CapException.BI_ANNUAL: rules.bi_annual_exception,
        CapException.BIRD: max(0, offer.annual_salary),
        CapException.ROOKIE_SCALE: max(0, offer.annual_salary),
        CapException.MINIMUM: rules.minimum_contract,
    }[offer.cap_exception]
    spent = dict(payroll.exception_spent).get(offer.cap_exception, 0)
    requested = offer.annual_salary
    if offer.cap_exception in {CapException.BIRD, CapException.ROOKIE_SCALE}:
        # These exceptions permit the team to exceed the cap, not to exceed the hard cap.
        allowed = allowance >= requested
    else:
        allowed = allowance - spent >= requested
    if allowed:
        return CapEvaluation(True, f"Signing uses {offer.cap_exception.value} exception", after, space)
    return CapEvaluation(False, "Insufficient salary-cap room or exception allowance", after, space)


@dataclass(frozen=True, slots=True)
class NegotiationResult:
    accepted: bool
    counteroffer: ContractOffer | None
    reason: str


def negotiate_contract(
    offer: ContractOffer,
    *,
    player_value: int,
    agent_leverage: int = 0,
    minimum_salary: int = 0,
    accept_below_market_percent: float = 0.90,
) -> NegotiationResult:
    """Deterministically accept a fair offer or return a one-step counteroffer."""
    if min(player_value, agent_leverage, minimum_salary) < 0:
        raise ValueError("Negotiation inputs cannot be negative")
    if not 0 <= agent_leverage <= 100:
        raise ValueError("Agent leverage must be between 0 and 100")
    if not 0 < accept_below_market_percent <= 1:
        raise ValueError("Market acceptance threshold must be in (0, 1]")
    if offer.annual_salary < minimum_salary:
        return NegotiationResult(False, None, "Offer is below the league minimum")

    target = max(minimum_salary, round(player_value * (1 - agent_leverage * 0.0015)))
    threshold = round(target * accept_below_market_percent)
    if offer.annual_salary >= threshold:
        return NegotiationResult(True, offer, "Offer accepted")

    counter_salary = max(offer.annual_salary + 1, target)
    counter = ContractOffer(
        team=offer.team,
        annual_salary=counter_salary,
        years=offer.years,
        guaranteed_years=offer.guaranteed_years,
        signing_bonus=offer.signing_bonus,
        player_option_years=offer.player_option_years,
        team_option_years=offer.team_option_years,
        incentives=offer.incentives,
        contract_kind=offer.contract_kind,
        no_trade_clause=offer.no_trade_clause,
        buyout_amount=offer.buyout_amount,
        cap_exception=offer.cap_exception,
    )
    return NegotiationResult(False, counter, "Counteroffer requested")


def evaluate_contract_offer(offer: ContractOffer, *, minimum_salary: int = 0) -> bool:
    if minimum_salary < 0:
        raise ValueError("Minimum salary cannot be negative")
    return offer.annual_salary >= minimum_salary
