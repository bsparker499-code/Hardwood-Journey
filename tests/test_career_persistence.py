"""Career persistence tests for profiles, finances, records, and history."""

import pytest

from hardwood_journey.economy import BrandDeal, DealCategory, PlayerEconomy
from hardwood_journey.models import GameState, PlayerProfile, SeasonStats
from hardwood_journey.persistence import CareerSaveState, JsonSaveStore, SaveSlotError
from hardwood_journey.records import RecordBook, RecordEntry


def test_complete_career_round_trip_preserves_every_subsystem(tmp_path):
    player = PlayerProfile("Taylor", hometown="Toronto", fan_approval=82, media_pressure=23)
    state = GameState(player, career_stage="PRO", season_schedule=[{"season": "2031"}])
    player.career_stats.append(SeasonStats("2030", 40, 800, 200, 150, 25))
    economy = PlayerEconomy(cash=123_456)
    deal = BrandDeal("Court Co", DealCategory.SHOE, 50_000, 2, signing_bonus=4_000, required_hype=0)
    economy.active_deals.append(deal)
    book = RecordBook()
    book.add("points", RecordEntry(player.id, player.name, 52, "2030", "Toronto", team=""))
    book.nominate_hall_of_fame(
        player.id, career_points=25_000, championships=3, all_star_selections=4,
        mvp_awards=1,
    )
    career = CareerSaveState.capture(
        state,
        economy=economy,
        records=book,
        current_contract={"team": "Toronto", "annual_salary": 1_000_000, "years": 2},
        injuries=[{"type": "ANKLE_SPRAIN", "days_remaining": 4}],
        fatigue_tracker={"fatigue": 27, "consecutive_game_days": 0},
        career_history=[{"season": "2030", "team": "Toronto", "championship": True}],
        metadata={"seed": 45},
    )
    store = JsonSaveStore(tmp_path)
    store.save_career("taylor", career)

    loaded = store.load_career("taylor")
    assert loaded.game_state.player.name == "Taylor"
    assert loaded.game_state.player.career_stats[0].points == 800
    assert loaded.game_state.player.fan_approval == 82
    assert loaded.restore_economy().cash == 123_456
    assert loaded.restore_economy().active_deals[0] == deal
    assert loaded.restore_records().hall_of_fame == book.hall_of_fame
    assert loaded.current_contract["annual_salary"] == 1_000_000
    assert loaded.injuries[0]["days_remaining"] == 4
    assert loaded.career_history[0]["championship"] is True
    assert loaded.metadata["seed"] == 45


def test_basic_game_state_api_remains_compatible(tmp_path):
    store = JsonSaveStore(tmp_path)
    state = GameState(PlayerProfile("Casey"))
    store.save("basic", state)
    assert store.load("basic").player.name == "Casey"
    with pytest.raises(SaveSlotError, match="use load_career"):
        store.load_career("basic")


def test_career_save_slots_validate_shape_and_version(tmp_path):
    store = JsonSaveStore(tmp_path)
    with pytest.raises(SaveSlotError, match="Unsupported career save version"):
        CareerSaveState.from_dict({"save_type": "hardwood_journey_career", "version": 999})
    with pytest.raises(SaveSlotError, match="use load_career"):
        store.load("../invalid")
