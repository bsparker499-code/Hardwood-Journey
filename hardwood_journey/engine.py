"""Seeded possession-by-possession game simulation."""

from __future__ import annotations

import random
from collections.abc import Callable

from .models import (
    BoxScore,
    GameResult,
    GameScenario,
    PlayerProfile,
    ScenarioCategory,
    ScenarioChoice,
)
from .rules import RuleSet

ChoiceSelector = Callable[[GameScenario], int]

_SCENARIO_TEMPLATES = (
    (ScenarioCategory.OFFENSE, "Read the defense and create a good look.", "ball_handle", "Take the open jumper.", "three_point"),
    (ScenarioCategory.DEFENSE, "The opponent attacks your assignment.", "perimeter_def", "Protect the rim.", "interior_def"),
    (ScenarioCategory.HUSTLE, "A loose ball is up for grabs.", "speed", "Fight for rebounding position.", "rebounding"),
    (ScenarioCategory.IQ, "The defense changes coverage late in the possession.", "basketball_iq", "Make the safe pass.", "passing"),
    (ScenarioCategory.CHEMISTRY, "A teammate has a clean look; decide how to respond.", "passing", "Take responsibility and attack.", "inside_scoring"),
    (ScenarioCategory.OFFENSE, "A defender gives you space beyond the arc.", "three_point", "Drive past the closeout.", "speed"),
    (ScenarioCategory.DEFENSE, "A driver turns the corner toward the basket.", "interior_def", "Contest without fouling.", "strength"),
    (ScenarioCategory.HUSTLE, "Your team needs a second-chance opportunity.", "rebounding", "Sprint into transition defense.", "speed"),
    (ScenarioCategory.IQ, "The clock is winding down and the play is covered.", "basketball_iq", "Use a quick change of pace.", "ball_handle"),
    (ScenarioCategory.OFFENSE, "Choose how to finish a half-court possession.", "mid_range", "Attack the basket.", "inside_scoring"),
)


def _clamp(value: float, lower: float, upper: float) -> float:
    return max(lower, min(upper, value))


def _make_scenarios(rules: RuleSet, player: PlayerProfile) -> list[GameScenario]:
    scenarios: list[GameScenario] = []
    template_index = 0
    for period, count in enumerate(rules.scenarios_per_period, start=1):
        for slot in range(count):
            category, prompt, attr_a, label_a, attr_b = _SCENARIO_TEMPLATES[template_index]
            template_index += 1
            clock = max(1, rules.period_minutes * 60 - (slot + 1) * rules.period_minutes * 60 // (count + 1))
            choice_a = ScenarioChoice(label_a, attr_a, 52.0, 2)
            choice_b = ScenarioChoice(label_b, attr_b, 55.0, 2)
            best_attr = max(getattr(player.ratings, attr_a), getattr(player.ratings, attr_b))
            probability = _clamp(0.55 + (best_attr - 50) * 0.0065 - max(0, player.fatigue - 70) * 0.003, 0.10, 0.95)
            scenarios.append(GameScenario(
                id=f"P{period}-S{slot + 1}",
                period=period,
                clock_display=f"{clock // 60}:{clock % 60:02d}",
                category=category,
                prompt_text=prompt,
                choices=[choice_a, choice_b],
                success_probability=round(probability, 4),
            ))
    return scenarios


def _resolve_scenario(
    scenario: GameScenario,
    player: PlayerProfile,
    box: BoxScore,
    rng: random.Random,
    selector: ChoiceSelector | None,
) -> bool:
    if selector is None:
        selected = max(
            range(len(scenario.choices)),
            key=lambda index: getattr(player.ratings, scenario.choices[index].primary_attr),
        )
    else:
        selected = selector(scenario)
    if not 0 <= selected < len(scenario.choices):
        raise ValueError(f"Scenario choice index {selected} is invalid for {scenario.id}")
    choice = scenario.choices[selected]
    player_attr = getattr(player.ratings, choice.primary_attr)
    probability = _clamp(
        0.55 + (player_attr - choice.base_difficulty) * 0.0065
        - max(0, player.fatigue - 70) * 0.003,
        0.10,
        0.95,
    )
    success = rng.random() < probability
    if success:
        box.points += choice.points_on_success
        box.field_goals_made += 1
        box.field_goals_attempted += 1
    else:
        box.field_goals_attempted += 1
        if choice.turnover_on_failure:
            box.turnovers += 1
    return success


def _play_possession(
    offense: PlayerProfile,
    defense: PlayerProfile,
    box: BoxScore,
    rng: random.Random,
    fatigue_penalty: float,
) -> None:
    turnover_chance = _clamp(0.16 - (offense.ratings.ball_handle - 50) * 0.0015, 0.06, 0.30)
    if rng.random() < turnover_chance:
        box.turnovers += 1
        return

    foul_chance = _clamp(0.08 + (defense.ratings.perimeter_def - 50) * 0.0007, 0.04, 0.15)
    if rng.random() < foul_chance:
        box.free_throws_attempted += 2
        made = sum(rng.random() < _clamp(0.45 + offense.ratings.free_throw * 0.004 - fatigue_penalty, 0.20, 0.95) for _ in range(2))
        box.free_throws_made += made
        box.points += made
        box.fouls += 1
        return

    three_point = rng.random() < 0.36
    shooting_rating = offense.ratings.three_point if three_point else offense.ratings.mid_range
    box.field_goals_attempted += 1
    if three_point:
        box.threes_attempted += 1
    make_chance = _clamp(0.27 + shooting_rating * 0.004 - fatigue_penalty, 0.12, 0.72)
    if rng.random() < make_chance:
        points = 3 if three_point else 2
        box.points += points
        box.field_goals_made += 1
        if three_point:
            box.threes_made += 1
    elif rng.random() < _clamp(0.25 + offense.ratings.rebounding * 0.002, 0.15, 0.50):
        box.rebounds += 1


def simulate_game(
    player: PlayerProfile,
    opponent: PlayerProfile,
    rules: RuleSet,
    *,
    seed: int,
    choose_scenario: ChoiceSelector | None = None,
) -> GameResult:
    """Simulate a full game reproducibly; exactly ten scenarios are always presented.

    Possession volume is derived from game length and the ruleset pace factor. Scenario
    selections are made at fixed points across periods, and may be supplied by a UI callback.
    """
    rng = random.Random(seed)
    scenarios = _make_scenarios(rules, player)
    player_box, opponent_box = BoxScore(), BoxScore()
    outcomes: list[bool] = []
    possessions_per_team = max(20, round(rules.game_minutes * rules.pace_factor))
    possessions_per_period = max(1, possessions_per_team // rules.periods)
    scenario_by_period: dict[int, list[GameScenario]] = {}
    for scenario in scenarios:
        scenario_by_period.setdefault(scenario.period, []).append(scenario)

    player_fatigue_penalty = max(0, player.fatigue - 50) * 0.0015
    opponent_fatigue_penalty = max(0, opponent.fatigue - 50) * 0.0015
    for period in range(1, rules.periods + 1):
        period_scenarios = scenario_by_period[period]
        scenario_positions = {
            max(0, min(possessions_per_period - 1, (index + 1) * possessions_per_period // (len(period_scenarios) + 1))): scenario
            for index, scenario in enumerate(period_scenarios)
        }
        for possession in range(possessions_per_period):
            scenario = scenario_positions.get(possession)
            if scenario is not None:
                outcomes.append(_resolve_scenario(scenario, player, player_box, rng, choose_scenario))
            _play_possession(player, opponent, player_box, rng, player_fatigue_penalty)
            _play_possession(opponent, player, opponent_box, rng, opponent_fatigue_penalty)

    return GameResult(
        player_score=player_box.points,
        opponent_score=opponent_box.points,
        player_box_score=player_box,
        opponent_box_score=opponent_box,
        scenarios=scenarios,
        scenario_outcomes=outcomes,
        seed=seed,
        ruleset_id=rules.id,
    )
