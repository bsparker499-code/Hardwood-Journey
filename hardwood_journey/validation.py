"""Deterministic Phase 7 career-cycle smoke suite and balance diagnostics."""

from __future__ import annotations

import random
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CareerCycleResult:
    seed: int
    seasons: int
    final_overall: int
    draft_eligible: bool
    drafted: bool
    draft_pick: int | None
    hall_of_fame: bool


@dataclass(frozen=True, slots=True)
class BalanceReport:
    cycles: tuple[CareerCycleResult, ...]
    mean_final_overall: float
    draft_rate: float
    hall_of_fame_rate: float
    progression_bottlenecks: int


def hall_of_fame_eligible(
    *, career_points: int, championships: int, all_star_selections: int, mvp_awards: int
) -> bool:
    if min(career_points, championships, all_star_selections, mvp_awards) < 0:
        raise ValueError("Career achievements cannot be negative")
    return (
        championships >= 3
        or all_star_selections >= 8
        or (career_points >= 20_000 and mvp_awards >= 1)
    )


def run_career_cycle(seed: int) -> CareerCycleResult:
    """Run one compact, seeded HS-to-retirement progression cycle for balance tests."""
    rng = random.Random(seed)
    overall = rng.randint(45, 68)
    seasons = 0
    stagnant_seasons = 0
    for age in range(14, 23):
        seasons += 1
        development = max(0, round((80 - overall) * 0.09 + rng.uniform(-1.5, 2.5)))
        updated = min(96, overall + development)
        stagnant_seasons = stagnant_seasons + 1 if updated == overall else 0
        overall = updated
        if age >= 19 and overall >= 60:
            break
    eligible = seasons >= 1
    draft_probability = max(0.02, min(0.92, (overall - 45) / 55))
    drafted = eligible and rng.random() < draft_probability
    pick = max(1, min(60, round((100 - overall) * 1.5 + rng.randint(-4, 4)))) if drafted else None

    pro_seasons = rng.randint(8, 18) if drafted else 0
    championships = sum(rng.random() < 0.12 for _ in range(pro_seasons))
    all_stars = sum(rng.random() < max(0.03, (overall - 45) / 100) for _ in range(pro_seasons))
    career_points = sum(max(0, round((overall - 45) * rng.uniform(180, 420))) for _ in range(pro_seasons))
    mvps = sum(rng.random() < max(0.005, (overall - 65) / 100) for _ in range(pro_seasons))
    inducted = hall_of_fame_eligible(
        career_points=career_points,
        championships=championships,
        all_star_selections=all_stars,
        mvp_awards=mvps,
    )
    return CareerCycleResult(seed, seasons, overall, eligible, drafted, pick, inducted)


def run_balance_suite(*, cycles: int = 20, seed: int = 7) -> BalanceReport:
    if cycles < 1:
        raise ValueError("At least one career cycle is required")
    results = tuple(run_career_cycle(seed + index) for index in range(cycles))
    mean_rating = sum(result.final_overall for result in results) / cycles
    draft_rate = sum(result.drafted for result in results) / cycles
    hof_rate = sum(result.hall_of_fame for result in results) / cycles
    bottlenecks = sum(result.final_overall < 55 for result in results)
    return BalanceReport(results, round(mean_rating, 2), draft_rate, hof_rate, bottlenecks)
