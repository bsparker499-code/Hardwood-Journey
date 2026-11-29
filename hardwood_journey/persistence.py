"""Atomic JSON persistence for multiple career save slots."""

from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path

from .models import GameState

_SLOT_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,40}$")


class SaveSlotError(ValueError):
    """Raised when a save slot is invalid or cannot be decoded."""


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

    def save(self, slot: str, state: GameState) -> Path:
        destination = self._path(slot)
        payload = json.dumps(state.to_dict(), indent=2, sort_keys=True, ensure_ascii=False)
        temp_name: str | None = None
        try:
            with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=self.directory, delete=False) as handle:
                temp_name = handle.name
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp_name, destination)
        finally:
            if temp_name and os.path.exists(temp_name):
                os.unlink(temp_name)
        return destination

    def load(self, slot: str) -> GameState:
        path = self._path(slot)
        try:
            with path.open(encoding="utf-8") as handle:
                payload = json.load(handle)
            return GameState.from_dict(payload)
        except FileNotFoundError as exc:
            raise SaveSlotError(f"Save slot '{slot}' does not exist") from exc
        except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
            raise SaveSlotError(f"Save slot '{slot}' is invalid: {exc}") from exc

    def list_slots(self) -> list[str]:
        return sorted(path.stem for path in self.directory.glob("*.json") if _SLOT_PATTERN.fullmatch(path.stem))
