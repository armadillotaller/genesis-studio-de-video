# Qwen Image Edit 2511 y la LoRA de ángulos

Prueba del 1 de diciembre de 2026, en la rama `experimento/qwen-angulos-camara`. El menú de cámara no se ha sustituido. Las 25 imágenes están en `revisiones/qwen_angulos/`.

## Instalación

Cinco archivos, todos con licencia Apache 2.0. El SHA-256 es el identificador LFS del archivo, comprobado en disco.

| Pieza | Archivo | Bytes | SHA-256 |
|---|---|---|---|
| Editor Q4_K_M | `qwen-image-edit-2511-Q4_K_M.gguf` | 12842830432 | `07951f61941a81e236cbd4a9b6f250d49626b3ba518f260135bf2e01a87cf1c8` |
| Codificador | `qwen_2.5_vl_7b_fp8_scaled.safetensors` | 9384670680 | `cb5636d852a0ea6a9075ab1bef496c0db7aef13c02350571e388aea959c5c0b4` |
| VAE | `qwen_image_vae.safetensors` | 253806246 | `a70580f0213e67967ee9c95f05bb400e8fb08307e017a924bf3441223e023d1f` |
| Ángulos | `qwen-image-edit-2511-multiple-angles-lora.safetensors` | 295140688 | `42426ded4e25fd22879d9e198b857556445ef4ca56e8da3246d0345155bb6765` |
| Lightning 4 pasos | `Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors` | 849608296 | `22226e8d05d354bb356627d428809f5afd7819399b077238a2b70a82883a904f` |

El grafo sigue la plantilla oficial: LoRA de ángulos, LoRA Lightning, desplazamiento 3.1, 4 pasos, CFG 1, euler, simple. El peso entra por el cargador GGUF. El codificador se quedó en la RAM. No se instaló ningún nodo gráfico de cámara: la frase es `<sks>` más las tres palabras de la LoRA, sin instrucciones de retrato.

El cenital de 90° no existe en las 96 posiciones. El picado de esta herramienta es 60°.

## Memoria y tiempo

Tarjeta usada: RTX 5060 Ti, 16311 MiB. Pico medido cada dos segundos: **14028 MiB**. No hubo falta de memoria en 25 ejecuciones seguidas, así que la recuperación no llegó a actuar. La RAM libre no bajó de 43094 MiB.

La primera imagen tardó 96 s, con la carga del modelo. Las siguientes de la misma foto, unos 56 s. Al cambiar de foto, unos 83 s. La escala oficial, sobre el pesquero en lateral, tardó 90 s y marcó 13804 MiB.

## Qué se ve

Nivel de esta prueba: instalada y probada en el flujo experimental. No está conectada al menú. La calidad no queda aprobada: eso corresponde a quien mire las imágenes.

El lateral del pesquero ya no inventa una persona ni otro faro. Conserva el barco azul, la cabina blanca y el faro de franjas rojas y blancas, y cambia el lado desde el que se ve el puerto. El frontal y el plano general se quedan muy cerca de la foto. El picado enseña la cubierta y la coronación del faro, con un aspecto más reconstruido. El contrapicado apenas se separa del frontal. La vista posterior conserva un pesquero azul y pierde el faro. La matrícula no es legible en ninguna vista.

En el retrato, el primer plano conserva el rostro, el pelo y el colgante sobre el cielo. El lateral gira la cara a perfil. El contrapicado mira desde abajo y reconstruye el cuerpo que el recorte no mostraba. El picado sustituye el cielo por arena: es el suelo que esa cámara vería, y no estaba en la foto.

La bandolera se reconoce de frente, con la solapa y las dos hebillas. El lateral muestra el costado. El picado sigue siendo casi frontal. La vista posterior no enseña la espalda del bolso: vuelve a mostrar la solapa.

Todo esto es una reconstrucción visual de lo que la foto no enseña. No es una órbita medida.

## Si más adelante se integra

Traducir los controles que ya existen a la frase de la LoRA, y dejar fuera el cenital. No hace falta otro nodo de cámara. Conviene avisar cuando la vista pida un lado oculto, porque el puerto y la espalda del objeto son los casos que más se apartan de la foto.
