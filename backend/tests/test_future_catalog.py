"""Futuro no se mezcla con Nude, ilustración histórica ni universo."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from future_catalog import PACK, PERIODS  # noqa: E402
from illustration_catalog import PERIODS as ILLUS_PERIODS  # noqa: E402
from nude_catalog import lora_use  # noqa: E402
from space_catalog import PERIODS as SPACE_PERIODS  # noqa: E402


def test_future_periods_are_separate():
    ids = {p["id"] for p in PERIODS}
    others = {p["id"] for p in ILLUS_PERIODS} | {p["id"] for p in SPACE_PERIODS}
    assert ids == {"ciudad", "mecha"}
    assert ids.isdisjoint(others)
    for row in PACK:
        assert row["period"] in ids
        assert row["filename"].startswith("Future_")
        assert lora_use(row["filename"]) == ""
