"""Coverage edge cases: maximum dates and conflict diagnostics."""
import pytest

from app.interaction_data.coverage import normalize_coverage

PEOPLE = ["https://example.org/a", "https://example.org/b"]
PERIOD = {"start_date": "2026-01-01", "end_date": "2026-01-31"}


def test_batch_coverage_ending_at_max_date_merges():
    coverage = normalize_coverage({"batch_declarations": [
        {"start_date": "9999-12-30", "end_date": "9999-12-31"},
        {"start_date": "9999-12-31", "end_date": "9999-12-31"},
    ]}, PEOPLE, {"start_date": "9999-12-30", "end_date": "9999-12-31"})
    assert coverage["batch_declarations"] == [
        {"start_date": "9999-12-30", "end_date": "9999-12-31"}]


def test_coverage_conflict_reports_positions_and_overlap():
    with pytest.raises(ValueError) as error:
        normalize_coverage({"exceptions": [
            {"people": PEOPLE, "type": "R1", "state": "unknown",
             "start_date": "2026-01-05", "end_date": "2026-01-06"},
            {"people": PEOPLE, "type": "R1", "state": "complete",
             "start_date": "2026-01-06", "end_date": "2026-01-07"},
        ]}, PEOPLE, PERIOD)
    message = str(error.value)
    assert "exceptions[0]" in message and "exceptions[1]" in message
    assert "2026-01-06–2026-01-06" in message
