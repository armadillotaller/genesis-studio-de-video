"""Galería de LoRAs: ficha, notas persistentes, miniatura subida y filtro por tarea."""
from __future__ import annotations

import sys
from io import BytesIO
from pathlib import Path

import pytest
from fastapi import APIRouter, FastAPI
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import lora_gallery  # noqa: E402
from routes.lora_gallery import register_lora_gallery_routes  # noqa: E402

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 32

NAMES = [
    "klein\\Klein_Pene_Trans.safetensors",
    "Penetrans.safetensors",
    "Genesis_Nude.safetensors",
    "Espiritu_Gamban.safetensors",
    "styles/engraving_style.safetensors",
    "characters/lara_character.safetensors",
    "Photo_Realism_Detail.safetensors",
    "wan_motion.safetensors",
    "mystery_thing.safetensors",
]


@pytest.fixture(autouse=True)
def isolated_gallery(tmp_path, monkeypatch):
    monkeypatch.setattr(lora_gallery, "GALLERY_DIR", tmp_path / "g")
    monkeypatch.setattr(lora_gallery, "NOTES_FILE", tmp_path / "g" / "notes.json")
    monkeypatch.setattr(lora_gallery, "PREVIEWS_DIR", tmp_path / "g" / "previews")


@pytest.fixture()
def client():
    app = FastAPI()
    api = APIRouter(prefix="/api")

    async def names():
        return list(NAMES)

    register_lora_gallery_routes(api, list_lora_names=names, comfy_base_url=lambda: "")
    app.include_router(api)
    return TestClient(app)


def kinds_of(name):
    return lora_gallery.describe_lora(name)["kinds"]


def test_infer_kinds_from_names():
    assert "klein" in kinds_of("klein\\Klein_Pene_Trans.safetensors")
    assert "adulto" in kinds_of("klein\\Klein_Pene_Trans.safetensors")
    assert "adulto" in kinds_of("Penetrans.safetensors")
    assert "adulto" in kinds_of("Genesis_Nude.safetensors")
    assert "adulto" in kinds_of("Espiritu_Gamban.safetensors")
    assert "ilustracion" in kinds_of("styles/engraving_style.safetensors")
    assert "personaje" in kinds_of("characters/lara_character.safetensors")
    assert kinds_of("mystery_thing.safetensors") == ["general"]
    assert kinds_of("wan_motion.safetensors") == ["video"]


def test_short_words_need_whole_token():
    # "pink" contiene "ink" pero no es una LoRA de tinta
    assert "ilustracion" not in kinds_of("pink_dress_lighting.safetensors")


def names_for(client, **params):
    r = client.get("/api/loras/gallery", params=params)
    assert r.status_code == 200
    body = r.json()
    return {i["name"] for i in body["items"]}, body


def test_illustration_hides_explicit_and_photo_only(client):
    shown, body = names_for(client, objetivo="ilustracion")
    assert "styles/engraving_style.safetensors" in shown
    assert "characters/lara_character.safetensors" in shown
    assert "mystery_thing.safetensors" in shown
    assert "Genesis_Nude.safetensors" not in shown
    assert "klein\\Klein_Pene_Trans.safetensors" not in shown
    assert "wan_motion.safetensors" not in shown
    hidden = {h["name"]: h["reason"] for h in body["hidden"]}
    assert "explícito" in hidden["Genesis_Nude.safetensors"]


def test_photo_hides_illustration_and_adult(client):
    shown, _ = names_for(client, objetivo="foto")
    assert "Photo_Realism_Detail.safetensors" in shown
    assert "characters/lara_character.safetensors" in shown
    assert "styles/engraving_style.safetensors" not in shown
    assert "Penetrans.safetensors" not in shown


def test_environment_has_no_character_or_adult(client):
    shown, _ = names_for(client, objetivo="foto", foto_tipo="entorno")
    assert "characters/lara_character.safetensors" not in shown
    assert "Photo_Realism_Detail.safetensors" in shown


def test_explicit_modes_show_adult_loras(client):
    for params in ({"objetivo": "desnudo"}, {"objetivo": "foto", "foto_tipo": "x"}):
        shown, body = names_for(client, **params)
        assert body["mode"] == "adulto"
        assert "klein\\Klein_Pene_Trans.safetensors" in shown
        assert "Penetrans.safetensors" in shown
        assert "Genesis_Nude.safetensors" in shown
        assert "styles/engraving_style.safetensors" not in shown


def test_without_objective_returns_everything(client):
    body = client.get("/api/loras/gallery").json()
    assert len(body["items"]) == len(NAMES)
    assert body["hidden"] == []


def test_manual_kind_overrides_guess(client):
    r = client.put("/api/loras/notes", json={"name": "mystery_thing.safetensors", "kinds": ["adulto"]})
    assert r.status_code == 200
    shown, _ = names_for(client, objetivo="ilustracion")
    assert "mystery_thing.safetensors" not in shown
    shown, _ = names_for(client, objetivo="desnudo")
    assert "mystery_thing.safetensors" in shown


def test_note_persists_and_reaches_card(client):
    client.put("/api/loras/notes", json={"name": "klein\\Klein_Pene_Trans.safetensors",
                                          "label": "Klein Trans", "description": "Cambia el cuerpo."})
    _, body = names_for(client, objetivo="desnudo")
    card = next(i for i in body["items"] if i["name"].endswith("Klein_Pene_Trans.safetensors"))
    assert card["label"] == "Klein Trans"
    assert card["description"] == "Cambia el cuerpo."
    assert card["description_source"] == "usuario"


def test_uploaded_preview_is_served_and_removable(client):
    name = "Penetrans.safetensors"
    r = client.post("/api/loras/preview-upload", data={"name": name}, files={"file": ("x.png", BytesIO(PNG), "image/png")})
    assert r.status_code == 200
    thumb = client.get("/api/loras/thumb", params={"name": name})
    assert thumb.status_code == 200 and thumb.content == PNG
    _, body = names_for(client, objetivo="desnudo")
    card = next(i for i in body["items"] if i["name"] == name)
    assert card["has_custom_preview"] and card["thumb_source"] == "subida"
    assert client.delete("/api/loras/preview-upload", params={"name": name}).json()["removed"] is True
    assert client.get("/api/loras/thumb", params={"name": name}).status_code == 404


def test_preview_rejects_non_images(client):
    r = client.post("/api/loras/preview-upload", data={"name": "a.safetensors"},
                    files={"file": ("x.png", BytesIO(b"not an image"), "image/png")})
    assert r.status_code == 400


def test_album_hides_pose_only_loras():
    ok, reason = lora_gallery.is_compatible(["pose"], objetivo="foto", serie="pose_gallery")
    assert not ok and "álbum" in reason
    assert lora_gallery.is_compatible(["pose"], objetivo="foto", serie="una")[0]
