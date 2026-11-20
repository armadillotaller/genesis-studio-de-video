"""El pack histórico no se mezcla con Nude, y la piel Z-Image cae en mejorar."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from illustration_catalog import PACK, PERIODS, SKIN_PACK, pack_job  # noqa: E402
from nude_catalog import lora_families, lora_use  # noqa: E402


def test_every_illustration_has_one_period():
    ids = {p["id"] for p in PERIODS}
    assert ids == {"medieval", "libro", "grabado", "dibujo", "japon"}
    for row in PACK:
        assert row["period"] in ids
        assert row["filename"].startswith("Illus_")
        assert "pony" not in row["filename"].lower()


def test_pack_download_is_idle_until_asked():
    assert pack_job("illustration")["state"] == "idle"


def test_skin_lora_is_zimage_improve_not_illustration():
    name = SKIN_PACK["filename"]
    assert lora_families(name) == ["zimage"]
    assert lora_use(name) == "mejorar"
    assert not name.startswith("Illus_")
