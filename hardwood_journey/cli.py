"""Interactive Hardwood Journey career CLI."""

from __future__ import annotations

import random
from collections.abc import Callable
from pathlib import Path

from .character_creation import create_player
from .creator import create_example_player
from .economy import BrandDeal, DealCategory, PlayerEconomy
from .engine import simulate_game
from .finance import ContractOffer, TaxProfile, calculate_net_income, evaluate_contract_offer
from .healthcare import FatigueTracker
from .media import MediaContext, PressResponse, fan_sentiment_label, handle_press_conference
from .models import GameState, PlayerProfile, SeasonStats
from .persistence import JsonSaveStore
from .records import FranchiseHistoryEvent, RecordBook, RecordEntry, RecordScope
from .rules import get_ruleset

Input = Callable[[str], str]
Output = Callable[[str], None]


def _ask(input_fn: Input, output_fn: Output, prompt: str, default: str = "") -> str:
    suffix = f" [{default}]" if default else ""
    answer = input_fn(f"{prompt}{suffix}: ").strip()
    return answer or default


def _ask_int(input_fn: Input, output_fn: Output, prompt: str, default: int, low: int, high: int) -> int:
    while True:
        raw = _ask(input_fn, output_fn, prompt, str(default))
        try:
            value = int(raw)
        except ValueError:
            output_fn(f"Enter a whole number from {low} to {high}.")
            continue
        if low <= value <= high:
            return value
        output_fn(f"Enter a whole number from {low} to {high}.")


def _ask_yes_no(input_fn: Input, prompt: str, default: str = "n") -> bool:
    while True:
        answer = _ask(input_fn, lambda _: None, prompt + " (y/n)", default).lower()
        if answer in {"y", "yes"}:
            return True
        if answer in {"n", "no"}:
            return False


def create_player_from_cli(input_fn: Input = input, output_fn: Output = print) -> PlayerProfile:
    """Run a concise character-creation flow using the validated creator defaults."""
    output_fn("\n=== Create your player ===")
    name = _ask(input_fn, output_fn, "Player name", "Alex Parker")
    hometown = _ask(input_fn, output_fn, "Hometown", "Chicago, Illinois")
    config = create_example_player(name)
    config.hometown = hometown
    config.nationality = _ask(input_fn, output_fn, "Nationality (locked for international eligibility)", "United States")
    output_fn(f"Build: {config.primary_archetype} / {config.secondary_archetype}; badges: {', '.join(config.starting_badges)}")
    return create_player(config).player


def _opponent(season_index: int, game_number: int) -> PlayerProfile:
    # Stable, modest opposition; seeds make each game repeatable for debugging.
    return PlayerProfile(
        name=f"Opponent {game_number}",
        age=14 + season_index,
        position="SG",
        ratings=__import__("hardwood_journey.models", fromlist=["Ratings"]).Ratings(
            three_point=55, mid_range=54, ball_handle=54, free_throw=55,
            perimeter_def=52, interior_def=50, rebounding=50, speed=54, stamina=55,
        ),
    )


def _print_records(book: RecordBook, output_fn: Output) -> None:
    output_fn("\n=== Career Records ===")
    for category in ("points", "rebounds", "assists"):
        entries = book.leaders(category, limit=5)
        if not entries:
            output_fn(f"{category.title()}: no records yet")
            continue
        output_fn(f"{category.title()} leaders:")
        for entry in entries:
            output_fn(f"  {entry.value:g} — {entry.player_name}, {entry.season} ({entry.team}) [{entry.scope.value}]")
    output_fn(f"Hall of Fame: {'Inducted' if book.hall_of_fame else 'Not yet inducted'}")


def run_cli(
    input_fn: Input = input,
    output_fn: Output = print,
    *,
    save_directory: str | Path | None = None,
    seed: int = 2026,
) -> None:
    """Play an interactive multi-season career in a terminal."""
    player = create_player_from_cli(input_fn, output_fn)
    records = RecordBook()
    economy = PlayerEconomy()
    tracker = FatigueTracker.from_player(player)
    rng = random.Random(seed)
    career_points = career_rebounds = career_assists = championships = 0
    all_stars = mvps = 0
    output_fn(f"\nWelcome, {player.name} of {player.hometown}! Career begins at age {player.age}.")
    season_index = 0
    keep_playing = True
    while keep_playing:
        season_index += 1
        season = _ask(input_fn, output_fn, "Season label", str(2026 + season_index - 1))
        team = _ask(input_fn, output_fn, "Team", "Hometown High")
        league = _ask(input_fn, output_fn, "League (HS/NBA/FIBA/ABA/GLEAGUE)", "HS").upper()
        if league not in {"HS", "NBA", "FIBA", "ABA", "GLEAGUE"}:
            output_fn("Unknown league; using HS rules.")
            league = "HS"
        game_count = _ask_int(input_fn, output_fn, "Games this season", 5, 1, 82)
        if _ask_yes_no(input_fn, "Negotiate a player contract?"):
            team_name = _ask(input_fn, output_fn, "Contract team", team)
            salary = _ask_int(input_fn, output_fn, "Annual salary ($)", 250_000, 0, 100_000_000)
            years = _ask_int(input_fn, output_fn, "Contract years", 1, 1, 10)
            offer = ContractOffer(team_name, salary, years, years)
            minimum = 0 if league == "HS" else 50_000
            accepted = evaluate_contract_offer(offer, minimum_salary=minimum)
            if accepted:
                net = calculate_net_income(salary, TaxProfile())
                economy.cash += round(net.net_income)
                output_fn(f"Contract accepted: ${salary:,}/year; estimated net: ${net.net_income:,.0f}.")
            else:
                output_fn(f"Contract declined: below the ${minimum:,} minimum.")

        if _ask_yes_no(input_fn, "Consider a brand / NIL deal?"):
            brand = _ask(input_fn, output_fn, "Brand", "Local Hoops")
            amount = _ask_int(input_fn, output_fn, "Annual deal value ($)", 5_000, 0, 10_000_000)
            category = DealCategory.ENDORSEMENT if league == "HS" else DealCategory.SHOE
            deal = BrandDeal(brand, category, amount, 1, required_hype=0)
            result = economy.sign(deal, player.hype)
            output_fn(f"Brand deal {result.reason.lower()}.")

        ruleset = get_ruleset(league)
        season_points = season_rebounds = season_assists = wins = 0
        output_fn(f"\n--- {season} season: {game_count} games ({ruleset.id}) ---")
        for game_number in range(1, game_count + 1):
            opponent = _opponent(season_index, game_number)
            game_seed = rng.randrange(2**32)
            result = simulate_game(player, opponent, ruleset, seed=game_seed)
            box = result.player_box_score
            season_points += box.points
            season_rebounds += box.rebounds
            season_assists += box.assists
            career_points += box.points
            career_rebounds += box.rebounds
            career_assists += box.assists
            wins += int(result.player_won)
            tracker.record_game(30, contact_level=0.25)
            tracker.apply_to_player(player)
            for category, value in (("points", box.points), ("rebounds", box.rebounds), ("assists", box.assists)):
                records.add(category, RecordEntry(player.id, player.name, value, season, team,
                                                  RecordScope.SINGLE_GAME, league))
            answer = _ask(input_fn, output_fn,
                          f"Press conference after Game {game_number}: team-first/confident/accountable/deflect/silent",
                          "team-first").replace("-", "_").upper()
            try:
                response = PressResponse(answer)
            except ValueError:
                response = PressResponse.TEAM_FIRST
                output_fn("Unknown response; you chose TEAM_FIRST.")
            media = MediaContext(won=result.player_won, standout=box.points >= 25,
                                 high_profile=league in {"NBA", "FIBA"}, market_size=60)
            media_result = handle_press_conference(player, response, media)
            output_fn(f"Game {game_number}: {result.player_score}-{result.opponent_score}; "
                      f"{box.points} PTS, {box.rebounds} REB, {box.assists} AST. {media_result.headline}.")
            tracker.rest(days=1, recovery_per_day=12)
            tracker.apply_to_player(player)

        for category, value in (("points", season_points), ("rebounds", season_rebounds), ("assists", season_assists)):
            records.add(category, RecordEntry(player.id, player.name, value, season, team,
                                              RecordScope.SINGLE_SEASON, league))
        player.career_stats.append(SeasonStats(season, game_count, season_points, season_rebounds, season_assists, wins))
        records.add_franchise_event(FranchiseHistoryEvent(team, season, "SEASON_SUMMARY",
                                  f"{player.name}: {wins}-{game_count - wins}, {season_points} points",
                                  player.id, player.name, season_points))
        if _ask_yes_no(input_fn, "Did your team win the championship?"):
            championships += 1
            records.add_franchise_event(FranchiseHistoryEvent(team, season, "CHAMPIONSHIP",
                                      f"{team} won the {league} championship", player.id, player.name, 1))
        if _ask_yes_no(input_fn, "Were you selected as an All-Star?"):
            all_stars += 1
        if _ask_yes_no(input_fn, "Did you win league MVP?"):
            mvps += 1
        output_fn(f"Season complete: {wins}-{game_count - wins}; {season_points} PTS, "
                  f"{player.fatigue} fatigue, morale {player.morale}, fans {fan_sentiment_label(player.fan_approval)}.")
        _print_records(records, output_fn)
        tracker.rest(days=7, recovery_per_day=10)
        tracker.apply_to_player(player)
        keep_playing = _ask_yes_no(input_fn, "Advance to another season?")

    inducted = records.nominate_hall_of_fame(
        player.id, player_name=player.name, career_points=career_points,
        career_rebounds=career_rebounds, career_assists=career_assists,
        championships=championships, all_star_selections=all_stars, mvp_awards=mvps,
        fan_approval=player.fan_approval, induction_year=str(2026 + season_index - 1),
    )
    if inducted:
        output_fn(f"Congratulations, {player.name}: you are inducted into the Basketball Hall of Fame!")
    _print_records(records, output_fn)
    if save_directory is not None:
        store = JsonSaveStore(save_directory)
        store.save("career", GameState(player=player, career_stage="RETIRED" if not keep_playing else "ACTIVE"))
        output_fn(f"Career saved to {store.directory / 'career.json'}.")
    output_fn(f"Career earnings: ${economy.cash:,}. Endorsements signed: {len(economy.active_deals)}.")


def main() -> None:
    run_cli()


if __name__ == "__main__":
    main()
