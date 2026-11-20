"""Universo no se mezcla con Nude ni con la ilustración histórica."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from illustration_catalog import PERIODS as ILLUS_PERIODS  # noqa: E402
from nude_catalog import lora_use  # noqa: E402
from space_catalog import PACK, PERIODS  # noqa: E402


def test_space_periods_are_separate():
    ids = {p["id"] for p in PERIODS}
    illus_ids = {p["id"] for p in ILLUS_PERIODS}
    assert ids == {"alien", "planeta"}
    assert ids.isdisjoint(illus_ids)
    for row in PACK:
        assert row["period"] in ids
        assert row["filename"].startswith("Space_")
        assert lora_use(row["filename"]) == ""
