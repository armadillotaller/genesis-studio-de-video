"""Almacenamiento local sin MongoDB: jobs + config del motor en un JSON.

Se usa cuando no defines MONGO_URL (desarrollo local rápido)."""

from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

_DEFAULT_STORE = {"jobs": [], "engine_config": {}, "characters": []}


class _DeleteResult:
    __slots__ = ("deleted_count",)

    def __init__(self, n: int) -> None:
        self.deleted_count = n


class JobsCursor:
    def __init__(self, store: "LocalDB", projection: dict[str, int] | None) -> None:
        self._store = store
        self._projection = projection
        self._sort_key: str | None = None
        self._sort_dir = 1
        self._limit_n: int | None = None

    def sort(self, key: str, direction: int) -> JobsCursor:
        self._sort_key = key
        self._sort_dir = direction
        return self

    def limit(self, n: int) -> JobsCursor:
        self._limit_n = n
        return self

    def _project(self, doc: dict[str, Any]) -> dict[str, Any]:
        if not self._projection:
            return {k: v for k, v in doc.items() if k != "_id"}
        out = {}
        for k, v in doc.items():
            if k == "_id" and self._projection.get("_id") == 0:
                continue
            if k in self._projection or self._projection.get(k) == 1:
                out[k] = v
        return out if out else {k: v for k, v in doc.items() if k != "_id"}

    async def to_list(self, length: int | None = None) -> list[dict[str, Any]]:
        async with self._store.lock:
            data = self._store._load()
        jobs = [dict(j) for j in data.get("jobs", [])]
        if self._sort_key:
            jobs.sort(
                key=lambda j: str(j.get(self._sort_key, "")),
                reverse=(self._sort_dir == -1),
            )
        if self._limit_n is not None:
            jobs = jobs[: self._limit_n]
        if length is not None:
            jobs = jobs[:length]
        return [self._project(j) for j in jobs]


class JobsCollection:
    def __init__(self, store: "LocalDB") -> None:
        self._store = store

    async def insert_one(self, doc: dict[str, Any]) -> None:
        async with self._store.lock:
            data = self._store._load()
            clean = {k: v for k, v in doc.items() if k != "_id"}
            data.setdefault("jobs", []).append(clean)
            self._store._save(data)

    async def update_one(self, filter: dict[str, Any], update: dict[str, Any], upsert: bool = False) -> None:
        async with self._store.lock:
            data = self._store._load()
            jid = filter.get("id")
            fields = update.get("$set", {})
            for j in data.get("jobs", []):
                if j.get("id") == jid:
                    j.update(fields)
                    break
            self._store._save(data)

    async def find_one(self, filter: dict[str, Any], projection: dict[str, int] | None = None) -> dict[str, Any] | None:
        async with self._store.lock:
            data = self._store._load()
        jid = filter.get("id")
        for j in data.get("jobs", []):
            if j.get("id") == jid:
                return {k: v for k, v in j.items() if k != "_id"}
        return None

    def find(self, filter: dict[str, Any], projection: dict[str, int] | None = None) -> JobsCursor:
        return JobsCursor(self._store, projection)

    async def delete_one(self, filter: dict[str, Any]) -> _DeleteResult:
        async with self._store.lock:
            data = self._store._load()
            jid = filter.get("id")
            before = data.get("jobs", [])
            data["jobs"] = [j for j in before if j.get("id") != jid]
            self._store._save(data)
            return _DeleteResult(1 if len(data["jobs"]) < len(before) else 0)


class CharactersCursor:
    def __init__(self, store: "LocalDB", projection: dict[str, int] | None) -> None:
        self._store = store
        self._projection = projection
        self._sort_key: str | None = None
        self._sort_dir = 1
        self._limit_n: int | None = None

    def sort(self, key: str, direction: int) -> CharactersCursor:
        self._sort_key = key
        self._sort_dir = direction
        return self

    def limit(self, n: int) -> CharactersCursor:
        self._limit_n = n
        return self

    def _project(self, doc: dict[str, Any]) -> dict[str, Any]:
        if not self._projection:
            return {k: v for k, v in doc.items() if k != "_id"}
        out = {}
        for k, v in doc.items():
            if k == "_id" and self._projection.get("_id") == 0:
                continue
            if k in self._projection or self._projection.get(k) == 1:
                out[k] = v
        return out if out else {k: v for k, v in doc.items() if k != "_id"}

    async def to_list(self, length: int | None = None) -> list[dict[str, Any]]:
        async with self._store.lock:
            data = self._store._load()
        items = [dict(c) for c in data.get("characters", [])]
        if self._sort_key:
            items.sort(
                key=lambda c: str(c.get(self._sort_key, "")),
                reverse=(self._sort_dir == -1),
            )
        if self._limit_n is not None:
            items = items[: self._limit_n]
        if length is not None:
            items = items[:length]
        return [self._project(c) for c in items]


class CharactersCollection:
    def __init__(self, store: "LocalDB") -> None:
        self._store = store

    async def insert_one(self, doc: dict[str, Any]) -> None:
        async with self._store.lock:
            data = self._store._load()
            data.setdefault("characters", [])
            clean = {k: v for k, v in doc.items() if k != "_id"}
            data["characters"].append(clean)
            self._store._save(data)

    def find(self, filter: dict[str, Any] | None = None, projection: dict[str, int] | None = None) -> CharactersCursor:
        return CharactersCursor(self._store, projection)

    async def find_one(self, filter: dict[str, Any], projection: dict[str, int] | None = None) -> dict[str, Any] | None:
        cid = filter.get("id")
        async with self._store.lock:
            data = self._store._load()
        for c in data.get("characters", []):
            if c.get("id") == cid:
                return {k: v for k, v in c.items() if k != "_id"}
        return None

    async def delete_one(self, filter: dict[str, Any]) -> _DeleteResult:
        async with self._store.lock:
            data = self._store._load()
            cid = filter.get("id")
            before = data.get("characters", [])
            data["characters"] = [c for c in before if c.get("id") != cid]
            self._store._save(data)
            return _DeleteResult(1 if len(data["characters"]) < len(before) else 0)

    async def update_one(self, filter: dict[str, Any], update: dict[str, Any], upsert: bool = False) -> None:
        async with self._store.lock:
            data = self._store._load()
            cid = filter.get("id")
            fields = update.get("$set", {})
            for c in data.get("characters", []):
                if c.get("id") == cid:
                    c.update(fields)
                    break
            self._store._save(data)


class EngineConfigCollection:
    def __init__(self, store: "LocalDB") -> None:
        self._store = store

    async def find_one(self, filter: dict[str, Any], projection: dict[str, int] | None = None) -> dict[str, Any] | None:
        if filter.get("_id") != "singleton":
            return None
        async with self._store.lock:
            data = self._store._load()
        cfg = data.get("engine_config")
        if not cfg:
            return None
        return {k: v for k, v in cfg.items() if k != "_id"}

    async def update_one(self, filter: dict[str, Any], update: dict[str, Any], upsert: bool = False) -> None:
        if filter.get("_id") != "singleton":
            return
        async with self._store.lock:
            data = self._store._load()
            cur = dict(data.get("engine_config") or {})
            cur.update(update.get("$set", {}))
            data["engine_config"] = cur
            self._store._save(data)


class LocalDB:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = asyncio.Lock()
        if not self.path.exists():
            self.path.write_text(
                json.dumps({"jobs": [], "engine_config": {}, "characters": []}, indent=2),
                encoding="utf-8",
            )

    def _default_store(self) -> dict[str, Any]:
        return json.loads(json.dumps(_DEFAULT_STORE))

    def _backup_candidates(self) -> list[Path]:
        parent = self.path.parent
        stem = self.path.name
        candidates = sorted(
            parent.glob(f"{stem}.bak*"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        if (parent / f"{stem}.bak").exists() and (parent / f"{stem}.bak") not in candidates:
            candidates.append(parent / f"{stem}.bak")
        return candidates

    def _recover_store(self, *, reason: str) -> dict[str, Any]:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        corrupt = self.path.with_suffix(f".json.corrupt.{stamp}")
        try:
            if self.path.exists() and self.path.stat().st_size > 0:
                self.path.replace(corrupt)
                logger.warning("local_store: archivo corrupto movido a %s (%s)", corrupt.name, reason)
        except OSError as exc:
            logger.warning("local_store: no se pudo respaldar archivo corrupto: %s", exc)

        for candidate in self._backup_candidates():
            try:
                data = json.loads(candidate.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    logger.warning("local_store: restaurado desde %s (%s)", candidate.name, reason)
                    self._save(data)
                    return data
            except Exception:
                continue

        logger.warning("local_store: sin backup válido; usando store vacío (%s)", reason)
        data = self._default_store()
        self._save(data)
        return data

    def _load(self) -> dict[str, Any]:
        if not self.path.exists():
            data = self._default_store()
            self._save(data)
            return data
        raw = self.path.read_text(encoding="utf-8").strip()
        if not raw:
            return self._recover_store(reason="archivo vacío")
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            return self._recover_store(reason="JSON inválido")
        if not isinstance(data, dict):
            return self._recover_store(reason="raíz no es objeto")
        data.setdefault("jobs", [])
        data.setdefault("engine_config", {})
        data.setdefault("characters", [])
        return data

    def _save(self, data: dict[str, Any]) -> None:
        tmp = self.path.with_suffix(".json.tmp")
        payload = json.dumps(data, indent=2, ensure_ascii=False, default=str)
        tmp.write_text(payload, encoding="utf-8")
        tmp.replace(self.path)

    @property
    def jobs(self) -> JobsCollection:
        return JobsCollection(self)

    @property
    def engine_config(self) -> EngineConfigCollection:
        return EngineConfigCollection(self)

    @property
    def characters(self) -> CharactersCollection:
        return CharactersCollection(self)
