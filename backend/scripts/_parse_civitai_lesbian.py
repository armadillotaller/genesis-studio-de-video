import json
from pathlib import Path

p = Path(
    r"C:\Users\info\.cursor\projects\d-ARMADILLO-VIDEO-STUDIO-genesis-studio-de-video"
    r"\agent-tools\40221231-6757-4271-a96f-7025c935fb66.txt"
)
data = json.loads(p.read_text(encoding="utf-8"))
items = data.get("items") or data
if isinstance(data, dict):
    items = data.get("items") or []
lines = []
for m in items:
    name = m.get("name")
    mid = m.get("id")
    versions = m.get("modelVersions") or []
    for v in versions[:3]:
        base = v.get("baseModel")
        vid = v.get("id")
        files = v.get("files") or []
        fname = files[0]["name"] if files else "?"
        size = (files[0].get("sizeKB") or 0) / 1024 if files else 0
        lines.append(f"{mid}/{vid}  {base}  {size:.0f}MB  {name}  | {fname}")
out = Path(__file__).with_name("_civitai_lesbian.txt")
out.write_text("\n".join(lines), encoding="utf-8")
print("models", len(items), "lines", len(lines))
