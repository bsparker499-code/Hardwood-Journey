"""Lightweight salary-cap trade machine for roster transactions."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TradeAsset:
    player_id: str
    salary: int
    overall: int
    years_remaining: int = 1
    no_trade_clause: bool = False

    def __post_init__(self) -> None:
        if self.salary < 0 or self.overall < 0 or self.years_remaining < 0:
            raise ValueError("Trade asset salary, rating, and contract years cannot be negative")


@dataclass(frozen=True, slots=True)
class TradeProposal:
    team_a: str
    team_b: str
    team_a_sends: tuple[TradeAsset, ...]
    team_b_sends: tuple[TradeAsset, ...]
    team_a_salary_room: int
    team_b_salary_room: int
    team_a_accepts: bool = True
    team_b_accepts: bool = True


@dataclass(frozen=True, slots=True)
class TradeEvaluation:
    accepted: bool
    reasons: tuple[str, ...]
    team_a_salary_change: int
    team_b_salary_change: int
    team_a_value_change: float
    team_b_value_change: float


def _asset_value(asset: TradeAsset) -> float:
    contract_factor = 1.0 + min(asset.years_remaining, 5) * 0.03
    return asset.overall * contract_factor


def evaluate_trade(proposal: TradeProposal, *, matching_tolerance: float = 1.10) -> TradeEvaluation:
    """Evaluate salary matching, consent/no-trade constraints, and roster-value balance.

    This is a configurable gameplay model rather than a claim to encode every CBA
    exception. Salary room allows teams to absorb salary; otherwise outgoing salary
    may not be exceeded by more than `matching_tolerance`.
    """
    if not 1.0 <= matching_tolerance <= 1.25:
        raise ValueError("matching_tolerance must be between 1.0 and 1.25")
    a_out = sum(asset.salary for asset in proposal.team_a_sends)
    b_out = sum(asset.salary for asset in proposal.team_b_sends)
    a_in = b_out
    b_in = a_out
    reasons: list[str] = []
    if not proposal.team_a or not proposal.team_b or proposal.team_a == proposal.team_b:
        reasons.append("Trade requires two different teams")
    if any(asset.no_trade_clause for asset in proposal.team_a_sends + proposal.team_b_sends):
        reasons.append("A player with a no-trade clause has not consented")
    if not proposal.team_a_accepts or not proposal.team_b_accepts:
        reasons.append("One or both teams rejected the proposal")
    if min(proposal.team_a_salary_room, proposal.team_b_salary_room) < 0:
        reasons.append("Salary room cannot be negative")
    if a_in > a_out * matching_tolerance + proposal.team_a_salary_room:
        reasons.append(f"{proposal.team_a} cannot absorb incoming salary under configured matching rules")
    if b_in > b_out * matching_tolerance + proposal.team_b_salary_room:
        reasons.append(f"{proposal.team_b} cannot absorb incoming salary under configured matching rules")

    a_value_change = sum(_asset_value(x) for x in proposal.team_b_sends) - sum(_asset_value(x) for x in proposal.team_a_sends)
    b_value_change = -a_value_change
    return TradeEvaluation(
        accepted=not reasons,
        reasons=tuple(reasons),
        team_a_salary_change=a_in - a_out,
        team_b_salary_change=b_in - b_out,
        team_a_value_change=round(a_value_change, 2),
        team_b_value_change=round(b_value_change, 2),
    )
