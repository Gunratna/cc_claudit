import pytest
import tempfile
from pathlib import Path
from cc_waste_report import parser
from cc_waste_report.parser import iter_events


def test_parser_handles_sample():
    """Test parsing the synthetic sample session."""
    sample_path = Path(__file__).parent.parent / "samples" / "synthetic_session.jsonl"
    assert sample_path.exists(), f"Sample file not found: {sample_path}"

    events = list(iter_events(sample_path))
    assert len(events) > 0, "Should parse at least one event"

    # Check that all kinds are represented
    kinds = set(e.kind for e in events)
    assert "user" in kinds, "Should have user messages"
    assert "assistant" in kinds, "Should have assistant messages"
    assert "tool_use" in kinds, "Should have tool_use events"


def test_parser_tolerates_malformed_last_line():
    """Test that parser tolerates truncated/malformed final lines."""
    sample_path = Path(__file__).parent.parent / "samples" / "synthetic_session.jsonl"

    # Create a temp file with malformed last line
    with tempfile.NamedTemporaryFile(mode="w", suffix=".jsonl", delete=False) as tmp:
        with open(sample_path, "r") as f:
            tmp.write(f.read())
        tmp.write('\n{"broken":')
        tmp_path = Path(tmp.name)

    try:
        # Reset global counter
        parser.n_skipped_lines = 0

        # Should not crash
        events = list(iter_events(tmp_path))
        assert len(events) > 0, "Should parse valid lines before malformed line"
        assert parser.n_skipped_lines >= 1, "Should skip malformed line"
    finally:
        tmp_path.unlink()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
