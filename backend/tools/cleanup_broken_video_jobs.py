#!/usr/bin/env python3
"""Elimina o sanea jobs con video_url local no reproducible en el navegador.

Uso:
  python backend/tools/cleanup_broken_video_jobs.py          # dry-run
  python backend/tools/cleanup_broken_video_jobs.py --apply  # borrar jobs rotos
  python backend/tools/cleanup_broken_video_jobs.py --apply --mode=sanitize  # failed + video_url vacío

No borra archivos en backend/static/videos/.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")


def is_valid_video_url(url: str) -> bool:
    if not url or not str(url).strip():
        return True  # vacío no cuenta como "roto local"
    t = str(url).strip()
    if t.startswith("/static/videos/"):
        return True
    low = t.lower()
    if low.startswith("http://127.0.0.1/") or low.startswith("http://localhost/"):
        return "/static/videos/" in low
    if t.startswith("https://"):
        return True
    return False


def is_broken_video_url(url: str) -> bool:
    if not url or not str(url).strip():
        return False
    if is_valid_video_url(url):
        return False
    t = str(url).strip()
    low = t.lower()
    if t.startswith("file:"):
        return True
    if re.match(r"^[a-zA-Z]:[\\/]", t):
        return True
    if t.startswith("\\\\"):
        return True
    if "appdata" in low and "gradio" in low:
        return True
    if r"\temp\gradio" in low or "/temp/gradio" in low:
        return True
    if t.startswith("/tmp/") or t.startswith("/var/"):
        return True
    if "backend\\data\\" in low or ("/backend/data/" in low and not t.startswith("/static")):
        return True
    return False


def load_local_jobs(path: Path) -> tuple[dict, list[dict]]:
    if not path.is_file():
        return {"jobs": [], "engine_config": {}, "characters": []}, []
    data = json.loads(path.read_text(encoding="utf-8"))
    return data, list(data.get("jobs") or [])


def save_local_jobs(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def process_local(apply: bool, mode: str) -> tuple[int, int]:
    rel = os.environ.get("LOCAL_DATA_PATH", "data/local_genesis.json")
    path = Path(rel)
    if not path.is_absolute():
        path = ROOT / path
    data, jobs = load_local_jobs(path)
    broken = [j for j in jobs if is_broken_video_url(j.get("video_url") or "")]
    print(f"Almacenamiento: local JSON ({path})")
    print(f"Jobs totales: {len(jobs)}")
    print(f"Jobs con video_url local rota: {len(broken)}")
    for j in broken[:20]:
        vu = (j.get("video_url") or "")[:120]
        print(f"  - {j.get('id')} type={j.get('type')} status={j.get('status')} video_url={vu!r}")
    if len(broken) > 20:
        print(f"  ... y {len(broken) - 20} más")
    if not apply:
        print("\nDry-run: no se modificó nada. Usa --apply para aplicar.")
        return len(broken), 0
    if mode == "sanitize":
        ids = {j["id"] for j in broken}
        for j in data.get("jobs", []):
            if j.get("id") in ids:
                j["status"] = "failed"
                j["stage"] = "error"
                j["video_url"] = ""
                j["message"] = "Job saneado: video_url local no servible (limpieza)."
                j["error"] = "broken_local_video_url"
        save_local_jobs(path, data)
        print(f"\nApply (sanitize): {len(broken)} jobs actualizados.")
    else:
        ids = {j["id"] for j in broken}
        data["jobs"] = [j for j in data.get("jobs", []) if j.get("id") not in ids]
        save_local_jobs(path, data)
        print(f"\nApply (delete): {len(broken)} jobs eliminados.")
    return len(broken), len(broken)


def process_mongo(apply: bool, mode: str) -> tuple[int, int]:
    try:
        from pymongo import MongoClient
    except ImportError:
        print("pymongo no instalado; pip install pymongo", file=sys.stderr)
        return 0, 0
    url = (os.environ.get("MONGO_URL") or "").strip()
    if not url:
        return 0, 0
    db_name = (os.environ.get("DB_NAME") or "genesis").strip() or "genesis"
    client = MongoClient(url, serverSelectionTimeoutMS=8000)
    coll = client[db_name]["jobs"]
    all_jobs = list(coll.find({}, {"_id": 0}))
    broken = [j for j in all_jobs if is_broken_video_url(j.get("video_url") or "")]
    print(f"Almacenamiento: MongoDB ({db_name}.jobs)")
    print(f"Jobs totales: {len(all_jobs)}")
    print(f"Jobs con video_url local rota: {len(broken)}")
    for j in broken[:20]:
        vu = (j.get("video_url") or "")[:120]
        print(f"  - {j.get('id')} type={j.get('type')} status={j.get('status')} video_url={vu!r}")
    if len(broken) > 20:
        print(f"  ... y {len(broken) - 20} más")
    if not apply:
        print("\nDry-run: no se modificó nada. Usa --apply para aplicar.")
        client.close()
        return len(broken), 0
    ids = [j["id"] for j in broken if j.get("id")]
    if mode == "sanitize":
        coll.update_many(
            {"id": {"$in": ids}},
            {
                "$set": {
                    "status": "failed",
                    "stage": "error",
                    "video_url": "",
                    "message": "Job saneado: video_url local no servible (limpieza).",
                    "error": "broken_local_video_url",
                }
            },
        )
        print(f"\nApply (sanitize): {len(ids)} jobs actualizados.")
    else:
        r = coll.delete_many({"id": {"$in": ids}})
        print(f"\nApply (delete): {r.deleted_count} jobs eliminados.")
    client.close()
    return len(broken), len(broken)


def main() -> int:
    p = argparse.ArgumentParser(description="Limpia jobs con video_url local no reproducible.")
    p.add_argument("--apply", action="store_true", help="Aplicar cambios (por defecto dry-run).")
    p.add_argument(
        "--mode",
        choices=("delete", "sanitize"),
        default="delete",
        help="delete=quitar del historial; sanitize=marcar failed y vaciar video_url.",
    )
    args = p.parse_args()
    mongo_url = (os.environ.get("MONGO_URL") or "").strip()
    if mongo_url:
        found, changed = process_mongo(args.apply, args.mode)
    else:
        found, changed = process_local(args.apply, args.mode)
    if found == 0 and not mongo_url:
        # intentar mongo si local vacío pero MONGO en otro env file?
        pass
    videos_dir = ROOT / "static" / "videos"
    if videos_dir.is_dir():
        n = sum(1 for f in videos_dir.iterdir() if f.is_file() and f.suffix.lower() in {".mp4", ".webm", ".mov"})
        print(f"\nArchivos válidos en static/videos/: {n} (no tocados por este script).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
