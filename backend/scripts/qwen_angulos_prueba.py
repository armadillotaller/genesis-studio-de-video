"""Prueba experimental de Qwen Image Edit 2511. No cambia el menú de cámara.

Uso, desde backend:
    python scripts/qwen_angulos_prueba.py
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

from PIL import Image

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from qwen_angulos import (  # noqa: E402
    ARCHIVOS,
    es_falta_de_memoria,
    frase_angulo,
    medida,
    preparar_workflow,
)

COMFY = "http://127.0.0.1:8188"
OLLAMA = "http://127.0.0.1:11434"
INPUT = Path(r"D:\ComfyUI_Portable\ComfyUI\input")
OUTPUT = Path(r"D:\ComfyUI_Portable\ComfyUI\output")
REPO = BACKEND.parent
REV = REPO / "revisiones" / "qwen_angulos"
ORIG = REV / "originales"
UPLOADS = BACKEND / "static" / "uploads"

RETRATO = UPLOADS / "3608dce2b7ed46fdaa2077e2821991f0_facecrop.jpg"
BARCO = UPLOADS / "sculptor_0df88cf0-4bd2-4bfc-9769-08190e2cb4cc.png"
LAMINA = UPLOADS / "c667a05a458247ebbbf459d2316ee1d8.png"
# La bandolera ocupa la esquina inferior derecha de la lámina del personaje.
RECORTE_OBJETO = (1260, 800, 1536, 1024)

VISTAS = (
    ("frontal", 0, 0, "medium"),
    ("lateral", 270, 0, "medium"),
    ("tres_cuartos", 45, 0, "medium"),
    ("posterior", 180, 0, "medium"),
    ("picado", 0, 60, "medium"),
    ("contrapicado", 0, -30, "medium"),
    ("primer_plano", 0, 0, "close_up"),
    ("plano_general", 0, 0, "wide"),
)
LADO_INICIAL = 768
SEMILLA = 2511


class Medidor(threading.Thread):
    def __init__(self) -> None:
        super().__init__(daemon=True)
        self.pico = 0
        self.actual = 0
        self.pico_tramo = 0
        self.ram_libre_min = 10**9
        self._parar = threading.Event()

    def run(self) -> None:
        while not self._parar.wait(2.0):
            usada, libre = muestra()
            if usada is None:
                continue
            self.actual = usada
            self.pico = max(self.pico, usada)
            self.pico_tramo = max(self.pico_tramo, usada)
            if libre is not None:
                self.ram_libre_min = min(self.ram_libre_min, libre)

    def tramo(self) -> None:
        self.pico_tramo = self.actual

    def cerrar(self) -> None:
        self._parar.set()


def muestra() -> tuple[int | None, int | None]:
    import subprocess

    try:
        texto = subprocess.check_output(
            [
                "nvidia-smi",
                "-i",
                "1",
                "--query-gpu=memory.used",
                "--format=csv,noheader,nounits",
            ],
            text=True,
            timeout=8,
        )
        usada = int(texto.strip().splitlines()[0])
    except (OSError, subprocess.SubprocessError, ValueError):
        usada = None
    libre = None
    try:
        import ctypes

        class Estado(ctypes.Structure):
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

        estado = Estado()
        estado.dwLength = ctypes.sizeof(Estado)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(estado))
        libre = int(estado.ullAvailPhys / (1024 * 1024))
    except (AttributeError, OSError):
        libre = None
    return usada, libre


def _json(url: str, metodo: str = "GET", cuerpo: dict | None = None, timeout: float = 20) -> dict:
    datos = None if cuerpo is None else json.dumps(cuerpo).encode("utf-8")
    req = urllib.request.Request(url, data=datos, method=metodo)
    if datos is not None:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        crudo = resp.read().decode("utf-8")
    return json.loads(crudo) if crudo else {}


def liberar() -> None:
    try:
        lista = _json(f"{OLLAMA}/api/ps", timeout=8)
        for fila in lista.get("models") or []:
            nombre = str(fila.get("name") or fila.get("model") or "")
            if nombre:
                _json(
                    f"{OLLAMA}/api/generate",
                    "POST",
                    {"model": nombre, "keep_alive": 0, "prompt": ""},
                    timeout=30,
                )
                print(f"Ollama suelta {nombre}", flush=True)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        print("Ollama no estaba cargado", flush=True)
    try:
        _json(f"{COMFY}/interrupt", "POST", {}, timeout=8)
    except (urllib.error.URLError, TimeoutError):
        pass
    try:
        _json(f"{COMFY}/free", "POST", {"unload_models": True, "free_memory": True}, timeout=20)
        print("ComfyUI suelta los modelos", flush=True)
    except (urllib.error.URLError, TimeoutError) as exc:
        print(f"No se pudo pedir memoria a ComfyUI: {exc}", flush=True)
    time.sleep(5)


def sha256_archivo(ruta: Path) -> str:
    huella = hashlib.sha256()
    with ruta.open("rb") as fichero:
        for bloque in iter(lambda: fichero.read(8 * 1024 * 1024), b""):
            huella.update(bloque)
    return huella.hexdigest()


def esperar_archivos() -> list[dict]:
    informe = []
    while True:
        pendientes = []
        for item in ARCHIVOS:
            tam = item["ruta"].stat().st_size if item["ruta"].is_file() else 0
            if tam != item["size"]:
                pendientes.append(f"{item['ruta'].name} {tam}/{item['size']}")
        if not pendientes:
            break
        print("esperando descarga: " + "; ".join(pendientes), flush=True)
        time.sleep(20)
    for item in ARCHIVOS:
        print(f"hash {item['ruta'].name}", flush=True)
        huella = sha256_archivo(item["ruta"])
        if huella != item["sha256"]:
            raise SystemExit(f"SHA-256 distinto en {item['ruta'].name}: {huella}")
        informe.append(
            {
                "papel": item["papel"],
                "repo": item["repo"],
                "licencia": item["licencia"],
                "archivo": item["ruta"].name,
                "bytes": item["size"],
                "sha256": huella,
            }
        )
        print(f"integro {item['ruta'].name}", flush=True)
    return informe


def preparar_originales() -> list[dict]:
    ORIG.mkdir(parents=True, exist_ok=True)
    INPUT.mkdir(parents=True, exist_ok=True)
    objeto = ORIG / "02_objeto_bandolera.png"
    with Image.open(LAMINA) as lamina:
        lamina.crop(RECORTE_OBJETO).save(objeto)
    pares = (
        ("retrato", RETRATO, ORIG / "01_retrato.jpg", "qwen_angulo_retrato.jpg"),
        ("objeto", objeto, objeto, "qwen_angulo_objeto.png"),
        ("pesquero", BARCO, ORIG / "03_pesquero.png", "qwen_angulo_pesquero.png"),
    )
    casos = []
    for clave, origen, copia, nombre_comfy in pares:
        if clave != "objeto":
            shutil.copyfile(origen, copia)
        destino = INPUT / nombre_comfy
        shutil.copyfile(copia if clave != "objeto" else objeto, destino)
        with Image.open(destino) as im:
            ancho, alto = im.size
        casos.append({"clave": clave, "archivo": nombre_comfy, "ancho": ancho, "alto": alto, "original": str(copia)})
    return casos


def _mensaje_historial(entrada: dict) -> tuple[str, str]:
    estado = (entrada.get("status") or {}).get("status_str") or ""
    textos = []
    nodo = ""
    for mensaje in (entrada.get("status") or {}).get("messages") or []:
        if not isinstance(mensaje, list) or len(mensaje) < 2:
            continue
        tipo, carga = mensaje[0], mensaje[1]
        if tipo == "execution_error" and isinstance(carga, dict):
            nodo = str(carga.get("node_type") or carga.get("node_id") or "")
            textos.append(str(carga.get("exception_message") or carga))
        else:
            textos.append(str(carga)[:300])
    return estado, (nodo + " " + " ".join(textos)).strip()


def generar(caso: dict, vista: str, prompt: str, lado: int, oficial: bool, medidor: Medidor) -> dict:
    ancho, alto = (0, 0) if oficial else medida(caso["ancho"], caso["alto"], lado)
    prefijo = f"qwen_angulo/{caso['clave']}_{vista}_{'oficial' if oficial else lado}"
    wf = preparar_workflow(
        caso["archivo"],
        prompt,
        ancho,
        alto,
        prefijo=prefijo,
        semilla=SEMILLA,
        oficial=oficial,
    )
    medidor.tramo()
    inicio = time.perf_counter()
    try:
        respuesta = _json(f"{COMFY}/prompt", "POST", {"prompt": wf, "client_id": str(uuid.uuid4())}, timeout=60)
    except urllib.error.HTTPError as exc:
        detalle = exc.read().decode("utf-8", errors="replace")
        return _fallo(caso, vista, prompt, lado, oficial, inicio, medidor, detalle)
    if respuesta.get("error") or respuesta.get("node_errors"):
        return _fallo(caso, vista, prompt, lado, oficial, inicio, medidor, json.dumps(respuesta)[:2000])
    pid = respuesta["prompt_id"]
    limite = time.perf_counter() + (20 * 60)
    while time.perf_counter() < limite:
        try:
            hist = _json(f"{COMFY}/history/{pid}", timeout=8)
        except (urllib.error.URLError, TimeoutError):
            time.sleep(2)
            continue
        entrada = hist.get(pid)
        if not entrada:
            time.sleep(2)
            continue
        estado, texto = _mensaje_historial(entrada)
        if estado == "error":
            return _fallo(caso, vista, prompt, lado, oficial, inicio, medidor, texto, nodo_texto=texto)
        if estado == "success":
            imagenes = (entrada.get("outputs") or {}).get("17", {}).get("images") or []
            if not imagenes:
                return _fallo(caso, vista, prompt, lado, oficial, inicio, medidor, "success sin imagen")
            info = imagenes[0]
            origen = OUTPUT / info.get("subfolder", "") / info["filename"]
            destino = REV / f"{caso['clave']}_{vista}_{'oficial' if oficial else str(lado)}.png"
            shutil.copyfile(origen, destino)
            return {
                "ok": True,
                "caso": caso["clave"],
                "vista": vista,
                "prompt": prompt,
                "lado": lado,
                "oficial": oficial,
                "lienzo": [ancho, alto],
                "segundos": round(time.perf_counter() - inicio, 1),
                "vram_pico_mib": medidor.pico_tramo,
                "vram_final_mib": medidor.actual,
                "archivo": str(destino),
            }
        time.sleep(2)
    return _fallo(caso, vista, prompt, lado, oficial, inicio, medidor, "tiempo agotado")


def _fallo(caso, vista, prompt, lado, oficial, inicio, medidor, texto, nodo_texto: str = "") -> dict:
    return {
        "ok": False,
        "caso": caso["clave"],
        "vista": vista,
        "prompt": prompt,
        "lado": lado,
        "oficial": oficial,
        "segundos": round(time.perf_counter() - inicio, 1),
        "vram_pico_mib": medidor.pico_tramo,
        "vram_final_mib": medidor.actual,
        "error": texto[:1500],
        "memoria": es_falta_de_memoria(nodo_texto or texto),
    }


def generar_con_recuperacion(caso: dict, vista: str, prompt: str, medidor: Medidor) -> dict:
    lado = LADO_INICIAL
    intentos_carga = 0
    while True:
        print(f"generar {caso['clave']} {vista} lado={lado}", flush=True)
        resultado = generar(caso, vista, prompt, lado, False, medidor)
        if resultado["ok"]:
            print(
                f"ok {resultado['archivo']} {resultado['segundos']}s vram={resultado['vram_pico_mib']} MiB",
                flush=True,
            )
            return resultado
        print(f"fallo {caso['clave']} {vista}: {resultado['error'][:300]}", flush=True)
        if not resultado["memoria"]:
            return resultado
        liberar()
        if "UnetLoaderGGUF" in resultado["error"] or "CLIPLoader" in resultado["error"]:
            intentos_carga += 1
            if intentos_carga >= 2:
                return resultado
            continue
        if lado > 640:
            lado = 640
            continue
        if lado > 512:
            lado = 512
            continue
        return resultado


def main() -> None:
    REV.mkdir(parents=True, exist_ok=True)
    print("comprobando los cinco archivos", flush=True)
    archivos = esperar_archivos()
    casos = preparar_originales()
    print("liberando modelos ajenos", flush=True)
    liberar()
    medidor = Medidor()
    medidor.start()
    time.sleep(3)
    resultados = []
    try:
        for caso in casos:
            for vista, horizontal, elevacion, distancia in VISTAS:
                prompt = frase_angulo(horizontal, elevacion, distancia)
                resultados.append(generar_con_recuperacion(caso, vista, prompt, medidor))
        barco = next(c for c in casos if c["clave"] == "pesquero")
        pico = medidor.pico
        if pico < 14800:
            print(f"el pico moderado fue {pico} MiB; pruebo la escala oficial en el pesquero", flush=True)
            prompt = frase_angulo(270, 0, "medium")
            resultados.append(generar(barco, "lateral", prompt, 1024, True, medidor))
        else:
            print(f"no pruebo 1024: el pico ya llegó a {pico} MiB", flush=True)
    finally:
        medidor.cerrar()
    resumen = {
        "archivos": archivos,
        "vram_pico_mib": medidor.pico,
        "ram_libre_minima_mib": None if medidor.ram_libre_min > 10**8 else medidor.ram_libre_min,
        "resultados": resultados,
        "nota": (
            "Reconstrucción visual plausible, no una medición 3D. "
            "El cenital de 90° no forma parte de las 96 posiciones. "
            "El menú de cámara sigue con el motor anterior."
        ),
    }
    destino = REV / "informe.json"
    destino.write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")
    bien = sum(1 for r in resultados if r.get("ok"))
    print(f"FIN {bien}/{len(resultados)} pico={medidor.pico} MiB informe={destino}", flush=True)


if __name__ == "__main__":
    main()
