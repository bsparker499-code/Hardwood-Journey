"""64-team March Madness-style college postseason brackets."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CollegeBracket:
    team_ids: tuple[str, ...]
    automatic_bids: int


def create_march_madness_bracket(team_ids: list[str]) -> CollegeBracket:
    if len(team_ids) != 64:
        raise ValueError("March Madness bracket requires exactly 64 teams")
    if len(set(team_ids)) != 64:
        raise ValueError("Bracket team IDs must be unique")
    return CollegeBracket(tuple(team_ids), 10)


def seeded_matchups(team_ids: list[str]) -> list[tuple[str, str]]:
    if len(team_ids) != 64:
        raise ValueError("Seeding requires exactly 64 teams")
    # The 1-v-16 style 64-team bracket is represented by ranked seed mirroring.
    return [(team_ids[i], team_ids[63 - i]) for i in range(32)]
