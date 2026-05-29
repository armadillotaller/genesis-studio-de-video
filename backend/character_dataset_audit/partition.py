"""Partición train_core / validation / rejected — diversidad por phash."""
from __future__ import annotations

import random
from collections import defaultdict
from typing import Any

def _score_entry(entry: dict[str, Any]) -> float:
    if entry.get("corrupt") or "reject_candidate" in entry.get("quality", []):
        return -1.0
    lv = float(entry.get("laplacian_var") or 0)
    mn = min(int(entry.get("width") or 0), int(entry.get("height") or 0))
    bonus = 1.0 if "usable" in entry.get("quality", []) else 0.5
    return lv * bonus + mn * 0.01


def assign_partitions(
    entries: list[dict[str, Any]],
    *,
    validation_ratio: float = 0.12,
    max_train_core: int = 120,
    max_per_phash_bucket: int = 3,
    seed: int = 42,
) -> dict[str, Any]:
    rng = random.Random(seed)
    exact_dup_groups: dict[str, list[int]] = defaultdict(list)
    for i, e in enumerate(entries):
        h = e.get("sha256")
        if h:
            exact_dup_groups[h].append(i)

    reject_reasons: dict[int, str] = {}
    keep_indices: list[int] = []
    for _h, idxs in exact_dup_groups.items():
        if len(idxs) < 2:
            keep_indices.extend(idxs)
            continue
        best = max(idxs, key=lambda i: _score_entry(entries[i]))
        keep_indices.append(best)
        for i in idxs:
            if i != best:
                reject_reasons[i] = "duplicate_exact"

    if not keep_indices:
        keep_indices = list(range(len(entries)))

    phash_buckets: dict[str, list[int]] = defaultdict(list)
    for i in keep_indices:
        if i in reject_reasons:
            continue
        phash_buckets[entries[i].get("phash") or str(i)].append(i)

    train_pool: list[int] = []
    for _ph, idxs in phash_buckets.items():
        idxs_sorted = sorted(idxs, key=lambda i: _score_entry(entries[i]), reverse=True)
        for j, i in enumerate(idxs_sorted):
            if j >= max_per_phash_bucket:
                reject_reasons[i] = "duplicate_visual"
            else:
                train_pool.append(i)

    for i in keep_indices:
        e = entries[i]
        if i in reject_reasons:
            continue
        if e.get("corrupt") or "reject_candidate" in e.get("quality", []):
            reject_reasons[i] = reject_reasons.get(i) or "low_quality"
            continue
        if e.get("too_small"):
            reject_reasons[i] = "too_small"

    train_pool = [i for i in train_pool if i not in reject_reasons]
    train_pool.sort(key=lambda i: _score_entry(entries[i]), reverse=True)

    val_count = max(1, int(len(train_pool) * validation_ratio)) if len(train_pool) > 8 else 0
    rng.shuffle(train_pool)
    validation = train_pool[:val_count]
    val_set = set(validation)
    remaining = [i for i in train_pool if i not in val_set]

    train_core = remaining[:max_train_core]
    train_core_set = set(train_core)
    train_optional_idxs = [i for i in remaining if i not in train_core_set]
    opt_set = set(train_optional_idxs)

    partitions = {
        "master_index": [entries[i].get("path") for i in range(len(entries))],
        "train_core": [],
        "train_optional": [],
        "validation": [],
        "rejected": [],
    }
    for i, e in enumerate(entries):
        rec = {
            "path": e.get("path"),
            "sha256": e.get("sha256"),
            "score": round(_score_entry(e), 2),
            "framing": e.get("framing", []),
            "quality": e.get("quality", []),
            "content": e.get("content", []),
        }
        if i in reject_reasons:
            rec["reason"] = reject_reasons[i]
            partitions["rejected"].append(rec)
        elif i in val_set:
            partitions["validation"].append(rec)
        elif i in train_core_set:
            partitions["train_core"].append(rec)
        elif i in opt_set:
            partitions["train_optional"].append(rec)

    return {
        "partitions": partitions,
        "stats": {
            "train_core": len(partitions["train_core"]),
            "train_optional": len(partitions["train_optional"]),
            "validation": len(partitions["validation"]),
            "rejected": len(partitions["rejected"]),
        },
    }
