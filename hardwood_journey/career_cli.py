"""Full career CLI linking draft, regular season, postseason, offseason, and saves."""

from __future__ import annotations

import random
from collections.abc import Callable
from pathlib import Path

from .character_creation import create_player
from .creator import create_example_player
from .draft import run_draft
from .economy import PlayerEconomy
from .engine import simulate_game
from .finance import ContractOffer, TaxProfile, calculate_net_income
from .media import MediaContext, PressResponse, fan_sentiment_label, handle_press_conference
from .models import GameState, PlayerProfile, SeasonStats
from .persistence import CareerSaveState, JsonSaveStore
from .postseason import (
    FreeAgencyOffer,
    StandingsEntry,
    progress_offseason,
    sign_free_agent,
    simulate_playoffs,
)
from .pro_leagues import NBA_TEAMS, ProPlayer
from .records import FranchiseHistoryEvent, RecordBook, RecordEntry, RecordScope
from .roster import RosterManager
from .trades import TradeAsset, TradeProposal
from .rules import get_ruleset

Input = Callable[[str], str]
Output = Callable[[str], None]


def _ask(input_fn: Input, prompt: str, default: str = "") -> str:
    suffix = f" [{default}]" if default else ""
    return input_fn(f"{prompt}{suffix}: ").strip() or default


def _integer(input_fn: Input, output_fn: Output, prompt: str, default: int, low: int, high: int) -> int:
    while True:
        raw = _ask(input_fn, prompt, str(default))
        try:
            value = int(raw)
        except ValueError:
            output_fn(f"Enter a whole number from {low} to {high}.")
            continue
        if low <= value <= high:
            return value
        output_fn(f"Enter a whole number from {low} to {high}.")


def _yes_no(input_fn: Input, prompt: str, default: str = "n") -> bool:
    while True:
        answer = _ask(input_fn, prompt + " (y/n)", default).lower()
        if answer in {"y", "yes"}:
            return True
        if answer in {"n", "no"}:
            return False


def _opponent(number: int, seed: int) -> PlayerProfile:
    from .models import Ratings

    return PlayerProfile(
        name=f"League Opponent {number}", age=19, position="SG",
        ratings=Ratings(three_point=56, mid_range=54, ball_handle=55, free_throw=55,
                        perimeter_def=54, interior_def=52, rebounding=53, speed=55, stamina=57),
    )


def _conference_teams(team: str) -> tuple[str, ...]:
    east = NBA_TEAMS[:15]
    west = NBA_TEAMS[15:]
    pool = east if team in east else west
    return (team, *[name for name in pool if name != team][:7])


def _standings_for(team: str, wins: int, games: int) -> list[StandingsEntry]:
    selected = _conference_teams(team)
    conference = "East" if team in NBA_TEAMS[:15] else "West"
    other = "West" if conference == "East" else "East"
    other_pool = NBA_TEAMS[15:] if other == "West" else NBA_TEAMS[:15]
    other_teams = other_pool[:8]
    selected_rows = [
        StandingsEntry(name, conference, max(0, wins - rank), max(0, games - wins + rank),
                       82 if rank == 0 else 76 - rank)
        for rank, name in enumerate(selected)
    ]
    other_rows = [StandingsEntry(name, other, 58 - rank, 24 + rank, 79 - rank) for rank, name in enumerate(other_teams)]
    return selected_rows + other_rows


def _player_overall(player: PlayerProfile) -> int:
    values = [getattr(player.ratings, name) for name in player.ratings.__dataclass_fields__]
    return round(sum(values) / len(values))


def _records_summary(records: RecordBook, output_fn: Output) -> None:
    output_fn("\nCareer record leaders")
    for category in ("points", "rebounds", "assists"):
        entries = records.leaders(category, limit=3)
        if entries:
            output_fn(f"{category.title()}: " + ", ".join(
                f"{item.value:g} ({item.season})" for item in entries
            ))
        else:
            output_fn(f"{category.title()}: none yet")
    output_fn(f"Hall of Fame: {'Inducted' if records.hall_of_fame else 'Not yet inducted'}")


def run_full_career_cli(
    input_fn: Input = input,
    output_fn: Output = print,
    *,
    save_directory: str | Path | None = None,
    seed: int = 2026,
) -> CareerSaveState:
    """Play a full rookie-to-offseason career and verify a save/load round trip."""
    output_fn("=== Hardwood Journey: Full Career ===")
    name = _ask(input_fn, "Player name", "Alex Parker")
    hometown = _ask(input_fn, "Hometown", "Chicago, Illinois")
    nationality = _ask(input_fn, "Nationality", "United States")
    team = _ask(input_fn, "NBA team for your draft destination", "Boston Celtics")
    if team not in NBA_TEAMS:
        output_fn("Unknown NBA team; selecting the Boston Celtics.")
        team = "Boston Celtics"
    seasons = _integer(input_fn, output_fn, "Career seasons to simulate", 2, 1, 10)
    games_per_season = _integer(input_fn, output_fn, "Regular-season games per year", 5, 1, 82)

    creation = create_example_player(name)
    creation.hometown = hometown
    creation.nationality = nationality
    profile = create_player(creation).player
    # Compress the amateur development years for this playable career entry point.
    profile.age = 19
    profile.career_stage = "PRO" if hasattr(profile, "career_stage") else None
    profile.fan_approval = 50
    output_fn(f"Created {profile.name}, {profile.position.value}, {profile.archetype}.")

    rng = random.Random(seed)
    records = RecordBook()
    economy = PlayerEconomy()
    rosters = RosterManager()
    for nba_team in NBA_TEAMS:
        rosters.create_team(nba_team)

    pro_player = ProPlayer(
        profile.id, profile.name, profile.age, profile.position.value, _player_overall(profile),
        years_removed_from_high_school=1,
    )
    prospects = [pro_player] + [
        ProPlayer(f"prospect-{index}", f"Rookie Prospect {index}", 19, "SG", 54 - index // 5,
                  years_removed_from_high_school=1)
        for index in range(1, 60)
    ]
    lottery = [team, *[name for name in NBA_TEAMS if name != team][:13]]
    picks = run_draft(prospects, lottery_order=lottery)
    user_pick = next(pick for pick in picks if pick.player_id == pro_player.player_id)
    rosters.apply_draft_pick(user_pick, pro_player)
    output_fn(f"Draft: {team} selected {profile.name} #{user_pick.overall_pick} overall.")

    rookie_salary = _integer(input_fn, output_fn, "Rookie salary ($)", 1_000_000, 50_000, 50_000_000)
    pro_player.salary = rookie_salary
    current_contract = ContractOffer(team, rookie_salary, 4, 4)
    economy.cash += round(calculate_net_income(rookie_salary, TaxProfile()).net_income)
    career_history: list[dict[str, object]] = [{
        "event": "DRAFT", "team": team, "pick": user_pick.overall_pick,
        "season": "Rookie", "player_id": profile.id,
    }]
    tracker = None
    championships = all_stars = mvps = 0
    latest_year = 2026

    # Optional transactional trade: the user can move to a rival team's roster.
    if _yes_no(input_fn, "Review a one-for-one trade offer?", "n"):
        rival = next(name for name in NBA_TEAMS if name != team)
        rival_player = ProPlayer(f"trade-{team[:3]}", f"{rival} Rotation Guard", 26, "PG", 72,
                                 salary=pro_player.salary, team=rival)
        rosters.roster(rival).add_player(rival_player)
        proposal = TradeProposal(
            team, rival,
            (TradeAsset(pro_player.player_id, pro_player.salary, pro_player.overall),),
            (TradeAsset(rival_player.player_id, rival_player.salary, rival_player.overall),),
            0, 0,
        )
        trade = rosters.execute_trade(proposal)
        if trade.completed:
            team = rival
            current_contract = ContractOffer(team, pro_player.salary, 4, 4)
            career_history.append({"event": "TRADE", "team": team, "player_id": profile.id})
            output_fn(f"Trade completed. You now play for {team}.")
        else:
            output_fn("Trade declined: " + "; ".join(trade.evaluation.reasons))

    for season_index in range(seasons):
        latest_year = 2026 + season_index
        season = str(latest_year)
        games = wins = points = rebounds = assists = 0
        output_fn(f"\n--- {season} regular season ({games_per_season} games) ---")
        rules = get_ruleset("NBA")
        for game_number in range(1, games_per_season + 1):
            opponent = _opponent(game_number, seed + game_number)
            result = simulate_game(profile, opponent, rules, seed=rng.randrange(2**32))
            box = result.player_box_score
            games += 1
            wins += int(result.player_won)
            points += box.points
            rebounds += box.rebounds
            assists += box.assists
            for category, value in (("points", box.points), ("rebounds", box.rebounds), ("assists", box.assists)):
                records.add(category, RecordEntry(profile.id, profile.name, value, season, team,
                                                  RecordScope.SINGLE_GAME, "NBA"))
            answer = _ask(input_fn,
                f"Press conference Game {game_number} [team-first/confident/accountable/deflect/silent]",
                "team-first").replace("-", "_").upper()
            try:
                response = PressResponse(answer)
            except ValueError:
                response = PressResponse.TEAM_FIRST
                output_fn("Unknown response; using TEAM_FIRST.")
            handle_press_conference(profile, response, MediaContext(
                won=result.player_won, standout=box.points >= 25, high_profile=True,
                market_size=65,
            ))
            output_fn(f"{result.player_score}-{result.opponent_score}: {box.points} PTS, "
                      f"{box.rebounds} REB, {box.assists} AST.")

        for category, value in (("points", points), ("rebounds", rebounds), ("assists", assists)):
            records.add(category, RecordEntry(profile.id, profile.name, value, season, team,
                                              RecordScope.SINGLE_SEASON, "NBA"))
        profile.career_stats.append(SeasonStats(season, games, points, rebounds, assists, wins))
        career_history.append({"event": "REGULAR_SEASON", "season": season, "team": team,
                               "games": games, "wins": wins, "points": points})
        output_fn(f"Regular season complete: {wins}-{games - wins}; fan sentiment "
                  f"{fan_sentiment_label(profile.fan_approval)}.")

        standings = _standings_for(team, max(wins, games), games)
        playoffs = simulate_playoffs(standings, seed=seed + season_index * 100,
                                     teams_per_conference=8, rosters=rosters)
        output_fn(f"Playoffs: {len(playoffs.series)} best-of-seven series; champion: "
                  f"{playoffs.champion.team}; Finals MVP: {playoffs.finals_mvp.player_name}.")
        records.add_franchise_event(FranchiseHistoryEvent(
            playoffs.champion.team, season, "CHAMPIONSHIP",
            f"Won the NBA championship; Finals MVP: {playoffs.finals_mvp.player_name}",
            playoffs.finals_mvp.player_id, playoffs.finals_mvp.player_name, 1,
        ))
        career_history.append({"event": "PLAYOFFS", "season": season,
                               "champion": playoffs.champion.team,
                               "finals_mvp": playoffs.finals_mvp.player_name,
                               "series_count": len(playoffs.series)})
        championships += int(playoffs.champion.team == team)
        if playoffs.finals_mvp.player_id == profile.id:
            mvps += 1

        _records_summary(records, output_fn)
        if season_index + 1 < seasons:
            output_fn("\n--- Offseason ---")
            report = progress_offseason(pro_player, seed=seed + season_index, development=1)
            profile.age = min(60, report.new_age)
            delta = report.overall_change
            for attr in profile.ratings.__dataclass_fields__:
                setattr(profile.ratings, attr, max(0, min(100, getattr(profile.ratings, attr) + delta)))
            output_fn(f"Player development: age {report.old_age} → {report.new_age}, "
                      f"overall {report.old_overall} → {report.new_overall}.")
            rosters.roster(team).remove_player(profile.id)
            offer_salary = _integer(input_fn, output_fn, "Free-agency annual salary ($)",
                                    max(rookie_salary, pro_player.salary), 50_000, 100_000_000)
            free_agent = sign_free_agent(
                pro_player, [FreeAgencyOffer(team, offer_salary, years=2, role="STARTER")],
                rosters, minimum_salary=50_000,
            )
            if free_agent.signed:
                current_contract = ContractOffer(team, offer_salary, 2, 2)
                economy.cash += round(calculate_net_income(offer_salary, TaxProfile()).net_income)
                output_fn(f"Free agency: signed with {team} for ${offer_salary:,} per year.")
            career_history.append({"event": "OFFSEASON", "season": season,
                                   "age": pro_player.age, "overall": pro_player.overall,
                                   "free_agency_team": free_agent.team})

    records.nominate_hall_of_fame(
        profile.id, player_name=profile.name, career_points=sum(item.points for item in profile.career_stats),
        championships=championships, all_star_selections=all_stars, mvp_awards=mvps,
        fan_approval=profile.fan_approval, induction_year=str(latest_year),
    )
    _records_summary(records, output_fn)

    save_dir = Path(save_directory) if save_directory is not None else Path.home() / ".hardwood_journey" / "saves"
    store = JsonSaveStore(save_dir)
    slot = _ask(input_fn, "Save slot", "career")
    game_state = GameState(profile, career_stage="PRO", league_context={"team": team, "season": str(latest_year)})
    career = CareerSaveState.capture(
        game_state, economy=economy, records=records, current_contract=current_contract,
        career_history=career_history, fatigue_tracker=tracker,
        metadata={"team": team, "draft_pick": user_pick.overall_pick, "seed": seed,
               "seasons_completed": seasons, "championships": championships},
    )
    path = store.save_career(slot, career)
    loaded = store.load_career(slot)
    if loaded.game_state.player.id != profile.id or loaded.game_state.player.name != profile.name:
        raise RuntimeError("Save/load verification failed: player profile changed")
    if loaded.restore_economy().cash != economy.cash:
        raise RuntimeError("Save/load verification failed: financial state changed")
    if loaded.restore_records().records != records.records:
        raise RuntimeError("Save/load verification failed: career records changed")
    output_fn(f"Career saved and verified from slot '{slot}' ({path}).")
    output_fn(f"Career earnings: ${economy.cash:,}; {seasons} season(s); {len(records.franchise_history)} franchise timeline(s).")
    return loaded


def main() -> None:
    run_full_career_cli()


if __name__ == "__main__":
    main()
