"""Convierte un workflow de ComfyUI (formato editor) a formato API usando /object_info.

Uso: python comfy_ui_to_api.py <workflow_ui.json> <salida_api.json> [http://127.0.0.1:8188]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import httpx

SKIP_TYPES = {"Note", "MarkdownNote", "Reroute", "PrimitiveNode", "GetNode", "SetNode", "Label (rgthree)"}
LINK_TYPES_HINT = {"INT", "FLOAT", "STRING", "BOOLEAN", "COMBO"}


def _is_widget(spec) -> bool:
    if not isinstance(spec, list) or not spec:
        return False
    kind = spec[0]
    return isinstance(kind, list) or kind in LINK_TYPES_HINT


def _seed_like(name: str, spec) -> bool:
    if not (isinstance(spec, list) and spec and spec[0] == "INT"):
        return False
    opts = spec[1] if len(spec) > 1 and isinstance(spec[1], dict) else {}
    return "seed" in name.lower() or bool(opts.get("control_after_generate"))


def convert(ui: dict, object_info: dict) -> tuple[dict, list[str]]:
    warnings: list[str] = []
    links = {}
    for link in ui.get("links", []):
        link_id, src, src_slot, dst, dst_slot = link[0], link[1], link[2], link[3], link[4]
        links[link_id] = (src, src_slot)

    nodes = {n["id"]: n for n in ui.get("nodes", [])}

    def resolve(src_id, slot):
        node = nodes.get(src_id)
        hops = 0
        while node and node.get("type") == "Reroute" and hops < 20:
            inp = (node.get("inputs") or [{}])[0]
            if inp.get("link") is None:
                return None
            src_id, slot = links[inp["link"]]
            node = nodes.get(src_id)
            hops += 1
        return [str(src_id), slot]

    api = {}
    for nid, node in nodes.items():
        ctype = node.get("type")
        if ctype in SKIP_TYPES or node.get("mode") in (2, 4):
            continue
        info = object_info.get(ctype)
        if not info:
            warnings.append(f"nodo sin object_info: {nid} {ctype}")
            continue
        spec = {**info["input"].get("required", {}), **info["input"].get("optional", {})}
        order = info.get("input_order") or {}
        names = list(order.get("required", [])) + list(order.get("optional", [])) or list(spec.keys())
        inputs = {}
        linked = {}
        for inp in node.get("inputs") or []:
            if inp.get("link") is not None and inp["link"] in links:
                ref = resolve(*links[inp["link"]])
                if ref:
                    linked[inp["name"]] = ref
        values = list(node.get("widgets_values") or []) if isinstance(node.get("widgets_values"), list) else []
        vi = 0
        for name in names:
            s = spec.get(name)
            if not _is_widget(s):
                if name in linked:
                    inputs[name] = linked[name]
                continue
            if name in linked:
                inputs[name] = linked[name]
                if vi < len(values):
                    vi += 1
                    if _seed_like(name, s) and vi < len(values) and isinstance(values[vi], str):
                        vi += 1
                continue
            if vi < len(values):
                inputs[name] = values[vi]
                vi += 1
                if _seed_like(name, s) and vi < len(values) and isinstance(values[vi], str):
                    vi += 1
        api[str(nid)] = {"class_type": ctype, "_meta": {"title": node.get("title") or ctype}, "inputs": inputs}
    return api, warnings


def main() -> None:
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    base = sys.argv[3] if len(sys.argv) > 3 else "http://127.0.0.1:8188"
    ui = json.loads(src.read_text(encoding="utf-8"))
    object_info = httpx.get(f"{base}/object_info", timeout=120).json()
    api, warnings = convert(ui, object_info)
    dst.write_text(json.dumps(api, indent=2, ensure_ascii=False), encoding="utf-8")
    for w in warnings:
        print("AVISO", w)
    print(f"{len(api)} nodos -> {dst}")


if __name__ == "__main__":
    main()
