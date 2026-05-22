# 05 · Modelo de datos

Inventario de los mocks actuales y propuesta de entidades reales. Agnóstico de BD. Al final, sección opcional para Supabase/Postgres.

---

## 1. Inventario de `src/mocks/data.ts`

- `ARTISTS` — fotógrafos, pintores, diseñadores, cineastas (con disciplina y thumb)
- `PHOTOG_IMG`, `DESIGN_IMG`, `CINEMA_IMG` — pools de imágenes por disciplina
- Proyectos, jobs, assets, referencias, personajes (según ampliaciones del archivo)

La UI consume estos mocks por import directo. **El contrato de tipos debe mantenerse** al migrar a BD.

## 2. Entidades reales propuestas

### Project
- `id`, `name`, `description`, `ownerId`, `createdAt`, `updatedAt`
- Relaciones: `Asset[]`, `Job[]`, `Character[]`, `StoryBible`, `Review[]`

### Asset
- `id`, `projectId`, `type` (`image` · `video` · `audio` · `lut` · `psd` · `tiff`)
- `url`, `thumbnail`, `metadata` (seed, modelo, motor, créditos)
- `createdBy`, `createdAt`

### Job
- Ver `04_engines_contract.md` §"Contrato sugerido de Job"
- Relación: `projectId`, `outputs → Asset[]`

### Reference
- `id`, `projectId`, `kind` (`artist` · `movement` · `collection`)
- `name`, `discipline` (`photography` · `painting` · `design` · `cinema`)
- `thumbnail`, `notes`

### Character
- `id`, `projectId`, `name`, `description`
- `loraId?`, `seedLock?`, `referenceAssetIds[]`, `styleLock?`
- Vinculado a Continuity

### LoRA
- `id`, `name`, `ownerId`, `visibility` (`private` · `public`)
- `basemodel`, `triggerWords[]`, `previewAssetIds[]`
- `marketplace` (`price`, `sales`, `published`)

### Export
- `id`, `projectId`, `assetIds[]`, `format` (`psd` · `tiff` · `lut` · `icc` · `frameio` · `fineart`)
- `preset`, `status`, `url?`, `createdAt`

### Review
- `id`, `projectId`, `assetIds[]` (A/B/C)
- `state` (`draft` · `proposal` · `approved` · `delivered`)
- `annotations[]`, `shareToken?`, `createdAt`

### StoryBible
- `id`, `projectId`
- `characters → Character[]`, `places[]`, `props[]`
- `palette[]`, `lut[]`, `tone`
- `scenes[]` (timeline editable)

## 3. Reglas de migración

1. Mantener nombres y forma de tipos para no romper imports.
2. Sustituir el import de mocks por hooks (`useProjects()`, `useAssets(projectId)`).
3. Reemplazar incremental: una entidad a la vez.
4. Nunca cambiar la UI por culpa de un cambio de BD.

---

## 4. Esquema sugerido Supabase/Postgres (opcional)

```sql
create table projects (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid references auth.users(id) on delete cascade not null,
  name text not null,
  description text,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create table assets (
  id uuid primary key default gen_random_uuid(),
  project_id uuid references projects(id) on delete cascade not null,
  type text check (type in ('image','video','audio','lut','psd','tiff')) not null,
  url text not null,
  thumbnail text,
  metadata jsonb default '{}'::jsonb,
  created_by uuid references auth.users(id),
  created_at timestamptz default now()
);

create table jobs (
  id uuid primary key default gen_random_uuid(),
  project_id uuid references projects(id) on delete cascade not null,
  engine text check (engine in ('flux','wan','veo','kling','topaz')) not null,
  status text check (status in ('queued','running','done','error')) not null,
  priority text check (priority in ('P0','P1','P2')) not null,
  credits int default 0,
  inputs jsonb default '{}'::jsonb,
  outputs jsonb default '[]'::jsonb,
  error text,
  created_at timestamptz default now(),
  started_at timestamptz,
  finished_at timestamptz
);

create table characters (
  id uuid primary key default gen_random_uuid(),
  project_id uuid references projects(id) on delete cascade not null,
  name text not null,
  description text,
  lora_id uuid,
  seed_lock bigint,
  style_lock jsonb,
  reference_asset_ids uuid[] default '{}'
);

create table loras (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid references auth.users(id) on delete cascade not null,
  name text not null,
  visibility text check (visibility in ('private','public')) default 'private',
  basemodel text,
  trigger_words text[] default '{}',
  preview_asset_ids uuid[] default '{}',
  marketplace jsonb default '{}'::jsonb
);

create table exports (
  id uuid primary key default gen_random_uuid(),
  project_id uuid references projects(id) on delete cascade not null,
  asset_ids uuid[] not null,
  format text not null,
  preset text,
  status text default 'queued',
  url text,
  created_at timestamptz default now()
);

create table reviews (
  id uuid primary key default gen_random_uuid(),
  project_id uuid references projects(id) on delete cascade not null,
  asset_ids uuid[] not null,
  state text check (state in ('draft','proposal','approved','delivered')) default 'draft',
  annotations jsonb default '[]'::jsonb,
  share_token text,
  created_at timestamptz default now()
);

create table story_bibles (
  id uuid primary key default gen_random_uuid(),
  project_id uuid references projects(id) on delete cascade unique not null,
  places jsonb default '[]'::jsonb,
  props jsonb default '[]'::jsonb,
  palette jsonb default '[]'::jsonb,
  lut jsonb default '[]'::jsonb,
  tone text,
  scenes jsonb default '[]'::jsonb
);

create table references_ (
  id uuid primary key default gen_random_uuid(),
  project_id uuid references projects(id) on delete cascade not null,
  kind text check (kind in ('artist','movement','collection')) not null,
  name text not null,
  discipline text check (discipline in ('photography','painting','design','cinema')),
  thumbnail text,
  notes text
);

-- RLS: habilitar y restringir por owner_id / project.owner_id en todas las tablas.
```

Nota: el sistema de roles debe vivir en una tabla `user_roles` aparte con `app_role` enum, y usarse vía función `security definer` `has_role(uuid, app_role)`. No almacenar roles en `profiles`.
