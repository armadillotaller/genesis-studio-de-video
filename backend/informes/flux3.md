# FLUX 3 Image Klein — experimento aislado

Fecha: 1 de diciembre de 2026.

Esto no es un consejo jurídico. El texto de la licencia se ha leído en el archivo `LICENSE.md` del repositorio, después de aceptar el acceso. Antes de meter este modelo en una versión de Génesis Studio que se venda o se entregue a otra persona, conviene que un abogado confirme la lectura. La calidad de las imágenes no está aprobada: la juzga Fernando.

## Estado

| Pieza | Estado |
| --- | --- |
| ComfyUI de trabajo, 0.22.0, puerto 8188 | Intacta. No se actualizó. |
| Código de Génesis en `1f042e4` | Sigue en el historial. No se ha sustituido ningún motor ni el menú de cámara. |
| ComfyUI experimental, 0.41.3, puerto 8189 | `D:\ComfyUI_FLUX3`, Python propio. Arrancó en la RTX 5060 Ti. |
| Tres pesos nuevos | Descargados y comprobados con el SHA-256 del identificador LFS. |
| VAE `flux2-vae.safetensors` | El archivo que ya estaba, enlazado. 320,6 MB. |
| Pruebas a 1024 | Hechas. Imágenes en `revisiones/flux3`. |
| Qwen-Image-2.1 | No descargado. |
| Evaluador visual automático | No existe. |
| Interfaz y GitHub | Sin cambios. Nada subido. |

## Pesos

| Archivo | Bytes | SHA-256 |
| --- | --- | --- |
| `flux3-image-klein-int8-convrot.safetensors` | 5.827.874.779 | `847d8933548afd93df4af2cac2498e70891bf28d9dae06d695f536992e168fe2` |
| `qwen3vl_4b_int8_convrot.safetensors` | 4.858.559.240 | `32de113cbf8282b02cbff0794b637b9d6676da09314a1db5a30bcea9bf4ee01c` |
| `qwen3.5_9b_flux3_prompt_upsampler_w4a8.safetensors` | 6.724.090.780 | `e5d85a7421d197bf5a12474511936ecabce19a833252f16e9310a983194a4458` |

No se bajó el transformer bf16, el ampliador bf16, el modelo base ni la versión NVFP4.

## Cómo se generó

Plantillas oficiales de esta versión: texto a imagen con 15 pasos, `er_sde`, cfg 1; edición con 16 pasos, `euler`, cfg 1. La ficha del modelo habla de 16 pasos también para el texto. La plantilla instalada, la 0.11.87, deja el texto en 15, y esa es la cifra usada.

El ampliador oficial está encendido en la variante A. La B manda la orden del director, el Gemma local ya configurado, sin ampliador. La C pasa esa orden por el ampliador. En las regiones el ampliador queda apagado: su consigna oficial prohíbe coordenadas y etiquetas, y las cajas se perderían.

La edición sigue el nodo oficial y sale a un megapíxel, conservando la proporción. Por eso el pesquero queda en 1248×832 y el retrato de referencia en 848×1232. El texto a imagen es 1024×1024. No hay pruebas a 4K.

## Medidas

La RTX 5060 Ti tiene 16.311 MiB. El pico más alto fue 15.711 MiB, en el cambio de fondo con director y ampliador. No hubo error de memoria. Con el ampliador encendido el pico ronda 15.100–15.700 MiB. Sin ampliador baja a unos 13.000, y las regiones, que tampoco lo usan, se quedaron en 9.799.

La memoria RAM solo quedó registrada en la prueba de regiones: seguían libres 48.462 MiB. El resto de cifras de RAM se perdió porque una segunda pasada reescribió el registro. No se inventan.

Tiempos medidos por el banco, con hasta dos segundos de más por la espera entre consultas:

| Prueba | Segundos | VRAM MiB |
| --- | --- | --- |
| Retrato, A, primera | 24,1 | 15.141 |
| Paisaje | 16,2 | 15.165 |
| Fotografía histórica | 18,1 | 15.189 |
| Carboncillo, A | 24,1 | 15.199 |
| Acuarela | 22,1 | 15.359 |
| Cambio de fondo, A | 26,1 | 15.383 |
| Edición del cielo | 22,1 | 15.199 |
| Dos referencias | 40,1 | 15.263 |
| Biblioteca | 26,1 | 15.383 |
| Mercado | 26,2 | 15.383 |
| Regiones, sin ampliador | 12,1 | 9.799 |
| Retrato B / C | 10,0 / 16,0 | 12.991 / 15.175 |
| Carboncillo B / C | 16,0 / 26,1 | 12.959 / 15.391 |
| Fondo B / C | 16,1 / 28,3 | 13.023 / 15.711 |

Estabilidad: diecisiete generaciones reales seguidas, sin caída. La repetición inmediata del primer retrato con la misma semilla no volvió a calcular: ComfyUI devolvió la imagen de caché en 0,15 s. Después, con los modelos ya cargados, otro retrato tardó 8,0 s y marcó 13.383 MiB. La primera de una tanda, con la carga incluida, ronda los 20–24 s.

## Qué se ve

Las frases y las ampliaciones están junto a cada imagen. Esto es una descripción, no un veredicto.

1. Retrato desde texto. Fotografía de una mujer de mediana edad, luz de ventana, fondo liso, mirada a cámara. La variante B, solo con el director, es otra mujer: añade un collar y una óptica que la frase no pedía.
2. Paisaje. Puerto al amanecer, barcas azules y un faro de franjas rojas y blancas. La escena está más cargada de lo que pedía la frase.
3. Histórica. Calle de pueblo en blanco y negro, ropa de época, grano y bordes de placa.
4. Carboncillo. Deja de ser la fotografía. Hay trazo y papel, y el barco sigue azul. En la variante A el faro pierde el rojo y pasa a franjas negras. No es un carboncillo puro ni una foto en blanco y negro.
5. Acuarela. Lavados y textura de papel. La escena se vuelve a dibujar; no es la foto teñida.
6. Fondo. La biblioteca sustituye al cielo. Siguen el pelo al viento, los ojos cerrados, el encaje negro y el colgante de la foto. La pose se reconstruye, con la cabeza echada hacia atrás. No es un candado de identidad como Kontext.
7. Cielo de tormenta. El cielo cambia. El barco, el faro y el muelle se vuelven a generar en una composición parecida, no se conservan píxel a píxel. Las letras del casco no se leen.
8. Dos referencias. La persona y el puerto aparecen juntos. El encuadre sigue siendo un primer plano con el puerto detrás, no la persona de pie en el muelle como pedía la frase.
9. Biblioteca y mercado. El mismo gesto, el mismo pelo y el mismo colgante en dos lugares distintos. La identidad se sostiene en esos rasgos y en la pose, y cambia en la boca y en el ángulo de la cara.
10. Regiones. El barco queda a la izquierda y el faro de franjas a la derecha, como marcaban las cajas. Las cajas orientan; no recortan como una máscara.

El director, al ver cualquier foto, escribía como si fuera una persona. En el carboncillo llegó a pedir «la misma persona». La imagen siguió mostrando el barco porque la foto de referencia iba conectada. La orden escrita sí se desvió de lo que se había pedido. Encadenar director y ampliador alarga el texto y, en el retrato, cambia a la mujer. Para estas pruebas, la frase original con el ampliador de FLUX se mantiene más cerca del encargo que la frase reescrita por las dos inteligencias.

Esa lectura ya está corregida en la capa de interpretación, para todos los menús que pasan por el director. Una foto no analizada no se declara persona. La clase sale de la frase: persona, animal, objeto, vehículo, edificio, paisaje, escena, ilustración o no identificado. Si la frase no nombra a nadie, la orden pierde el «same person» antes de llegar al motor. El menú de persona, o una frase que sí dice rostro, mujer o retrato, conserva a la persona. Las imágenes de esta carpeta se generaron antes de esa corrección. El menú de cámara local sigue con su propio texto de encuadre; no pasa por el director.

## Qué no hace este modelo en estas pruebas

No sustituye a Qwen 2511 en los ángulos de cámara: las cajas colocan elementos, no orbitan un objeto. No sustituye a RealESRGAN ni a WAN. La edición local no se quedó dentro de una zona. La identidad se parece y se repite, y no queda fijada como en Kontext.

Qwen-Image-2.1 sigue sin descargarse. Su edición por máscara cubriría justo el punto en el que FLUX 3 ha reconstruido la escena entera. La decisión de bajarlo queda para después de mirar estas imágenes.

## Licencia, para libros y para repartir Génesis

Lectura de la FLUX Kommunity License v1.0 incluida en el repositorio.

- Descargar o usar el modelo es aceptar la licencia.
- El uso no comercial cubre investigación personal, afición y entretenimiento privado sin pago directo ni indirecto; también que una empresa lo pruebe fuera de producción, y el uso benéfico.
- Un usuario que, con sus filiales, no supere 5.000.000 USD de ingresos brutos anualizados puede usar las imágenes con fin comercial y puede ejecutar el modelo en producción solo para generarlas. Hace falta revisión humana o filtros antes de distribuirlas, y el aviso de inteligencia artificial cuando la ley lo exija.
- Las imágenes de salida no son derivados del modelo. Los pesos sí. Black Forest Labs no reclama la propiedad de las imágenes. Quien las genera responde de su uso.
- La licencia es personal, no transferible y no sublicenciable. Meter los pesos dentro de un Génesis Studio que se venda es distribuir el modelo: cada destinatario recibe los derechos directamente de Black Forest Labs, con la licencia y el aviso de atribución. Génesis no puede regalársela.
- Entrenar o destilar otro modelo con este, para un uso comercial, queda fuera. También queda fuera usar el modelo, sus derivados o sus imágenes para mejorar otra inteligencia artificial de función parecida.
- Están prohibidos el uso militar, la vigilancia, la biometría, el material de abuso sexual infantil y las imágenes íntimas sin consentimiento, con independencia de la cifra de ingresos.
- Lo que la licencia no autoriza de forma expresa necesita un contrato aparte en https://bfl.ai/licensing

El codificador Qwen3-VL-4B y el ampliador van con Apache 2.0, según la ficha. El generador no. Klein 4B, el que ya estaba instalado, sigue en Apache 2.0.

Para un libro: las imágenes pueden servir a un uso editorial si Fernando entra en esa excepción, hay revisión antes de publicar y se cumple el aviso legal. Para un programa que se distribuya: los pesos de FLUX 3 no pueden viajar dentro del instalador como si la licencia viajara con él.
