"""Historical records, legacy milestones, Hall of Fame and franchise history tests."""

from hardwood_journey.records import (
    FranchiseHistoryEvent,
    RecordBook,
    RecordEntry,
    RecordScope,
)


def test_scoped_record_books_keep_single_game_season_and_career_leaders():
    book = RecordBook()
    book.add("points", RecordEntry("p1", "Avery", 62, "2025", "Comets", RecordScope.SINGLE_GAME, "NBA"))
    book.add("points", RecordEntry("p2", "Jordan", 32, "2025", "Comets", RecordScope.SINGLE_SEASON, "NBA"))
    book.add("points", RecordEntry("p3", "Jordan", 30000, "2025", "Comets", RecordScope.CAREER, "NBA"))
    assert book.leaders("points", scope=RecordScope.SINGLE_GAME)[0].player_name == "Avery"
    assert book.leaders("points", scope="CAREER", league="NBA")[0].value == 30000
    # Updating the same player/scope/season replaces rather than duplicates the line.
    book.add("points", RecordEntry("p1", "Avery", 70, "2025", "Comets", RecordScope.SINGLE_GAME, "NBA"))
    assert len(book.leaders("points", scope=RecordScope.SINGLE_GAME)) == 1
    assert book.leaders("points", scope=RecordScope.SINGLE_GAME)[0].value == 70


def test_milestones_and_historical_benchmark_comparisons():
    book = RecordBook()
    awards = book.award_milestones(
        player_id="p1", player_name="Avery", season="2025", career_points=10000, career_assists=5000
    )
    assert any(award.threshold == 10000 and award.milestone == "career_points" for award in awards)
    assert book.award_milestones(
        player_id="p1", player_name="Avery", season="2026", career_points=10000, career_assists=5000
    ) == ()
    benchmark = book.compare_benchmark("NBA", "single_game_points", 101)
    assert benchmark is not None and benchmark.holder == "Wilt Chamberlain"


def test_hall_of_fame_induction_and_franchise_chronicle_are_persistent():
    book = RecordBook()
    assert book.nominate_hall_of_fame(
        "p1", player_name="Avery", career_points=25000, championships=2,
        all_star_selections=9, mvp_awards=2, induction_year="2040",
    )
    event = FranchiseHistoryEvent("Comets", "2039", "CHAMPIONSHIP", "Won the league title", "p1", "Avery", 1)
    book.add_franchise_event(event)
    restored = RecordBook.from_dict(book.to_dict())
    assert "p1" in restored.hall_of_fame
    assert restored.inductions[0].induction_year == "2040"
    assert restored.franchise_timeline("Comets") == (event,)
