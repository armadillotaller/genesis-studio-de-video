"""Envío del workflow illustration_styles a ComfyUI (nodos easy stylesSelector cuando existan)."""
from __future__ import annotations

import json
import logging
import uuid
from pathlib import Path
from typing import Any

import httpx

logger = logging.getLogger(__name__)

WORKFLOW_PATH = (
    Path(__file__).resolve().parents[1]
    / "comfyui_workflows"
    / "illustration_styles"
    / "illustration_txt2img_easy.json"
)


async def run_illustration_workflow(
    *,
    base_url: str,
    user_prompt: str,
    negative_prompt: str,
    fooocus_style_names: list[str],
    image_path: str | None,
    width: int,
    height: int,
) -> dict[str, Any]:
    if not WORKFLOW_PATH.is_file():
        raise FileNotFoundError(f"Workflow no encontrado: {WORKFLOW_PATH}")

    workflow = json.loads(WORKFLOW_PATH.read_text(encoding="utf-8"))
    workflow.pop("_comment", None)
    _inject_workflow(workflow, user_prompt, negative_prompt, fooocus_style_names, width, height)

    from engines import _randomize_seeds

    _randomize_seeds(workflow)
    client_id = uuid.uuid4().hex

    async with httpx.AsyncClient(timeout=300.0) as cli:
        if image_path:
            from engines import _comfy_upload_image

            uploaded = await _comfy_upload_image(cli, base_url, image_path)
            _inject_load_image(workflow, uploaded)

        resp = await cli.post(f"{base_url}/prompt", json={"prompt": workflow, "client_id": client_id})
        resp.raise_for_status()
        prompt_id = resp.json().get("prompt_id")
        if not prompt_id:
            raise RuntimeError(f"ComfyUI no devolvió prompt_id: {resp.text[:300]}")

        for _ in range(360):
            import asyncio

            await asyncio.sleep(2)
            hist = await cli.get(f"{base_url}/history/{prompt_id}")
            if hist.status_code != 200 or not hist.json().get(prompt_id):
                continue
            data = hist.json()[prompt_id]
            outputs = data.get("outputs", {})
            url = _first_image_url(base_url, outputs)
            if url:
                return {
                    "image_url": url,
                    "message": "Listo",
                    "meta": {
                        "engine": "comfyui_illustration",
                        "prompt_id": prompt_id,
                        "fooocus_style_names": fooocus_style_names,
                    },
                }
            if data.get("status", {}).get("status_str") == "error":
                raise RuntimeError(f"ComfyUI error: {data.get('status', {}).get('messages')}")

    raise RuntimeError("Timeout esperando imagen illustration_styles en ComfyUI")


def _inject_workflow(
    wf: dict,
    positive: str,
    negative: str,
    style_names: list[str],
    width: int,
    height: int,
) -> None:
    import os

    ckpt = (os.environ.get("GENESIS_SDXL_CHECKPOINT") or "").strip()
    for node in wf.values():
        if not isinstance(node, dict):
            continue
        ct = node.get("class_type", "")
        inp = node.setdefault("inputs", {})
        if ct == "CheckpointLoaderSimple" and ckpt:
            inp["ckpt_name"] = ckpt
        if ct == "CLIPTextEncode":
            role = inp.pop("_genesis_role", None)
            if role == "positive":
                inp["text"] = positive
            elif role == "negative":
                inp["text"] = negative or "low quality"
        if ct == "easy stylesSelector":
            inp["positive"] = positive.split(",")[0] if positive else ""
            inp["negative"] = negative
            inp["select_styles"] = ",".join(style_names)
        if ct == "EmptyLatentImage":
            inp["width"] = width
            inp["height"] = height


def _inject_load_image(wf: dict, filename: str) -> None:
    for node in wf.values():
        if isinstance(node, dict) and node.get("class_type") == "LoadImage":
            node.setdefault("inputs", {})["image"] = filename
            return


def _first_image_url(base: str, outputs: dict) -> str:
    for node_out in outputs.values():
        for img in node_out.get("images") or []:
            fn = img.get("filename")
            sub = img.get("subfolder") or ""
            typ = img.get("type") or "output"
            if fn:
                return f"{base}/view?filename={fn}&subfolder={sub}&type={typ}"
    return ""
