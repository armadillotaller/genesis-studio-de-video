"""Live ReActor test against ComfyUI with unique upload names."""
import asyncio
import json
import uuid
from io import BytesIO
from pathlib import Path

import httpx
import numpy as np
from PIL import Image

BASE = "http://127.0.0.1:8188"
BACKEND = Path(__file__).resolve().parents[1]
base_img = BACKEND / "static/uploads/0eca7f4d7d404a9590939cd7b9163ee0.jpg"
ref_img = BACKEND / "static/uploads/9318d562c90041ffb7d6a6fbb19cc230.jpg"


async def upload(cli, path: Path, tag: str) -> str:
    name = f"test_{tag}_{uuid.uuid4().hex[:8]}{path.suffix}"
    with open(path, "rb") as f:
        r = await cli.post(
            f"{BASE}/upload/image",
            files={"image": (name, f, "application/octet-stream")},
            data={"overwrite": "true"},
        )
    r.raise_for_status()
    return r.json().get("name", name)


async def run(refine: bool = False) -> None:
    wf_name = (
        "identity_face_reactor_refine.json" if refine else "identity_face_reactor.json"
    )
    wf = json.loads((BACKEND / "workflows" / wf_name).read_text(encoding="utf-8"))
    wf.pop("_comment", None)
    async with httpx.AsyncClient(timeout=120) as cli:
        up1 = await upload(cli, base_img, "base")
        up2 = await upload(cli, ref_img, "ref")
        for node in wf.values():
            if node.get("class_type") != "LoadImage":
                continue
            title = (node.get("_meta", {}).get("title") or "").lower()
            if "face" in title or "ref" in title:
                node["inputs"]["image"] = up2
            else:
                node["inputs"]["image"] = up1
        for node in wf.values():
            if node.get("class_type") == "ReActorFaceSwap":
                node["inputs"]["input_faces_index"] = "0"
                node["inputs"]["source_faces_index"] = "0"
        for node in wf.values():
            if node.get("class_type") == "SaveImage":
                node["inputs"]["filename_prefix"] = f"test_reactor_{uuid.uuid4().hex[:6]}"
        r = await cli.post(f"{BASE}/prompt", json={"prompt": wf, "client_id": uuid.uuid4().hex})
        pid = r.json()["prompt_id"]
        print(f"  prompt_id={pid}")
        for _ in range(120):
            await asyncio.sleep(2)
            h = await cli.get(f"{BASE}/history/{pid}")
            if h.status_code != 200 or pid not in h.json():
                continue
            data = h.json()[pid]
            if not data.get("outputs"):
                continue
            st = data.get("status", {})
            cached = any(m[0] == "execution_cached" for m in st.get("messages", []))
            imgs = []
            for out in data["outputs"].values():
                imgs.extend(out.get("images") or [])
            if not imgs:
                continue
            fn = imgs[0]["filename"]
            url = f"{BASE}/view?filename={fn}&type=output"
            rr = await cli.get(url)
            im = Image.open(BytesIO(rr.content)).convert("RGB")
            arr = np.asarray(im, dtype=float)
            print(
                f"  refine={refine} cached={cached} size={im.size} "
                f"mean={arr.mean():.2f} file={fn}"
            )
            return
        print(f"  refine={refine} TIMEOUT")


async def main() -> None:
    print("=== no refine ===")
    await run(False)
    print("=== with refine ===")
    await run(True)


if __name__ == "__main__":
    asyncio.run(main())
