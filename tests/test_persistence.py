import pytest

from hardwood_journey.models import GameState, PlayerProfile, Position, Ratings
from hardwood_journey.persistence import JsonSaveStore, SaveSlotError


def test_save_load_round_trip(tmp_path):
    state = GameState(
        player=PlayerProfile("Casey", position=Position.SF, ratings=Ratings(three_point=81)),
        season_schedule=[{"opponent": "Rivals", "week": 1}],
        narrative_flags=["first_win"],
    )
    store = JsonSaveStore(tmp_path)
    store.save("slot_1", state)
    loaded = store.load("slot_1")
    assert loaded.player.name == "Casey"
    assert loaded.player.position is Position.SF
    assert loaded.player.ratings.three_point == 81
    assert loaded.season_schedule == state.season_schedule
    assert loaded.narrative_flags == state.narrative_flags
    assert store.list_slots() == ["slot_1"]


def test_save_slots_reject_path_traversal(tmp_path):
    store = JsonSaveStore(tmp_path)
    with pytest.raises(SaveSlotError):
        store.save("../unsafe", GameState(PlayerProfile("Casey")))


def test_missing_or_corrupt_slot_is_reported(tmp_path):
    store = JsonSaveStore(tmp_path)
    with pytest.raises(SaveSlotError, match="does not exist"):
        store.load("missing")
    (tmp_path / "broken.json").write_text("not json", encoding="utf-8")
    with pytest.raises(SaveSlotError, match="invalid"):
        store.load("broken")
