"""Tests unitarios para job_reconcile (sin API viva)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import job_reconcile as jr


def test_stale_limit_character_evolution_fast():
    doc = {"type": "character_evolution", "params": {"quality_mode": "fast"}}
    assert jr.stale_job_limit_sec(doc) >= 720


def test_stale_limit_i2v():
    doc = {"type": "i2v", "params": {}}
    assert jr.stale_job_limit_sec(doc) >= 2700


def test_stale_limit_explicit_age_mirror():
    doc = {"type": "character_evolution", "params": {"age_mirror_expected_sec": 600}}
    assert jr.stale_job_limit_sec(doc) == int(600 * 1.2 + 90)


if __name__ == "__main__":
    test_stale_limit_character_evolution_fast()
    test_stale_limit_i2v()
    test_stale_limit_explicit_age_mirror()
    print("OK")
