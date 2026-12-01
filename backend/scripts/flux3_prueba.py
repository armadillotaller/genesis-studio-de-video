"""Prueba aislada de FLUX 3 Image Klein en el ComfyUI experimental.

Habla con el puerto 8189. No cambia menús, motores ni la instalación de trabajo.
Si una imagen ya está en revisiones/flux3, no la repite.
"""
from __future__ import annotations

import asyncio
import ctypes
import json
import shutil
import subprocess
import sys
import threading
import time
import uuid
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "backend"))

import menu_director  # noqa: E402
import ollama_bridge  # noqa: E402

COMFY = "http://127.0.0.1:8189"
TRABAJO = "http://127.0.0.1:8188"
PLANTILLAS = Path(r"D:\ComfyUI_FLUX3\venv\Lib\site-packages\comfyui_workflow_templates_json\templates")
ENTRADA = Path(r"D:\ComfyUI_FLUX3\input")
SALIDA = Path(r"D:\ComfyUI_FLUX3\output")
REV = RAIZ / "revisiones" / "flux3"
UNET = "flux3-image-klein-int8-convrot.safetensors"
CLIP = "qwen3vl_4b_int8_convrot.safetensors"
AMPLIADOR = "qwen3.5_9b_flux3_prompt_upsampler_w4a8.safetensors"
PESOS = {
    Path(r"D:\ComfyUI_FLUX3\models\diffusion_models") / UNET: 5827874779,
    Path(r"D:\ComfyUI_FLUX3\models\text_encoders") / CLIP: 4858559240,
    Path(r"D:\ComfyUI_FLUX3\models\text_encoders") / AMPLIADOR: 6724090780,
}
RETRATO = RAIZ / "backend" / "static" / "uploads" / "3608dce2b7ed46fdaa2077e2821991f0_facecrop.jpg"
PESQUERO = RAIZ / "backend" / "static" / "uploads" / "sculptor_0df88cf0-4bd2-4bfc-9769-08190e2cb4cc.png"

FRASES = {
    "retrato": "Retrato fotográfico realista de una mujer de unos cuarenta años, con la luz de una ventana y un fondo sencillo. Mira a la cámara.",
    "paisaje": "Fotografía documental de un puerto pesquero al amanecer, con barcas azules y un faro de franjas rojas y blancas.",
    "historica": "Fotografía histórica de 1910 de una calle de un pueblo español, en blanco y negro, con gente vestida de la época.",
    "carboncillo": "Transforma esta fotografía en un dibujo al carboncillo, con el trazo visible y el grano del papel.",
    "acuarela": "Transforma esta fotografía en una acuarela, con lavados transparentes y la textura del papel.",
    "fondo": "Cambia el fondo por el interior de una biblioteca antigua. Conserva el rostro, el pelo y el colgante.",
    "local": "Cambia solo el cielo por un cielo de tormenta. Deja el barco, el faro y el muelle como están.",
    "refs": "Coloca a la persona de la primera imagen en el muelle de la segunda, delante del faro. Conserva su rostro, su pelo y su colgante.",
    "biblioteca": "La misma persona, en una biblioteca antigua. Conserva el rostro, el pelo y el colgante.",
    "mercado": "La misma persona, en un mercado al aire libre. Conserva el rostro, el pelo y el colgante.",
    "cajas": (
        "Full-color outdoor photograph of a fishing harbor at dawn. "
        "The water and the dock fill the frame <obj_1>. "
        "On the left, a blue fishing boat <obj_2>. "
        "On the right, a lighthouse with red and white horizontal stripes <obj_3>."
    ),
}
CAJAS = [
    {"type": "obj", "bbox": [0, 0, 1000, 1000], "desc": "harbor water and a wooden dock at dawn"},
    {"type": "obj", "bbox": [280, 40, 920, 460], "desc": "a blue fishing boat"},
    {"type": "obj", "bbox": [80, 560, 920, 960], "desc": "a lighthouse with red and white horizontal stripes"},
]


def caso(nombre, frase, tipo, variante, semilla, fotos=()):
    return {
        "nombre": nombre,
        "frase": frase,
        "tipo": tipo,
        "variante": variante,
        "semilla": semilla,
        "fotos": list(fotos),
    }


CASOS = [
    caso("01_retrato_A", "retrato", "t2i", "A", 3001),
    caso("01b_retrato_A_seguido", "retrato", "t2i", "A", 3001),
    caso("02_paisaje_A", "paisaje", "t2i", "A", 3002),
    caso("03_historica_A", "historica", "t2i", "A", 3003),
    caso("04_carboncillo_A", "carboncillo", "edit", "A", 3004, ["pesquero.png"]),
    caso("05_acuarela_A", "acuarela", "edit", "A", 3005, ["pesquero.png"]),
    caso("06_fondo_A", "fondo", "edit", "A", 3006, ["retrato.jpg"]),
    caso("07_local_A", "local", "edit", "A", 3007, ["pesquero.png"]),
    caso("08_referencias_A", "refs", "edit", "A", 3008, ["retrato.jpg", "pesquero.png"]),
    caso("09_biblioteca_A", "biblioteca", "edit", "A", 3009, ["retrato.jpg"]),
    caso("09_mercado_A", "mercado", "edit", "A", 3010, ["retrato.jpg"]),
    caso("10_regiones", "cajas", "t2i", "cajas", 3011),
    caso("01_retrato_B", "retrato", "t2i", "B", 3001),
    caso("01_retrato_C", "retrato", "t2i", "C", 3001),
    caso("04_carboncillo_B", "carboncillo", "edit", "B", 3004, ["pesquero.png"]),
    caso("04_carboncillo_C", "carboncillo", "edit", "C", 3004, ["pesquero.png"]),
    caso("06_fondo_B", "fondo", "edit", "B", 3006, ["retrato.jpg"]),
    caso("06_fondo_C", "fondo", "edit", "C", 3006, ["retrato.jpg"]),
    caso("01c_retrato_A_otra", "retrato", "t2i", "A", 3012),
    caso("01d_retrato_A_otra", "retrato", "t2i", "A", 3013),
]


class Memoria(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def ram_libre_mib() -> int:
    estado = Memoria()
    estado.dwLength = ctypes.sizeof(estado)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(estado))
    return int(estado.ullAvailPhys / (1024 * 1024))


def indice_5060() -> str:
    texto = subprocess.check_output(
        ["nvidia-smi", "--query-gpu=index,name", "--format=csv,noheader"],
        text=True,
    )
    for linea in texto.splitlines():
        if "5060" in linea:
            return linea.split(",")[0].strip()
    raise RuntimeError("No aparece la RTX 5060 Ti en nvidia-smi.")


def vram_mib(indice: str) -> int:
    texto = subprocess.check_output(
        ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits", "-i", indice],
        text=True,
    )
    return int(texto.strip().splitlines()[0])


def pedir(url: str, metodo: str = "GET", cuerpo: dict | None = None, espera: float = 30):
    datos = None if cuerpo is None else json.dumps(cuerpo).encode()
    req = urllib.request.Request(url, data=datos, method=metodo)
    if datos is not None:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=espera) as resp:
        crudo = resp.read()
    if not crudo:
        return {}
    return json.loads(crudo.decode())


def sistema_oficial(nombre: str) -> str:
    data = json.loads((PLANTILLAS / nombre).read_text(encoding="utf-8"))
    hallados: list[str] = []

    def recorrer(obj):
        if isinstance(obj, dict):
            valor = (obj.get("widgets_values_named") or {}).get("value")
            if isinstance(valor, str) and valor.startswith("You are the prompt upsampler"):
                hallados.append(valor)
            for pieza in obj.values():
                recorrer(pieza)
        elif isinstance(obj, list):
            for pieza in obj:
                recorrer(pieza)

    recorrer(data)
    if not hallados:
        raise RuntimeError(f"La plantilla {nombre} no trae el ampliador oficial.")
    return hallados[0]


def muestrear(indice: str, parar: threading.Event, pico: dict):
    while not parar.is_set():
        try:
            pico["vram"] = max(pico["vram"], vram_mib(indice))
            pico["ram_libre"] = min(pico["ram_libre"], ram_libre_mib())
        except (OSError, ValueError, subprocess.CalledProcessError):
            pass
        parar.wait(2)


def medidas(path: Path) -> tuple[int, int]:
    data = path.read_bytes()
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        import struct
        ancho, alto = struct.unpack(">II", data[16:24])
        return int(ancho), int(alto)
    if data[:2] == b"\xff\xd8":
        from struct import unpack
        i = 2
        while i < len(data) - 8:
            if data[i] != 0xFF:
                break
            marca = data[i + 1]
            largo = unpack(">H", data[i + 2:i + 4])[0]
            if marca in (0xC0, 0xC1, 0xC2):
                alto, ancho = unpack(">HH", data[i + 5:i + 9])
                return int(ancho), int(alto)
            i += 2 + largo
    return 0, 0


def ampliar_entradas(gen: dict, presencia: float) -> dict:
    gen.update({
        "max_length": 3584,
        "sampling_mode": "on",
        "sampling_mode.temperature": 1,
        "sampling_mode.top_k": 1,
        "sampling_mode.top_p": 0.95,
        "sampling_mode.min_p": 0,
        "sampling_mode.repetition_penalty": 1.05,
        "sampling_mode.seed": 0,
        "sampling_mode.presence_penalty": presencia,
        "thinking": False,
        "use_default_template": True,
        "mtp": "off",
    })
    return gen


def grafo(item: dict, texto: str, ampliar: bool, sistema: str) -> dict:
    g: dict = {
        "unet": {"class_type": "UNETLoader", "inputs": {"unet_name": UNET, "weight_dtype": "default"}},
        "clip": {"class_type": "CLIPLoader", "inputs": {"clip_name": CLIP, "type": "flux3", "device": "default"}},
        "vae": {"class_type": "VAELoader", "inputs": {"vae_name": "flux2-vae.safetensors"}},
    }
    caption = texto
    if ampliar:
        presencia = 1.5 if item["tipo"] == "t2i" else 0
        gen = {
            "clip": ["up", 0],
            "prompt": texto,
            "system_prompt": sistema,
        }
        if item["fotos"]:
            g["lote"] = {"class_type": "BatchImagesNode", "inputs": {}}
            for i, _foto in enumerate(item["fotos"]):
                g["lote"]["inputs"][f"images.image{i}"] = [f"foto{i}", 0]
            gen["image"] = ["lote", 0]
        g["up"] = {"class_type": "CLIPLoader", "inputs": {"clip_name": AMPLIADOR, "type": "flux3", "device": "default"}}
        g["gen"] = {"class_type": "TextGenerate", "inputs": ampliar_entradas(gen, presencia)}
        g["texto"] = {"class_type": "SaveText", "inputs": {
            "text": ["gen", 0],
            "filename_prefix": f"flux3/{item['nombre']}_caption",
            "format": "txt",
        }}
        caption = ["gen", 0]
    if item["variante"] == "cajas":
        # Misma lista que escribe Flux3LayoutPrompt. El lienzo oficial exige un
        # enlace que esta API no puede rellenar, así que el texto sale ya compuesto.
        filas = [
            {"id": f"obj_{i + 1}", "bbox": el["bbox"], "desc": el["desc"]}
            for i, el in enumerate(CAJAS)
        ]
        caption = f"{texto.rstrip()} {json.dumps(filas, ensure_ascii=False)}"
    g["pos"] = {"class_type": "CLIPTextEncode", "inputs": {"clip": ["clip", 0], "text": caption}}
    if item["tipo"] == "t2i":
        g["neg"] = {"class_type": "CLIPTextEncode", "inputs": {"clip": ["clip", 0], "text": ""}}
        g["latente"] = {"class_type": "EmptyFlux2LatentImage", "inputs": {"width": 1024, "height": 1024, "batch_size": 1}}
        positivo, negativo, latente = ["pos", 0], ["neg", 0], ["latente", 0]
        pasos, muestreador = 15, "er_sde"
    else:
        g["cero"] = {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["pos", 0]}}
        ref = {
            "positive": ["pos", 0],
            "negative": ["cero", 0],
            "vae": ["vae", 0],
            "resolution": "resize",
            "resolution.megapixels": 1,
        }
        for i, foto in enumerate(item["fotos"]):
            g[f"foto{i}"] = {"class_type": "LoadImage", "inputs": {"image": foto}}
            ref[f"images.image{i}"] = [f"foto{i}", 0]
        g["ref"] = {"class_type": "ReferenceMultiLatent", "inputs": ref}
        positivo, negativo, latente = ["ref", 0], ["ref", 1], ["ref", 2]
        pasos, muestreador = 16, "euler"
    g["ks"] = {"class_type": "KSampler", "inputs": {
        "model": ["unet", 0],
        "positive": positivo,
        "negative": negativo,
        "latent_image": latente,
        "seed": item["semilla"],
        "steps": pasos,
        "cfg": 1,
        "sampler_name": muestreador,
        "scheduler": "simple",
        "denoise": 1,
    }}
    g["dec"] = {"class_type": "VAEDecode", "inputs": {"samples": ["ks", 0], "vae": ["vae", 0]}}
    g["save"] = {"class_type": "SaveImage", "inputs": {"images": ["dec", 0], "filename_prefix": f"flux3/{item['nombre']}"}}
    return g


def generar(item: dict, texto: str, ampliar: bool, sistema: str, indice: str) -> dict:
    destino = REV / f"{item['nombre']}.png"
    if destino.is_file() and destino.stat().st_size > 10000:
        ancho, alto = medidas(destino)
        return {"nombre": item["nombre"], "estado": "ya_estaba", "archivo": destino.name, "ancho": ancho, "alto": alto}
    cuerpo = {"prompt": grafo(item, texto, ampliar, sistema), "client_id": str(uuid.uuid4())}
    try:
        alta = pedir(f"{COMFY}/prompt", "POST", cuerpo, espera=60)
    except urllib.error.HTTPError as exc:
        detalle = exc.read().decode(errors="replace")[:2000]
        return {"nombre": item["nombre"], "estado": "rechazado", "detalle": detalle}
    if alta.get("node_errors"):
        return {"nombre": item["nombre"], "estado": "rechazado", "detalle": json.dumps(alta["node_errors"])[:2000]}
    prompt_id = alta.get("prompt_id")
    if not prompt_id:
        return {"nombre": item["nombre"], "estado": "rechazado", "detalle": json.dumps(alta)[:2000]}
    pico = {"vram": 0, "ram_libre": ram_libre_mib()}
    parar = threading.Event()
    hilo = threading.Thread(target=muestrear, args=(indice, parar, pico), daemon=True)
    hilo.start()
    t0 = time.perf_counter()
    historial = {}
    try:
        while time.perf_counter() - t0 < 1200:
            try:
                historial = pedir(f"{COMFY}/history/{prompt_id}", espera=20)
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
                historial = {}
            if prompt_id in historial:
                break
            time.sleep(2)
        else:
            try:
                pedir(f"{COMFY}/interrupt", "POST", espera=20)
            except urllib.error.URLError:
                pass
            return {
                "nombre": item["nombre"],
                "estado": "tiempo",
                "segundos": round(time.perf_counter() - t0, 1),
                "vram_mib": pico["vram"],
                "ram_libre_min_mib": pico["ram_libre"],
            }
    finally:
        parar.set()
        hilo.join(timeout=3)
    info = historial[prompt_id]
    estado = ((info.get("status") or {}).get("status_str")) or "desconocido"
    segundos = round(time.perf_counter() - t0, 1)
    fila = {
        "nombre": item["nombre"],
        "estado": estado,
        "segundos": segundos,
        "vram_mib": pico["vram"],
        "ram_libre_min_mib": pico["ram_libre"],
        "texto_enviado": texto,
    }
    mensajes = (info.get("status") or {}).get("messages") or []
    if estado != "success":
        fila["detalle"] = json.dumps(mensajes, ensure_ascii=False)[:2000]
        return fila
    imagenes = ((info.get("outputs") or {}).get("save") or {}).get("images") or []
    if not imagenes:
        fila["estado"] = "sin_imagen"
        return fila
    origen = SALIDA / imagenes[0].get("subfolder", "") / imagenes[0]["filename"]
    if not origen.is_file():
        fila["estado"] = "sin_archivo"
        fila["detalle"] = str(origen)
        return fila
    shutil.copy2(origen, destino)
    ancho, alto = medidas(destino)
    fila["archivo"] = destino.name
    fila["ancho"] = ancho
    fila["alto"] = alto
    textos = ((info.get("outputs") or {}).get("texto") or {}).get("text") or []
    if textos:
        caption = textos[0]
        (REV / f"{item['nombre']}_caption.txt").write_text(caption, encoding="utf-8")
        fila["caption"] = caption
    return fila


def orden_del_director(frase: str, hay_foto: bool) -> dict:
    try:
        plan = asyncio.run(menu_director.pedir_ordenes(
            menu="crear",
            texto=frase,
            cantidad=1,
            hay_foto=hay_foto,
            intento="",
            estilo="",
        ))
    except Exception as exc:
        return {"ok": False, "detalle": str(exc)}
    ordenes = plan.get("ordenes") or []
    if not ordenes:
        return {"ok": False, "detalle": "El director no escribió una orden."}
    return {
        "ok": True,
        "orden": ordenes[0],
        "lugar": plan.get("lugar"),
        "modelo": plan.get("modelo"),
        "resumen": plan.get("resumen"),
    }


def cola_vacia(url: str) -> bool:
    try:
        cola = pedir(f"{url}/queue", espera=8)
    except urllib.error.URLError:
        return False
    return not (cola.get("queue_running") or cola.get("queue_pending"))


def main() -> None:
    faltan = [str(path.name) for path, tam in PESOS.items() if not path.is_file() or path.stat().st_size != tam]
    if faltan:
        raise SystemExit("Faltan pesos: " + ", ".join(faltan))
    REV.mkdir(parents=True, exist_ok=True)
    (REV / "originales").mkdir(exist_ok=True)
    ENTRADA.mkdir(parents=True, exist_ok=True)
    shutil.copy2(RETRATO, ENTRADA / "retrato.jpg")
    shutil.copy2(PESQUERO, ENTRADA / "pesquero.png")
    shutil.copy2(RETRATO, REV / "originales" / "retrato.jpg")
    shutil.copy2(PESQUERO, REV / "originales" / "pesquero.png")
    sistema_t2i = sistema_oficial("image_flux3_klein_distilled_t2i.json")
    sistema_edit = sistema_oficial("image_flux3_klein_distilled_image_edit.json")
    directores: dict[str, dict] = {}
    for item in CASOS:
        if item["variante"] not in ("B", "C") or item["frase"] in directores:
            continue
        print(f"DIRECTOR {item['frase']}", flush=True)
        directores[item["frase"]] = orden_del_director(FRASES[item["frase"]], bool(item["fotos"]))
        print(json.dumps(directores[item["frase"]], ensure_ascii=False)[:500], flush=True)
    try:
        asyncio.run(ollama_bridge.release_loaded_models())
    except Exception as exc:
        print(f"AVISO ollama {exc}", flush=True)
    if cola_vacia(TRABAJO):
        try:
            pedir(f"{TRABAJO}/free", "POST", {"unload_models": True, "free_memory": True}, espera=30)
            print("VRAM de la instalación de trabajo liberada", flush=True)
        except urllib.error.URLError as exc:
            print(f"AVISO free {exc}", flush=True)
    else:
        print("La instalación de trabajo tiene cola. No se le pide que suelte modelos.", flush=True)
    indice = indice_5060()
    filas = []
    for item in CASOS:
        variante = item["variante"]
        frase = FRASES[item["frase"]]
        if variante in ("B", "C"):
            lectura = directores.get(item["frase"]) or {}
            if not lectura.get("ok"):
                filas.append({
                    "nombre": item["nombre"],
                    "estado": "sin_director",
                    "detalle": lectura.get("detalle", ""),
                    "frase": frase,
                })
                print(f"SIN_DIRECTOR {item['nombre']}", flush=True)
                continue
            texto = lectura["orden"]
        else:
            texto = frase
        ampliar = variante in ("A", "C")
        sistema = sistema_t2i if item["tipo"] == "t2i" else sistema_edit
        print(f"GEN {item['nombre']}", flush=True)
        fila = generar(item, texto, ampliar, sistema, indice)
        fila["variante"] = variante
        fila["frase"] = frase
        fila["semilla"] = item["semilla"]
        if variante in ("B", "C"):
            fila["director"] = directores.get(item["frase"])
        filas.append(fila)
        print(f"{fila.get('estado')} {item['nombre']} {fila.get('segundos')}s vram {fila.get('vram_mib')}", flush=True)
        (REV / "informe.json").write_text(json.dumps({
            "comfy": COMFY,
            "pasos_t2i": 15,
            "muestreador_t2i": "er_sde",
            "pasos_edit": 16,
            "muestreador_edit": "euler",
            "cfg": 1,
            "directores": directores,
            "casos": filas,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        pedir(f"{COMFY}/free", "POST", {"unload_models": True, "free_memory": True}, espera=60)
    except urllib.error.URLError:
        pass
    print("PRUEBA_TERMINADA", flush=True)


if __name__ == "__main__":
    main()
