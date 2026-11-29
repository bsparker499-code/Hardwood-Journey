"""All-time individual and team records with stable ranking and tie handling."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class RecordEntry:
    player_id: str
    player_name: str
    value: float
    season: str
    team: str = ""


@dataclass(slots=True)
class RecordBook:
    records: dict[str, list[RecordEntry]] = field(default_factory=dict)
    hall_of_fame: set[str] = field(default_factory=set)

    def add(self, category: str, entry: RecordEntry, *, limit: int = 10) -> None:
        if not category.strip() or not entry.player_id or not entry.player_name.strip():
            raise ValueError("Record category and player identity are required")
        if limit < 1:
            raise ValueError("Record list limit must be positive")
        entries = self.records.setdefault(category, [])
        entries.append(entry)
        entries.sort(key=lambda item: (-item.value, item.season, item.player_id))
        del entries[limit:]

    def leaders(self, category: str, *, limit: int = 10) -> tuple[RecordEntry, ...]:
        if limit < 1:
            raise ValueError("Record list limit must be positive")
        return tuple(self.records.get(category, ())[:limit])

    def nominate_hall_of_fame(
        self,
        player_id: str,
        *,
        career_points: int,
        championships: int,
        all_star_selections: int,
        mvp_awards: int,
    ) -> bool:
        if min(career_points, championships, all_star_selections, mvp_awards) < 0:
            raise ValueError("Career achievements cannot be negative")
        inducted = (
            championships >= 3
            or all_star_selections >= 8
            or (career_points >= 20_000 and mvp_awards >= 1)
        )
        if inducted:
            self.hall_of_fame.add(player_id)
        return inducted
