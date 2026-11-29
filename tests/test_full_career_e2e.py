"""End-to-end tests for draft-to-playoffs-to-offseason save/load CLI career."""

from hardwood_journey.career_cli import run_full_career_cli


def test_full_career_draft_regular_season_playoffs_offseason_and_persistence(tmp_path):
    answers = iter([
        "Morgan", "Seattle", "United States", "Boston Celtics", "2", "2",
        "1000000", "n",  # rookie contract and skip optional trade
        "team-first", "accountable",  # first regular season press events
        "1200000",  # offseason free agency
        "team-first", "confident",  # second regular season
        "career-save",  # complete save/load round trip
    ])
    output = []
    career = run_full_career_cli(lambda _prompt: next(answers), output.append,
                                 save_directory=tmp_path, seed=314)

    messages = "\n".join(output)
    assert "Draft: Boston Celtics selected Morgan #1 overall" in messages
    assert "regular season" in messages
    assert "Playoffs:" in messages
    assert "Offseason" in messages
    assert "free agency" in messages
    assert "saved and verified" in messages
    assert career.game_state.player.name == "Morgan"
    assert career.metadata["seasons_completed"] == 2
    assert len(career.game_state.player.career_stats) == 2
    assert len(career.career_history) >= 5
    assert career.restore_economy().cash > 0
    assert career.restore_records().leaders("points")
    assert career.records["franchise_history"]
    assert (tmp_path / "career-save.json").exists()


def test_full_career_cli_trade_route_transfers_roster_control(tmp_path):
    answers = iter([
        "Jordan", "Chicago", "United States", "Boston Celtics", "1", "1",
        "500000", "y", "team-first", "career",
    ])
    output = []
    career = run_full_career_cli(lambda _prompt: next(answers), output.append,
                                 save_directory=tmp_path, seed=41)
    assert any("Trade completed" in line for line in output)
    assert any(event.get("event") == "TRADE" for event in career.career_history)
