"""Wan 3.0 se anuncia, pero no hay pesos para instalar en local."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from model_updates import list_model_updates  # noqa: E402


def test_wan30_notice_says_it_is_cloud_only():
    items = list_model_updates()["items"]
    wan = next(item for item in items if item["id"] == "wan30-2026-08")
    assert wan["installable"] is False
    assert "nube" in wan["body"].lower()
    assert "30" in wan["body"]
