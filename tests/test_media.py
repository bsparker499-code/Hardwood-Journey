"""Media, morale, fan approval, pressure, and press-conference tests."""

import pytest

from hardwood_journey.media import (
    MediaContext,
    PressResponse,
    create_press_conference,
    fan_sentiment_label,
    handle_press_conference,
    settle_media_day,
    update_media_pressure,
)
from hardwood_journey.models import GameState, PlayerProfile


def test_press_conference_applies_response_and_game_context():
    player = PlayerProfile("Avery", hometown="Oakland")
    context = MediaContext(won=True, standout=True, high_profile=True, market_size=80)
    event = create_press_conference(context)
    assert event.available_responses
    outcome = handle_press_conference(player, PressResponse.TEAM_FIRST, context)
    assert outcome.morale_delta > 0
    assert player.fan_approval > 50
    assert player.hype > 50
    assert player.media_pressure > 0


def test_loss_and_controversy_raise_pressure_and_can_lower_approval():
    player = PlayerProfile("Avery", hometown="Oakland", fan_approval=30)
    context = MediaContext(won=False, expectation_met=False, controversy=True)
    handle_press_conference(player, "DEFLECT", context)
    assert player.media_pressure > 0
    assert player.fan_approval < 30


def test_pressure_updates_decay_and_fan_sentiment_labels():
    player = PlayerProfile("Avery", hometown="Oakland", media_pressure=50)
    assert update_media_pressure(player, performance_grade=30, expectation_grade=70, high_profile=True) > 50
    assert settle_media_day(player) < player.media_pressure + 1
    assert fan_sentiment_label(88) == "Beloved"
    assert fan_sentiment_label(10) == "Hostile"


def test_media_meters_survive_game_state_roundtrip_and_validate():
    player = PlayerProfile("Avery", hometown="Oakland", fan_approval=77, media_pressure=41)
    restored = GameState.from_dict(GameState(player).to_dict()).player
    assert restored.fan_approval == 77
    assert restored.media_pressure == 41
    with pytest.raises(ValueError):
        PlayerProfile("Bad", hometown="Town", fan_approval=101)
