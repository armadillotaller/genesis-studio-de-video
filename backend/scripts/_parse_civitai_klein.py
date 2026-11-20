import json
from pathlib import Path

files = [
    Path(r"C:\Users\info\.cursor\projects\d-ARMADILLO-VIDEO-STUDIO-genesis-studio-de-video\agent-tools\9a21fe5e-bde0-43fa-be57-284b7184a8b4.txt"),
    Path(r"C:\Users\info\.cursor\projects\d-ARMADILLO-VIDEO-STUDIO-genesis-studio-de-video\agent-tools\6312186c-a1ba-4395-a272-e267a984a3eb.txt"),
    Path(r"C:\Users\info\.cursor\projects\d-ARMADILLO-VIDEO-STUDIO-genesis-studio-de-video\agent-tools\40221231-6757-4271-a96f-7025c935fb66.txt"),
]
lines = []
for p in files:
    data = json.loads(p.read_text(encoding="utf-8"))
    for m in data.get("items") or []:
        name = m.get("name")
        mid = m.get("id")
        for v in m.get("modelVersions") or []:
            base = (v.get("baseModel") or "")
            if "klein" not in base.lower() and "klein" not in name.lower():
                continue
            vid = v.get("id")
            files_v = v.get("files") or []
            fname = files_v[0]["name"] if files_v else "?"
            size = (files_v[0].get("sizeKB") or 0) / 1024 if files_v else 0
            dl = (files_v[0].get("downloadUrl") if files_v else "") or ""
            lines.append(f"{mid}/{vid} | {base} | {size:.0f}MB | {name} | {fname} | {dl}")
out = Path(__file__).with_name("_civitai_klein.txt")
out.write_text("\n".join(lines), encoding="utf-8")
print(len(lines))
