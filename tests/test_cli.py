"""Interactive CLI smoke tests."""

from hardwood_journey.cli import run_cli


def test_cli_runs_a_season_and_saves_player(tmp_path):
    # Player name, hometown, nationality, season/team/league/games, no contract,
    # no deal, championship/all-star/MVP, then stop after the first season.
    answers = iter([
        "Casey Player", "Seattle", "Canada", "2026", "Seattle Prep", "HS", "1",
        "n", "n", "n", "n", "n", "n",
    ])
    output = []
    run_cli(lambda _prompt: next(answers), output.append, save_directory=tmp_path, seed=9)
    assert any("Season complete" in line for line in output)
    assert any("Career Records" in line for line in output)
    assert any("Career saved" in line for line in output)
    assert (tmp_path / "career.json").exists()
    saved = (tmp_path / "career.json").read_text(encoding="utf-8")
    assert "Casey Player" in saved


def test_cli_brand_contract_and_press_choice_flow():
    answers = iter([
        "Riley", "Portland", "United States", "2027", "Portland Club", "NBA", "1",
        "y", "Portland Club", "1000000", "2", "y", "ShoeCo", "10000",
        "confident", "n", "n", "n", "n",
    ])
    output = []
    run_cli(lambda _prompt: next(answers), output.append, seed=12)
    assert any("Contract accepted" in line for line in output)
    assert any("Brand deal" in line for line in output)
    assert any("Career earnings" in line for line in output)
