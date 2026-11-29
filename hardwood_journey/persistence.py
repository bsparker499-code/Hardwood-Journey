"""Atomic, versioned JSON persistence for player saves and complete careers."""

from __future__ import annotations

import json
import os
import re
import tempfile
from dataclasses import asdict, dataclass, field, is_dataclass
from enum import Enum
from pathlib import Path
from typing import Any

from .economy import BrandDeal, DealCategory, MarketTier, PlayerEconomy
from .models import GameState
from .records import RecordBook, RecordEntry

_SLOT_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,40}$")
CAREER_SAVE_VERSION = 1


class SaveSlotError(ValueError):
    """Raised when a save slot is invalid or cannot be decoded."""


def _json_value(value: Any) -> Any:
    """Convert common domain values to JSON-compatible data without losing enum values."""
    if isinstance(value, Enum):
        return value.value
    if is_dataclass(value):
        return {key: _json_value(item) for key, item in asdict(value).items()}
    if isinstance(value, dict):
        return {str(key): _json_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_json_value(item) for item in value]
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    raise TypeError(f"Value of type {type(value).__name__} cannot be saved as JSON")


@dataclass(slots=True)
class CareerSaveState:
    """Complete resumable career payload, including domain state and history.

    ``game_state`` contains the player profile and schedule. The remaining fields keep
    financial state, record books, contract/injury data, fatigue, and chronological
    career events alongside it. Extension dictionaries allow future modules to add
    data without invalidating existing save slots.
    """

    game_state: GameState
    finances: dict[str, Any] = field(default_factory=dict)
    records: dict[str, Any] = field(default_factory=dict)
    career_history: list[dict[str, Any]] = field(default_factory=list)
    current_contract: dict[str, Any] | None = None
    injuries: list[dict[str, Any]] = field(default_factory=list)
    fatigue_tracker: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)
    version: int = CAREER_SAVE_VERSION

    def to_dict(self) -> dict[str, Any]:
        if self.version != CAREER_SAVE_VERSION:
            raise SaveSlotError(f"Unsupported career save version: {self.version}")
        return {
            "save_type": "hardwood_journey_career",
            "version": self.version,
            "game_state": self.game_state.to_dict(),
            "finances": _json_value(self.finances),
            "records": _json_value(self.records),
            "career_history": _json_value(self.career_history),
            "current_contract": _json_value(self.current_contract),
            "injuries": _json_value(self.injuries),
            "fatigue_tracker": _json_value(self.fatigue_tracker),
            "metadata": _json_value(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CareerSaveState:
        if data.get("save_type") != "hardwood_journey_career":
            raise SaveSlotError("Save is not a complete career save")
        version = data.get("version")
        if version != CAREER_SAVE_VERSION:
            raise SaveSlotError(f"Unsupported career save version: {version}")
        if not isinstance(data.get("game_state"), dict):
            raise SaveSlotError("Career save is missing game state")
        for field_name in ("finances", "records", "fatigue_tracker", "metadata"):
            if not isinstance(data.get(field_name, {}), dict):
                raise SaveSlotError(f"Career save field '{field_name}' must be an object")
        for field_name in ("career_history", "injuries"):
            if not isinstance(data.get(field_name, []), list):
                raise SaveSlotError(f"Career save field '{field_name}' must be a list")
        contract = data.get("current_contract")
        if contract is not None and not isinstance(contract, dict):
            raise SaveSlotError("Current contract must be an object or null")
        return cls(
            game_state=GameState.from_dict(data["game_state"]),
            finances=data.get("finances", {}),
            records=data.get("records", {}),
            career_history=data.get("career_history", []),
            current_contract=contract,
            injuries=data.get("injuries", []),
            fatigue_tracker=data.get("fatigue_tracker", {}),
            metadata=data.get("metadata", {}),
            version=version,
        )

    @classmethod
    def capture(
        cls,
        game_state: GameState,
        *,
        economy: PlayerEconomy | None = None,
        records: RecordBook | None = None,
        current_contract: Any = None,
        injuries: list[Any] | None = None,
        fatigue_tracker: Any = None,
        career_history: list[dict[str, Any]] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> CareerSaveState:
        """Build a complete save from live subsystem objects."""
        finance_data: dict[str, Any] = {}
        if economy is not None:
            finance_data = {
                "cash": economy.cash,
                "active_deals": [_serialize_brand_deal(deal) for deal in economy.active_deals],
                "settled_seasons": sorted(getattr(economy, "settled_seasons", set())),
            }
        record_data = _serialize_record_book(records) if records is not None else {}
        contract_data = _json_value(current_contract) if current_contract is not None else None
        injury_data = [_json_value(injury) for injury in (injuries or [])]
        fatigue_data = _json_value(fatigue_tracker) if fatigue_tracker is not None else {}
        return cls(
            game_state=game_state,
            finances=finance_data,
            records=record_data,
            career_history=list(career_history or []),
            current_contract=contract_data,
            injuries=injury_data,
            fatigue_tracker=fatigue_data,
            metadata=dict(metadata or {}),
        )

    def restore_economy(self) -> PlayerEconomy:
        deals = [_deserialize_brand_deal(item) for item in self.finances.get("active_deals", [])]
        # settled_seasons exists on newer economy versions; pass it only when supported.
        try:
            return PlayerEconomy(
                cash=int(self.finances.get("cash", 0)),
                active_deals=deals,
                settled_seasons=set(self.finances.get("settled_seasons", [])),
            )
        except TypeError:
            return PlayerEconomy(cash=int(self.finances.get("cash", 0)), active_deals=deals)

    def restore_records(self) -> RecordBook:
        data = self.records
        if hasattr(RecordBook, "from_dict"):
            try:
                return RecordBook.from_dict(data)
            except (TypeError, ValueError, KeyError):
                pass
        records = {
            category: [RecordEntry(**entry) for entry in entries]
            for category, entries in data.get("records", {}).items()
        }
        return RecordBook(records=records, hall_of_fame=set(data.get("hall_of_fame", [])))


def _serialize_brand_deal(deal: BrandDeal) -> dict[str, Any]:
    data = _json_value(deal)
    return data


def _deserialize_brand_deal(data: dict[str, Any]) -> BrandDeal:
    fields = dict(data)
    fields["category"] = DealCategory(fields["category"])
    if "market_tier" in fields:
        fields["market_tier"] = MarketTier(fields["market_tier"])
    if "colorways" in fields:
        fields["colorways"] = tuple(fields["colorways"])
    return BrandDeal(**fields)


def _serialize_record_book(book: RecordBook) -> dict[str, Any]:
    if hasattr(book, "to_dict"):
        return _json_value(book.to_dict())
    return {
        "records": {
            category: [
                {
                    "player_id": entry.player_id,
                    "player_name": entry.player_name,
                    "value": entry.value,
                    "season": entry.season,
                    "team": entry.team,
                }
                for entry in entries
            ]
            for category, entries in book.records.items()
        },
        "hall_of_fame": sorted(book.hall_of_fame),
    }


class JsonSaveStore:
    def __init__(self, directory: str | Path | None = None) -> None:
        self.directory = Path(directory) if directory is not None else Path.home() / ".hardwood_journey" / "saves"
        self.directory.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _validate_slot(slot: str) -> str:
        if not _SLOT_PATTERN.fullmatch(slot):
            raise SaveSlotError("Slot names may contain only letters, numbers, underscores, and hyphens")
        return slot

    def _path(self, slot: str) -> Path:
        return self.directory / f"{self._validate_slot(slot)}.json"

    def _write(self, slot: str, payload: dict[str, Any]) -> Path:
        destination = self._path(slot)
        encoded = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)
        temp_name: str | None = None
        try:
            with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=self.directory, delete=False) as handle:
                temp_name = handle.name
                handle.write(encoded)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp_name, destination)
        except (OSError, TypeError, ValueError) as exc:
            raise SaveSlotError(f"Could not save slot '{slot}': {exc}") from exc
        finally:
            if temp_name and os.path.exists(temp_name):
                os.unlink(temp_name)
        return destination

    def save(self, slot: str, state: GameState) -> Path:
        """Save a basic game state (backward-compatible API)."""
        if not isinstance(state, GameState):
            raise TypeError("save() expects GameState; use save_career() for a complete career")
        return self._write(slot, state.to_dict())

    def save_career(self, slot: str, career: CareerSaveState) -> Path:
        """Atomically save a complete career payload."""
        if not isinstance(career, CareerSaveState):
            raise TypeError("save_career() expects CareerSaveState")
        return self._write(slot, career.to_dict())

    def load(self, slot: str) -> GameState:
        """Load a basic game state; reject complete careers rather than discard data."""
        payload = self._read(slot)
        if payload.get("save_type") == "hardwood_journey_career":
            raise SaveSlotError(f"Save slot '{slot}' contains a complete career; use load_career()")
        try:
            return GameState.from_dict(payload)
        except (KeyError, TypeError, ValueError) as exc:
            raise SaveSlotError(f"Save slot '{slot}' is invalid: {exc}") from exc

    def load_career(self, slot: str) -> CareerSaveState:
        """Load a complete career save, including all extension state."""
        payload = self._read(slot)
        try:
            return CareerSaveState.from_dict(payload)
        except (KeyError, TypeError, ValueError) as exc:
            raise SaveSlotError(f"Save slot '{slot}' is invalid: {exc}") from exc

    def _read(self, slot: str) -> dict[str, Any]:
        path = self._path(slot)
        try:
            with path.open(encoding="utf-8") as handle:
                payload = json.load(handle)
        except FileNotFoundError as exc:
            raise SaveSlotError(f"Save slot '{slot}' does not exist") from exc
        except (json.JSONDecodeError, OSError) as exc:
            raise SaveSlotError(f"Save slot '{slot}' is invalid: {exc}") from exc
        if not isinstance(payload, dict):
            raise SaveSlotError(f"Save slot '{slot}' is invalid: root must be a JSON object")
        return payload

    def list_slots(self) -> list[str]:
        return sorted(path.stem for path in self.directory.glob("*.json") if _SLOT_PATTERN.fullmatch(path.stem))
