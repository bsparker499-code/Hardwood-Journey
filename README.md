# Hardwood Journey

A modular Python basketball career simulator. The first implementation milestone is a UI-independent simulation core: typed player/game models, configurable league rules, a seeded possession engine, ten game scenarios, and JSON save slots. A Pygame or other UI can be added later without coupling it to the engine.

## Requirements

- Python 3.11+
- No runtime third-party dependencies

## Run

```bash
python -m hardwood_journey
```

Run the tests with:

```bash
python -m pip install -e '.[test]'
pytest
```

The demo runs a seeded high-school game and prints a compact box score. Game simulation accepts a seed for reproducibility and a callback for choosing scenario responses. Save files are JSON and stored outside the source tree by default, under `~/.hardwood_journey/saves/`.

## Core modules

- `models.py`: serializable dataclasses and basketball types.
- `rules.py`: per-tier rule sets and scenario schedules.
- `engine.py`: deterministic possession and scenario simulation.
- `persistence.py`: atomic, validated JSON save slots.

The engine is deliberately independent of any UI framework. Career progression, schedules, and richer league data can be layered onto these primitives in later milestones.
