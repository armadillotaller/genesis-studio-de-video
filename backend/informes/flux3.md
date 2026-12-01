# FLUX 3 Image Klein — experimento aislado

Fecha: 1 de diciembre de 2026.

Esto no es un consejo jurídico. Fernando no ha verificado por su cuenta el texto de la licencia. Antes de meter este modelo en una versión de Génesis Studio que se venda o se entregue a otra persona, hay que leer el texto completo en la página del modelo y, si el uso es comercial, pedir licencia a Black Forest Labs.

## Estado

| Pieza | Estado |
| --- | --- |
| ComfyUI de trabajo, 0.22.0, puerto 8188 | Intacta. Commit `a8d2519`. No se actualizó. |
| Código de Génesis, commit `1f042e4` | Intacto. No se ha sustituido ningún motor ni el menú de cámara. |
| ComfyUI experimental, 0.41.3, puerto 8189 | Instalada en `D:\ComfyUI_FLUX3`, con su propio Python. No está arrancada para generar. |
| VAE `flux2-vae.safetensors` | Reutilizado con un vínculo permanente al archivo que ya estaba. 320,6 MB. No se copió. |
| Tres pesos nuevos, unos 17,4 GB | No descargados. El repositorio de Hugging Face está cerrado. |
| Pruebas de imagen a 1024 | No hechas. Sin los pesos no hay imagen que juzgar. |
| Qwen-Image-2.1 | No descargado. Sigue como segundo candidato. |
| Evaluador visual automático | No existe. Queda para más adelante y no garantiza calidad artística. |

La interfaz general no se ha tocado. No se ha subido nada a GitHub.

## Por qué faltan los pesos

El repositorio `black-forest-labs/flux-3-image-klein-comfy` responde 401: hay que entrar con una cuenta de Hugging Face y aceptar la licencia. En este ordenador no hay token de Hugging Face. La variable de usuario `HF_HUB_OFFLINE=1` además deja a la librería de Hugging Face en modo sin red; la descarga, cuando se autorice, irá por la dirección directa del archivo y no por esa librería.

Archivos previstos, y solo esos:

- `diffusion_models/flux3-image-klein-int8-convrot.safetensors` — 5,8 GB
- `text_encoders/qwen3vl_4b_int8_convrot.safetensors` — 4,9 GB
- `text_encoders/qwen3.5_9b_flux3_prompt_upsampler_w4a8.safetensors` — 6,7 GB

No se bajan el transformer bf16, el ampliador bf16, el modelo base sin destilar ni la versión NVFP4. No se baja Qwen-Image-2.1.

## La segunda instalación

- Carpeta: `D:\ComfyUI_FLUX3`
- Versión: 0.41.3, commit `8713616`
- Python: `D:\ComfyUI_FLUX3\venv`, distinto del Python embebido de la instalación de trabajo
- PyTorch: 2.11.0+cu130 y torchvision 0.26.0+cu130, el mismo par que ya mueve la RTX 5060 Ti
- Plantillas oficiales incluidas: `comfyui-workflow-templates` 0.11.87, las que corresponden a esta versión
- Arranque: `D:\ComfyUI_FLUX3\Arrancar-experimento.bat`
- Puerto: 127.0.0.1:8189
- Nodos personalizados: desactivados. No se copiaron los de la instalación de trabajo
- `comfy-angle` está instalado solo dentro de este entorno, porque la versión 0.41.3 lo pide. No entra en el menú de cámara ni en la instalación de trabajo

En este entorno Python la RTX 5060 Ti es la tarjeta 0 y la Quadro RTX 4000 es la tarjeta 1. En la instalación de trabajo el orden es el contrario y por eso aquella arranca con `--cuda-device 1`. El arranque experimental busca la tarjeta cuyo nombre contiene «5060» y no copia ese índice.

Las dos instalaciones comparten solo el archivo del VAE, en el mismo disco. No comparten el entorno Python ni los nodos.

## Licencia, para libros y para repartir Génesis

Lectura de la FLUX Kommunity License v1.0, hecha al preparar este experimento. Hay que confirmarla en el texto que Hugging Face muestra al aceptar.

- Descargar el modelo es aceptar esa licencia.
- El uso no comercial cubre investigación personal, afición y entretenimiento privado sin pago directo ni indirecto, y también que una empresa lo pruebe fuera de producción.
- Un usuario que, con sus filiales, no supere 5.000.000 USD de ingresos brutos anualizados puede usar las imágenes generadas con fin comercial, y puede ejecutar el modelo en producción solo para generar esas imágenes, si hay revisión humana o filtros antes de distribuirlas y si la ley exige decir que interviene una IA.
- Las imágenes de salida no son «derivados» del modelo. Los pesos sí.
- La licencia es personal. No se puede sublicenciar. Meter los pesos dentro de un Génesis Studio que se venda es distribuir el modelo: cada persona que lo reciba tiene que aceptar la licencia directamente con Black Forest Labs. Génesis no puede regalársela.
- Entrenar, afinar o destilar otro modelo con este, para un uso comercial, queda fuera.
- Uso militar, vigilancia, biometría, imágenes íntimas sin consentimiento y material de abuso sexual infantil están prohibidos con independencia de la cifra de ingresos.
- Lo que la licencia no autoriza de forma expresa, incluido un producto comercial que no entre en la excepción anterior, necesita una licencia aparte en https://bfl.ai/licensing

Para un libro o una ilustración que Fernando publique: las imágenes pueden servir a un uso editorial si entra en esa excepción de usuario cualificado, con revisión antes de publicar y con el aviso de IA cuando la ley lo pida. Eso no está comprobado con un abogado.

Para una versión de Génesis Studio que se distribuya: los pesos de FLUX 3 no pueden ir dentro del programa como si la licencia viajara con él. El codificador de texto y el ampliador de prompts, según la ficha, van con Apache 2.0. El generador no.

Klein 4B, el que ya está instalado, sigue en Apache 2.0. No se cambia por FLUX 3 solo por ser más nuevo.

## Qwen-Image-2.1

No se descarga. Su licencia de investigación no cubre el uso comercial del modelo, y Fernando quiere producir y vender libros e ilustraciones. Si FLUX 3 cubre las funciones que ahora están repartidas, este segundo modelo puede no hacer falta. La cámara sigue en Qwen 2511. El escalado sigue en RealESRGAN. El vídeo sigue en WAN.

## Qué falta para las diez pruebas

1. Aceptar la licencia en https://huggingface.co/black-forest-labs/flux-3-image-klein-comfy con la cuenta de Hugging Face.
2. Descargar solo los tres archivos y comprobar el SHA-256 del identificador LFS, no el de Xet.
3. Generar a 1024, no a 4K, las diez tareas y las variantes A, B y C del ampliador.
4. Guardar originales y resultados en `revisiones/flux3`.
5. Juzgar las imágenes en persona antes de sustituir cualquier motor.
