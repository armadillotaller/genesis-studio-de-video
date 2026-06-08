"""Verifica nodos de face swap en ComfyUI local (ReActor, InstantID, FaceDetailer, FaceID)."""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

import engines  # noqa: E402
import identity_face_auto as ifa  # noqa: E402
import identity_face_reactor as ifr  # noqa: E402


async def main() -> int:
    url = (engines.config.comfyui_url or "http://127.0.0.1:8188").strip()
    scan = await ifr.scan_faceswap_nodes(url)
    reactor = await ifr.check_reactor_operational(url)
    faceid = await ifa.check_faceid_operational(url)
    report = {
        "comfyui_url": url,
        "comfyui_reachable": scan.get("comfyui_reachable"),
        "reactor": {
            "available": scan.get("reactor_available"),
            "operational": reactor.get("operational"),
            "node_used": reactor.get("node_used"),
            "swap_model": reactor.get("swap_model_path"),
            "block_reason": reactor.get("block_reason"),
        },
        "instantid_available": scan.get("instantid_available"),
        "facedetailer_available": scan.get("facedetailer_available"),
        "ipadapter_faceid": {
            "available": scan.get("ipadapter_faceid_available"),
            "operational": faceid.get("operational"),
            "node_used": faceid.get("node_used"),
        },
        "nodes": scan.get("nodes"),
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if scan.get("comfyui_reachable") else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
