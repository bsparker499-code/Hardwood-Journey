# Hardwood Journey

Hardwood Journey is a modular, deterministic basketball career simulation written in Python. It combines player creation, seeded games, career economics, media choices, injuries, records, transactions, postseason play, offseason progression, and JSON career saves.

## Requirements

- Python 3.11 or newer
- No third-party runtime dependencies
- `pytest` is used for the test suite (listed in `requirements.txt`)

## Setup

Clone the repository and enter its directory, then create and activate a virtual environment:

```bash
python -m venv .venv
```

On macOS/Linux:

```bash
source .venv/bin/activate
```

On Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Install the test dependency and the package in editable mode:

```bash
python -m pip install -r requirements.txt
python -m pip install -e .
```

Alternatively, install the package and test extra in one command:

```bash
python -m pip install -e ".[test]"
```

## Play the CLI career game

From the repository root, start the interactive career loop with:

```bash
python main.py
```

You can also invoke it as a module:

```bash
python -m hardwood_journey
```

The CLI asks for player and career details, then guides the player through a draft, regular-season games and press conferences, postseason bracket, and (when continuing) offseason progression and free agency. It finishes by saving the career to a JSON slot and verifying that the saved player, financial state, and records load back correctly. By default, saves are stored under `~/.hardwood_journey/saves/`; the career loop prompts for a save-slot name.

The career flow uses seeded simulation for reproducibility. The source-level CLI runner also accepts an explicit seed and save directory, which is useful for automated tests and scripted play.

## Run the tests

Run the complete test suite from the repository root:

```bash
python -m pytest
```

Or target a subsystem while developing:

```bash
python -m pytest tests/test_phase5_pro.py
python -m pytest tests/test_postseason.py
python -m pytest tests/test_full_career_e2e.py
```

The tests cover individual systems and integrated career flows, including deterministic simulation and save/load verification.

## Implemented systems

### Player and game engine

- Validated player profiles, basketball positions, ratings, badges, physical attributes, archetypes, and development caps
- Configurable league rules and seeded possession-by-possession game simulation, including interactive scenario choices and box scores
- Career schedules, fatigue, action points, and dashboard helpers

### Career development and well-being

- Injury-risk factors, injury severities, recovery timelines, medical staff quality, rehabilitation, and fatigue tracking
- Morale, fan approval, media pressure, hype, and press-conference choices with effects on player and public-facing meters
- Coaching, international competition, and player progression support

### League operations and finances

- NIL, endorsement, and shoe deals, performance bonuses, and market tiers
- Contracts, salary-cap rules, payroll evaluation, negotiation, taxes, and net income
- Draft eligibility, combine scoring, rookie draft picks, executable trades, roster limits, and position depth charts
- Playoff seeding, best-of-seven series, championship and Finals MVP results, offseason aging/progression, and free agency

### Records and persistence

- Single-game, single-season, and career record books; historical benchmarks and career milestones
- Hall of Fame eligibility/induction and franchise history timelines
- Atomic JSON save slots for game states and complete career payloads, with schema versioning and validation

## Project layout

```text
main.py                     Top-level CLI entry point
hardwood_journey/            Simulation and career-system modules
tests/                       Unit, balance, integration, and CLI tests
pyproject.toml               Package metadata and pytest configuration
requirements.txt             Test-only dependency list
```

## Notes

The project is a game simulation, not a source of real-world medical, financial, or contractual advice. Salary-cap and transaction rules are intentionally modeled for gameplay and should not be treated as a complete representation of a real league collective bargaining agreement.
