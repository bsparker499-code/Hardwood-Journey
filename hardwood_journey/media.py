"""Media pressure, fan sentiment, morale, and interactive press events."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from .models import PlayerProfile


class PressResponse(StrEnum):
    TEAM_FIRST = "TEAM_FIRST"
    CONFIDENT = "CONFIDENT"
    ACCOUNTABLE = "ACCOUNTABLE"
    DEFLECT = "DEFLECT"
    SILENT = "SILENT"


@dataclass(frozen=True, slots=True)
class MediaContext:
    won: bool
    standout: bool = False
    high_profile: bool = False
    expectation_met: bool = True
    market_size: int = 50
    controversy: bool = False

    def __post_init__(self) -> None:
        if not 0 <= self.market_size <= 100:
            raise ValueError("Market size must be between 0 and 100")


@dataclass(frozen=True, slots=True)
class PressConferenceEvent:
    prompt: str
    context: MediaContext
    available_responses: tuple[PressResponse, ...]


@dataclass(frozen=True, slots=True)
class MediaOutcome:
    response: PressResponse
    morale_delta: int
    fan_approval_delta: int
    media_pressure_delta: int
    hype_delta: int
    coach_trust_delta: int
    headline: str


def clamp_meter(value: int) -> int:
    return max(0, min(100, value))


def create_press_conference(context: MediaContext) -> PressConferenceEvent:
    if context.controversy:
        prompt = "The media asks about a controversial moment late in the game."
    elif not context.won:
        prompt = "Reporters ask what went wrong after the loss."
    elif context.standout:
        prompt = "Reporters ask about your standout performance and rising profile."
    else:
        prompt = "Reporters ask how the team can build on the result."
    return PressConferenceEvent(prompt, context, tuple(PressResponse))


def _response_effect(response: PressResponse) -> tuple[int, int, int, int, int, str]:
    # morale, fan approval, pressure, hype, coach trust, headline
    return {
        PressResponse.TEAM_FIRST: (3, 5, -2, 1, 4, "Player credits the team"),
        PressResponse.CONFIDENT: (2, 2, 2, 5, 0, "Player backs their own ability"),
        PressResponse.ACCOUNTABLE: (3, 3, -1, 1, 3, "Player takes responsibility"),
        PressResponse.DEFLECT: (-2, -4, 5, 2, -3, "Player deflects questions"),
        PressResponse.SILENT: (0, -1, 1, -1, 0, "Player keeps the response brief"),
    }[response]


def handle_press_conference(
    player: PlayerProfile,
    response: PressResponse | str,
    context: MediaContext,
) -> MediaOutcome:
    """Resolve a media response and apply its bounded effects to player meters."""
    try:
        choice = PressResponse(response)
    except ValueError as exc:
        raise ValueError(f"Unknown press-conference response: {response}") from exc

    morale, approval, pressure, hype, trust, headline = _response_effect(choice)
    if not context.won:
        morale -= 2
        approval -= 3
        pressure += 4
    if context.standout:
        approval += 4
        hype += 3
        pressure += 2
    if not context.expectation_met:
        approval -= 2
        pressure += 3
    if context.high_profile:
        pressure += 2
        # Larger markets amplify both positive and negative public reactions.
        multiplier = 1 + context.market_size // 50
        approval = (approval * multiplier) if approval >= 0 else (approval * multiplier)
        hype = (hype * multiplier) if hype >= 0 else hype
    if context.controversy:
        pressure += 5
        if choice is PressResponse.DEFLECT:
            approval -= 3
            trust -= 2

    player.morale = clamp_meter(player.morale + morale)
    player.fan_approval = clamp_meter(player.fan_approval + approval)
    player.media_pressure = clamp_meter(player.media_pressure + pressure)
    player.hype = clamp_meter(player.hype + hype)
    player.coach_trust = clamp_meter(player.coach_trust + trust)

    return MediaOutcome(choice, morale, approval, pressure, hype, trust, headline)


def update_media_pressure(
    player: PlayerProfile,
    *,
    performance_grade: int,
    expectation_grade: int = 50,
    high_profile: bool = False,
) -> int:
    """Adjust media pressure based on performance versus expectations (grades 0–100)."""
    if not 0 <= performance_grade <= 100 or not 0 <= expectation_grade <= 100:
        raise ValueError("Performance and expectation grades must be between 0 and 100")
    gap = performance_grade - expectation_grade
    delta = -3 if gap >= 10 else 3 if gap <= -10 else 0
    if high_profile:
        delta += 2 if gap < 0 else 1 if gap > 0 else 0
    player.media_pressure = clamp_meter(player.media_pressure + delta)
    return player.media_pressure


def settle_media_day(player: PlayerProfile, *, positive_coverage: bool = False) -> int:
    """Daily pressure decay; positive coverage also gives a small approval lift."""
    player.media_pressure = max(0, player.media_pressure - (8 if positive_coverage else 5))
    if positive_coverage:
        player.fan_approval = clamp_meter(player.fan_approval + 1)
    return player.media_pressure


def fan_sentiment_label(approval: int) -> str:
    if not 0 <= approval <= 100:
        raise ValueError("Fan approval must be between 0 and 100")
    if approval >= 80:
        return "Beloved"
    if approval >= 60:
        return "Popular"
    if approval >= 40:
        return "Mixed"
    if approval >= 20:
        return "Disliked"
    return "Hostile"
