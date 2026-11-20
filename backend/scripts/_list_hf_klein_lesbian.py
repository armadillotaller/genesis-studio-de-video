import json
from pathlib import Path

p = Path(
    r"C:\Users\info\.cursor\projects\d-ARMADILLO-VIDEO-STUDIO-genesis-studio-de-video"
    r"\agent-tools\01d4dad9-c3e9-4284-a819-0a47d8011d0b.txt"
)
data = json.loads(p.read_text(encoding="utf-8"))
ids = ("2392915", "402198", "2416142", "2252881", "952023", "2587687", "2440616")
lines = []
for item in data:
    path = item.get("path") or ""
    if any(i in path for i in ids):
        lines.append(f"{item.get('type')} {item.get('size', 0) // 1048576:5d} MB  {path}")
out = Path(__file__).with_name("_list_hf_ids.txt")
out.write_text("\n".join(lines), encoding="utf-8")
print(f"wrote {len(lines)}")
# also any path with kiss
kiss = [
    f"{item.get('size', 0) // 1048576:5d} MB  {item.get('path')}"
    for item in data
    if "kiss" in (item.get("path") or "").lower()
]
Path(__file__).with_name("_list_hf_kiss.txt").write_text("\n".join(kiss), encoding="utf-8")
print("kiss", len(kiss))
