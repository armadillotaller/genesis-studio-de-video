# 04 · Contrato de motores

Motores objetivo del backend. Lovable solo pinta chips; Cursor implementa.

---

## FLUX · imagen base

- **Input**: prompt, negative prompt, seed, LoRAs, refs, aspect ratio
- **Output**: imagen PNG/WebP + metadatos (seed, modelo, créditos)
- **Créditos**: ~1 por imagen 1024
- **Prioridad**: **P0**

## WAN · vídeo (T2V / I2V)

- **Input**: prompt o imagen base, duración, fps, seed
- **Output**: clip mp4 + thumbnail
- **Créditos**: ~6 por clip 4 s
- **Prioridad**: **P0**

## Veo · vídeo cinemático

- **Input**: prompt, ref de estilo, duración, resolución
- **Output**: clip mp4 alta calidad
- **Créditos**: ~25 por clip 8 s
- **Prioridad**: **P1**

## Kling · vídeo dinámico / extender

- **Input**: clip base o imagen, prompt de continuación
- **Output**: clip extendido mp4
- **Créditos**: ~10 por extensión 4 s
- **Prioridad**: **P1**

## Topaz · upscale + restore

- **Input**: imagen o vídeo, modelo (Gigapixel/Video AI), escala
- **Output**: versión upscalada
- **Créditos**: ~3 por imagen, ~15 por vídeo corto
- **Prioridad**: **P2**

---

## Convención de chips en Queue

La fila de chips en `Queue.tsx` ya existe:

```
FLUX · WAN · Veo · Kling · Topaz
```

- Uno activo cobre, resto en estado neutro.
- Cada job mock muestra: motor, créditos consumidos, prioridad (P0/P1/P2), botones `Reintentar · Log`.

## Contrato sugerido de Job

```ts
interface Job {
  id: string;
  engine: "flux" | "wan" | "veo" | "kling" | "topaz";
  status: "queued" | "running" | "done" | "error";
  priority: "P0" | "P1" | "P2";
  credits: number;
  inputs: Record<string, unknown>;
  outputs?: { assetId: string; url: string }[];
  error?: string;
  createdAt: string;
  startedAt?: string;
  finishedAt?: string;
}
```
