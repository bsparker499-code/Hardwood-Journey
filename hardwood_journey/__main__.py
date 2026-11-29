"""Run a small reproducible game from the command line."""

from .engine import simulate_game
from .models import PlayerProfile, Position, Ratings
from .rules import get_ruleset


def main() -> None:
    player = PlayerProfile(
        name="Alex Parker",
        position=Position.PG,
        ratings=Ratings(ball_handle=72, passing=68, three_point=65, speed=70, stamina=75),
    )
    opponent = PlayerProfile(
        name="Jordan Lee",
        position=Position.SG,
        ratings=Ratings(three_point=62, mid_range=60, ball_handle=58, free_throw=65, perimeter_def=55),
    )
    result = simulate_game(player, opponent, get_ruleset("HS"), seed=2026)
    print(f"Hardwood Journey — {result.ruleset_id} game (seed {result.seed})")
    print(f"{player.name}: {result.player_score}  |  {opponent.name}: {result.opponent_score}")
    print(
        f"Player box: {result.player_box_score.points} PTS, "
        f"{result.player_box_score.rebounds} REB, {result.player_box_score.turnovers} TO"
    )
    print(f"Interactive scenarios: {len(result.scenarios)}; player successes: {sum(result.scenario_outcomes)}")


if __name__ == "__main__":
    main()
