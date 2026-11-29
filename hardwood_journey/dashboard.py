"""Presentation-ready persistent career dashboard and action-point management."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum
from typing import Any


class DashboardTab(StrEnum):
    HOME = "HOME"
    CAREER = "CAREER"
    SCHEDULE = "SCHEDULE"
    DEVELOPMENT = "DEVELOPMENT"
    FINANCES = "FINANCES"
    LEGACY = "LEGACY"


class CalendarColor(StrEnum):
    GAME = "blue"
    PRACTICE = "green"
    REST = "purple"
    MEDIA = "orange"
    INJURY = "red"
    OTHER = "gray"


EVENT_COLORS = {
    "GAME": CalendarColor.GAME,
    "PRACTICE": CalendarColor.PRACTICE,
    "REST": CalendarColor.REST,
    "MEDIA": CalendarColor.MEDIA,
    "INJURY": CalendarColor.INJURY,
}


@dataclass(frozen=True, slots=True)
class CalendarEntry:
    day: date
    title: str
    event_type: str
    color: CalendarColor
    completed: bool = False

    @classmethod
    def from_schedule(cls, item: dict[str, Any]) -> CalendarEntry:
        event_type = str(item.get("type", "OTHER")).upper()
        raw_day = item.get("date")
        if isinstance(raw_day, date):
            day = raw_day
        elif isinstance(raw_day, str):
            day = date.fromisoformat(raw_day)
        else:
            raise ValueError("Schedule event requires an ISO date")
        return cls(
            day=day,
            title=str(item.get("title", event_type.title())),
            event_type=event_type,
            color=EVENT_COLORS.get(event_type, CalendarColor.OTHER),
            completed=bool(item.get("completed", False)),
        )


@dataclass(slots=True)
class ActionPointPool:
    available: int = 5
    maximum: int = 5
    spent: int = 0

    def __post_init__(self) -> None:
        if self.maximum < 0 or not 0 <= self.available <= self.maximum or self.spent < 0:
            raise ValueError("Invalid action-point pool")

    def spend(self, amount: int = 1) -> None:
        if amount <= 0:
            raise ValueError("Action-point cost must be positive")
        if amount > self.available:
            raise ValueError("Not enough action points")
        self.available -= amount
        self.spent += amount

    def refresh(self, amount: int | None = None) -> int:
        gained = self.maximum - self.available if amount is None else amount
        if gained < 0:
            raise ValueError("Refresh amount cannot be negative")
        actual = min(gained, self.maximum - self.available)
        self.available += actual
        self.spent = max(0, self.spent - actual)
        return actual


@dataclass(frozen=True, slots=True)
class FatigueMeter:
    value: int
    label: str
    color: str


def fatigue_meter(fatigue: int) -> FatigueMeter:
    if not 0 <= fatigue <= 100:
        raise ValueError("Fatigue must be between 0 and 100")
    if fatigue < 35:
        label, color = "Fresh", "green"
    elif fatigue < 70:
        label, color = "Tired", "yellow"
    else:
        label, color = "Exhausted", "red"
    return FatigueMeter(fatigue, label, color)


@dataclass(slots=True)
class CareerDashboard:
    active_tab: DashboardTab = DashboardTab.HOME
    action_points: ActionPointPool = field(default_factory=ActionPointPool)
    schedule: list[CalendarEntry] = field(default_factory=list)

    @property
    def tabs(self) -> tuple[DashboardTab, ...]:
        return tuple(DashboardTab)

    def navigate(self, tab: DashboardTab | str) -> None:
        self.active_tab = DashboardTab(tab)

    def load_schedule(self, items: list[dict[str, Any]]) -> None:
        self.schedule = sorted(
            (CalendarEntry.from_schedule(item) for item in items),
            key=lambda entry: (entry.day, entry.title),
        )
