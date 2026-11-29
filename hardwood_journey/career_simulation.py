"""Deterministic integration runner that exercises career modules across seasons."""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from .character_creation import CharacterCreation, create_player
from .economy import BrandDeal, PlayerEconomy
from .finance import (
    ContractOffer,
    SalaryCapRules,
    TaxProfile,
    TeamPayroll,
    calculate_net_income,
    evaluate_team_signing,
    negotiate_contract,
)
from .healthcare import (
    FatigueTracker,
    InjuryRiskContext,
    MedicalInjury,
    MedicalStaff,
    assess_game_injury,
    recover_injury,
)
from .media import MediaContext, PressResponse, handle_press_conference, update_media_pressure
from .models import PlayerProfile
from .records import FranchiseHistoryEvent, RecordBook, RecordEntry, RecordScope


@dataclass(frozen=True, slots=True)
class CareerSeasonPlan:
    season: str
    team: str
    league: str
    career_stage: str
    games: int = 20
    contract_offer: ContractOffer | None = None
    salary_cap_rules: SalaryCapRules | None = None
    initial_payroll: TeamPayroll | None = None
    brand_deals: tuple[BrandDeal, ...] = ()
    press_response: PressResponse = PressResponse.TEAM_FIRST
    high_profile: bool = False
    market_size: int = 50
    expected_performance: int = 50
    championship: bool = False
    mvp_award: bool = False
    all_star: bool = False
    minutes_per_game: int = 30
    contact_level: float = 0.25

    def __post_init__(self) -> None:
        if not self.season.strip() or not self.team.strip() or not self.league.strip():
            raise ValueError("Every season plan needs a season, team, and league")
        if self.games < 0 or self.minutes_per_game < 0:
            raise ValueError("Games and minutes cannot be negative")
        if not 0 <= self.market_size <= 100 or not 0 <= self.expected_performance <= 100:
            raise ValueError("Market size and expected performance must be 0–100")
        if not 0 <= self.contact_level <= 1:
            raise ValueError("Contact level must be between 0 and 1")


@dataclass(frozen=True, slots=True)
class GameSimulationRecord:
    season: str
    game_number: int
    played: bool
    points: int
    rebounds: int
    assists: int
    injury_risk: float
    injury: MedicalInjury | None


@dataclass(frozen=True, slots=True)
class SeasonSimulationResult:
    season: str
    games_scheduled: int
    games_played: int
    points: int
    rebounds: int
    assists: int
    contract_accepted: bool | None
    contract_reason: str
    gross_salary: int
    net_salary: float
    endorsement_income: int
    championship: bool
    injuries: tuple[MedicalInjury, ...]


@dataclass(frozen=True, slots=True)
class CareerSimulationResult:
    player: PlayerProfile
    seasons: tuple[SeasonSimulationResult, ...]
    games: tuple[GameSimulationRecord, ...]
    records: RecordBook
    total_gross_salary: int
    total_net_salary: float
    endorsement_income: int
    final_cash: int
    hall_of_fame_inducted: bool


def run_career_simulation(
    creation: CharacterCreation,
    plans: tuple[CareerSeasonPlan, ...] | list[CareerSeasonPlan],
    *,
    seed: int = 1,
    medical_staff: MedicalStaff = MedicalStaff(),
    tax_profile: TaxProfile = TaxProfile(),
) -> CareerSimulationResult:
    """Create a player and run the integrated, seeded multi-season career slice.

    This is a systems integration harness, not a replacement for the detailed game
    possession engine: game box scores are generated from ratings and seeded variance.
    It exercises persistent player state, compensation, brand deals, injury/fatigue,
    media responses, records, milestones, franchise chronicles, and induction together.
    """
    player = create_player(creation).player
    rng = random.Random(seed)
    record_book = RecordBook()
    all_games: list[GameSimulationRecord] = []
    season_results: list[SeasonSimulationResult] = []
    career_points = career_rebounds = career_assists = 0
    career_championships = career_all_stars = career_mvps = 0
    career_record_holders = 0
    cash = 0
    total_gross_salary = 0
    total_net_salary = 0.0
    total_endorsements = 0

    for season_index, plan in enumerate(plans, start=1):
        contract_accepted: bool | None = None
        contract_reason = "No contract offer"
        gross_salary = 0
        net_salary = 0.0
        if plan.contract_offer is not None:
            offer = plan.contract_offer
            negotiation = negotiate_contract(
                offer,
                player_value=max(offer.annual_salary, _estimated_market_value(player)),
                minimum_salary=0,
            )
            cap_rules = plan.salary_cap_rules or SalaryCapRules(cap=max(offer.annual_salary * 2, 1))
            payroll = plan.initial_payroll or TeamPayroll(offer.team)
            cap = evaluate_team_signing(negotiation.counteroffer or offer, payroll, cap_rules)
            contract_accepted = negotiation.accepted and cap.allowed
            contract_reason = negotiation.reason if not negotiation.accepted else cap.reason
            if contract_accepted:
                signed = negotiation.counteroffer or offer
                gross_salary = signed.annual_salary + signed.signing_bonus
                net_salary = calculate_net_income(gross_salary, tax_profile).net_income
                cash += round(net_salary)
                total_gross_salary += gross_salary
                total_net_salary += net_salary

        economy = PlayerEconomy(cash=0)
        endorsement_income = 0
        for deal in plan.brand_deals:
            evaluation = economy.sign(
                deal,
                player.hype,
                career_stage=plan.career_stage,
                all_star_selections=career_all_stars,
                mvp_awards=career_mvps,
            )
            if not evaluation.accepted:
                continue
        if economy.active_deals:
            endorsement_income = economy.settle_season(
                1,
                performance_bonus_earned=plan.championship or plan.all_star or plan.mvp_award,
            )
            cash += endorsement_income
            total_endorsements += endorsement_income

        tracker = FatigueTracker.from_player(player)
        active_injury: MedicalInjury | None = None
        season_injuries: list[MedicalInjury] = []
        season_points = season_rebounds = season_assists = games_played = 0
        for game_number in range(1, plan.games + 1):
            if active_injury is not None and not active_injury.recovered:
                recover_injury(active_injury, days=4, staff=medical_staff, rest=True)
                if not active_injury.return_to_play_eligible:
                    all_games.append(GameSimulationRecord(plan.season, game_number, False, 0, 0, 0, 0.0, active_injury))
                    continue
                active_injury = None

            points = max(0, round(
                3 + player.ratings.inside_scoring * 0.08 + player.ratings.three_point * 0.09
                + rng.gauss(0, 4.0) - player.fatigue * 0.035
            ))
            rebounds = max(0, round(2 + player.ratings.rebounding * 0.08 + rng.gauss(0, 2.0)))
            assists = max(0, round(1 + player.ratings.passing * 0.07 + rng.gauss(0, 2.0)))
            games_played += 1
            season_points += points
            season_rebounds += rebounds
            season_assists += assists
            career_points += points
            career_rebounds += rebounds
            career_assists += assists
            tracker.record_game(plan.minutes_per_game, contact_level=plan.contact_level)
            tracker.apply_to_player(player)

            assessment = assess_game_injury(
                InjuryRiskContext(
                    fatigue=player.fatigue,
                    injury_frequency=player.difficulty_injury_frequency,
                    back_to_back=tracker.back_to_back,
                    contact_level=plan.contact_level,
                    games_played_recently=min(tracker.games_in_last_seven_days, 7),
                    staff=medical_staff,
                ),
                seed=rng.randrange(2**32),
            )
            if assessment.injury is not None:
                active_injury = assessment.injury
                season_injuries.append(active_injury)

            game_record = GameSimulationRecord(
                plan.season, game_number, True, points, rebounds, assists,
                assessment.risk.probability, assessment.injury,
            )
            all_games.append(game_record)
            for category, value in (("points", points), ("rebounds", rebounds), ("assists", assists)):
                record_book.add(category, RecordEntry(
                    player.id, player.name, value, plan.season, plan.team,
                    RecordScope.SINGLE_GAME, plan.league,
                ))

            standout = points >= 30
            won = rng.random() < (0.62 if plan.championship else 0.52)
            media_context = MediaContext(
                won=won, standout=standout, high_profile=plan.high_profile,
                expectation_met=points >= plan.expected_performance * 0.25,
                market_size=plan.market_size,
            )
            handle_press_conference(player, plan.press_response, media_context)
            update_media_pressure(
                player,
                performance_grade=min(100, points * 3),
                expectation_grade=plan.expected_performance,
                high_profile=plan.high_profile,
            )
            tracker.rest(days=1, recovery_per_day=8)
            tracker.apply_to_player(player)

        season_points_avg = season_points / games_played if games_played else 0
        for category, value in (("points", season_points), ("rebounds", season_rebounds), ("assists", season_assists)):
            record_book.add(category, RecordEntry(
                player.id, player.name, value, plan.season, plan.team,
                RecordScope.SINGLE_SEASON, plan.league,
            ))
        record_book.award_milestones(
            player_id=player.id, player_name=player.name, season=plan.season,
            career_points=career_points, career_rebounds=career_rebounds,
            career_assists=career_assists, league=plan.league,
        )
        if plan.championship:
            career_championships += 1
            record_book.add_franchise_event(FranchiseHistoryEvent(
                plan.team, plan.season, "CHAMPIONSHIP", f"Won the {plan.league} championship",
                player.id, player.name, 1,
            ))
        if plan.all_star:
            career_all_stars += 1
        if plan.mvp_award:
            career_mvps += 1
        if games_played and season_points_avg >= 20:
            career_record_holders += int(any(
                record.value == max(item.points for item in all_games if item.season == plan.season)
                for record in record_book.leaders("points", scope=RecordScope.SINGLE_GAME, league=plan.league)
            ))
        record_book.add_franchise_event(FranchiseHistoryEvent(
            plan.team, plan.season, "SEASON_SUMMARY",
            f"{player.name} played {games_played}/{plan.games} games and scored {season_points} points",
            player.id, player.name, season_points,
        ))
        season_results.append(SeasonSimulationResult(
            plan.season, plan.games, games_played, season_points, season_rebounds, season_assists,
            contract_accepted, contract_reason, gross_salary, net_salary, endorsement_income,
            plan.championship, tuple(season_injuries),
        ))
        player.career_stats.append(__import__("hardwood_journey.models", fromlist=["SeasonStats"]).SeasonStats(
            plan.season, games_played, season_points, season_rebounds, season_assists,
            int(plan.championship),
        ))
        tracker.rest(days=7, recovery_per_day=10)
        tracker.apply_to_player(player)

    inducted = False
    if plans:
        inducted = record_book.nominate_hall_of_fame(
            player.id,
            career_points=career_points,
            career_rebounds=career_rebounds,
            career_assists=career_assists,
            championships=career_championships,
            all_star_selections=career_all_stars,
            mvp_awards=career_mvps,
            record_holders=career_record_holders,
            fan_approval=player.fan_approval,
            player_name=player.name,
            induction_year=plans[-1].season,
        )
        if inducted:
            record_book.add_franchise_event(FranchiseHistoryEvent(
                plans[-1].team, plans[-1].season, "HALL_OF_FAME",
                f"{player.name} inducted into the Basketball Hall of Fame",
                player.id, player.name,
            ))

    return CareerSimulationResult(
        player, tuple(season_results), tuple(all_games), record_book,
        total_gross_salary, round(total_net_salary, 2), total_endorsements, cash, inducted,
    )


def _estimated_market_value(player: PlayerProfile) -> int:
    overall = sum(vars(player.ratings).values()) / len(vars(player.ratings))
    return max(50_000, round((overall**2) * 1_000))
