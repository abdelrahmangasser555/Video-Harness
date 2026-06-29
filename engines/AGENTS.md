# VideoOS Engines — Agent Guide

> **Living document.** Update this file whenever engines are built, scene contracts change,
> adaptor behavior changes, render commands change, or architectural decisions are made.
> Other agent guides (`AGENTS.md`, `backend/AGENTS.md`, `backend/core/AGENT.md`) point here
> for engine responsibilities and scene workflow.

---

## What engines are

Engines create **animation scenes** and **generated assets**. They are the render/generation
layer of VideoOS.

Engines are responsible for:

- **Scenes** — animated segments (Remotion, Manim) rendered to `render.mp4`
- **Assets** — AI-generated images, video clips, voiceovers (AI engine)

Engines are **not** responsible for:

- How scenes are placed on the final video timeline
- Transitions between base video and scenes (except what is baked into a scene render)
- Editing, assembly, composition, hooks, overlays, or layout
- Reading raw footage after assembly/edit phases

All timeline placement, transitions, speed sync, and final muxing are handled by **backend
core utilities** (`assembly/`, `editing/`, `composition/`, future `scenes/` orchestration).

```text
engines/
  AGENTS.md          # this file
  remotion/          # React / Remotion UI & motion graphics engine
  manim/             # Python / Manim mathematical & explanatory visuals
  ai/                # TypeScript / Node AI asset generation (API calls)
```

Each engine has its **own isolated environment** (separate from `backend/`):

| Engine   | Stack              | Environment manager | Commands |
|----------|--------------------|---------------------|----------|
| Remotion | React, TypeScript  | npm (not set up yet) | [`remotion/commands.md`](remotion/commands.md) |
| Manim    | Python, Manim CE   | uv (`engines/manim/`) | [`manim/commands.md`](manim/commands.md) |
| AI       | TypeScript, Node   | npm (`engines/ai/`) | [`ai/commands.md`](ai/commands.md) |

> **Agent note:** each engine folder has a `commands.md` with every CLI command for that
> engine. Update it when adding scripts or changing flags.

---

## Engine 1 — Remotion

**Path:** `engines/remotion/`

**Stack:** React, TypeScript, Remotion, Framer Motion, shadcn, Lucide React, shared
`assets/` library, fonts.

**Use Remotion for:**

1. Main editing visuals — images, complex text layouts, icons, branded typography
2. UI-style motion — cards, lists, tables, graphs, dashboards, product UI mockups

**Do not use Remotion for:**

- Mathematical shape transforms (prefer Manim)
- Heavy explanatory diagrams with clean geometric motion (prefer Manim)
- Raw API image/voice generation (use AI engine)

**Project code layout:**

```text
engines/remotion/projects/<project_name>/
  <scene_id>/
    index.tsx          # composition entry
    props.schema.json  # optional documented prop defaults
```

Scene JSON in the VideoOS project references `source_path` pointing here.

**Status:** environment not initialized yet. Skills live in `.agents/skills/`.

---

## Engine 2 — Manim

**Path:** `engines/manim/`

**Stack:** Python 3.12+, Manim Community Edition (`manim`).

**Use Manim for:**

- Explanations and visualizations that are not UI-based
- Chapter titles and clean text animations between sections
- Triangles, circles, transforms, graphs, geometric proofs, spatial concepts
- Any scene where mathematical / spatial clarity beats UI polish

**Do not use Manim for:**

- shadcn cards, tables, or app UI chrome (use Remotion)
- Simple static image overlays (use core composition)
- ElevenLabs voiceover or DALL·E-style generation (use AI engine)

**Project code layout:**

```text
engines/manim/
  commands.md              # all CLI commands — keep updated
  components/
    verified/              # production library (animations, transitions, shapes, utilities)
    extended/<project>/    # per-project experiments (gitignored)
    renders/<name>/        # component preview videos (gitignored)
  templates/
    verified/              # large multi-step sequences
    extended/<project>/    # gitignored
  projects/<project_name>/
    <scene_id>.py
```

Scenes must **compose verified components** instead of reimplementing primitives. New
reusable pieces start in `extended/<project>/` and promote to `verified/` via
`scripts/promote_to_verified.py`.

**Commands:** see [`commands.md`](manim/commands.md)

**Render a project scene:**

```bash
uv run python scripts/render_scene.py \
  --project project_test_001 \
  --scene chapter_intro \
  --props projects/project_test_001/props/chapter_intro.json \
  --output path/to/render.mp4
```

**Sync component preview renders (medium quality):**

```bash
uv run python scripts/sync_component_renders.py
```

**Status:** Python environment initialized; component library scaffold in place.

---

## Engine 3 — AI

**Path:** `engines/ai/`

**Stack:** TypeScript, Node.js — thin API client layer.

**Use AI engine for:**

- Generating images not in `assets/`
- Illustration clips, B-roll substitutes, stylized stills
- Voiceover via ElevenLabs (or similar)
- Any asset that is produced by an external model API rather than code animation

**Do not use AI engine for:**

- Timeline editing or scene placement
- Replacing Remotion/Manim when code-based animation is clearer and reproducible

**Project code layout:**

```text
engines/ai/projects/<project_name>/
  <scene_id>/
    config.ts          # provider + prompt template
    output/            # generated files (gitignored)
```

**Render command (from `engines/ai/`):**

```bash
npm run render -- --project project_test_001 --scene voiceover_intro --props props.json --output out.mp4
```

**Status:** Node.js environment initialized.

---

## Scenes — how they work

Scenes are the bridge between **project intent** (JSON in `projects/`) and **engine code**
(in `engines/*/projects/`).

### Project-side scene storage

Each VideoOS project stores scene **metadata and timeline intent**. Code lives in the engine.

```text
projects/<project_name>/
  scenes.json                    # optional index of all scene ids
  scenes/
    <scene_id>/
      config.json                # scene spec (tracked in git)
      render.mp4                 # THE ONLY render artifact (gitignored)
```

**Single source of truth rule:** a scene folder must contain nothing except `config.json` and
`render.mp4`. When a scene is updated, the backend deletes the old `render.mp4` and every
other file or directory in that folder before rerendering. Engine scratch output goes to
`out/.engine_scratch/`; fingerprints and temp props go to `out/.scene_cache/`.

No `.manim_media`, no `thumbnail.png`, no JSON sidecars, no partial movie files inside the
scene folder.

A single `scenes.json` may hold all scenes instead of per-folder `config.json` files.
Both patterns are supported; prefer **per-scene `config.json`** for dashboard editing.

### Scene config schema (`config.json`)

Engine-agnostic fields (backend owns these):

| Field | Purpose |
|-------|---------|
| `id` | Unique scene identifier |
| `engine` | `remotion` \| `manim` \| `ai` |
| `source_path` | Path to engine source code (relative to repo root) |
| `timeline.start_at_seconds` | **When** the scene starts on the edited video timeline |
| `timeline.playback_rate` | Speed multiplier to sync with speech (1.0 = normal) |
| `timeline.sync_mode` | `speech` \| `fixed` — how AI/planner should align duration |
| `transition.in` / `transition.out` | How backend compositor blends scene in/out |
| `transition.duration_seconds` | Transition length (backend applies, not engine) |
| `props` | Engine-specific customization (see below) |
| `render` | Output path, dimensions, checksum, `rendered_at` |

**Critical timing rule:** changing `timeline.start_at_seconds` only moves the **start** of the
scene on the final video. It does **not** change when the scene ends. Scene duration comes
from the rendered `render.mp4` (optionally scaled by `playback_rate`).

Scenes must be **sequenced with speech** in talking-head videos. The planner/AI should place
scenes where the narration supports them and adjust `playback_rate` so animations feel synced
— never let a scene run awkwardly past what is being said.

### Source of truth — split ownership

| Concern | Owner | Location |
|---------|-------|----------|
| Timeline placement, transitions, playback rate | Backend / project JSON | `projects/.../scenes/` |
| Animation logic, layout, motion | Engine | `engines/<engine>/projects/<project>/` |
| Final mux into `edited.mp4` | Backend core | `composition/`, `assembly/` |

The project scene JSON **references** engine code via `source_path`. Engines never read
`plan.json` directly; the adaptor passes props and paths.

### Props — customization contract

Every scene must be customizable through **`props`** in scene JSON without editing engine
source for common changes.

Examples:

- Remotion: `title`, `subtitle`, `chartData`, `accentColor`, `fontFamily`
- Manim: `headline`, `formula`, `highlightColor`, `steps[]`
- AI: `prompt`, `voiceId`, `style`, `durationSeconds`

Each engine scene should:

1. Define sensible defaults in code
2. Merge overrides from `props` passed at render time
3. Document expected props in a comment or `props.schema.json` beside source

The **scene adaptor** (`backend/core/scenes/adaptor.py`) reads project scene JSON, selects
the correct engine, and passes `props` in the format that engine expects.

### Scene adaptor and rerender

**Adaptor:** `backend/core/scenes/adaptor.py`

- Reads `projects/<name>/scenes/<id>/config.json`
- Dispatches to `manim`, `remotion`, or `ai` render entrypoint
- Writes `render.mp4` to the path in `config.render.path`
- Updates `render.checksum` and `render.rendered_at`

**Rerender changed scenes:**

```bash
cd backend
uv run python -m core.scenes.rerender --project project_test_001
```

Options:

- `--scene <id>` — rerender one scene
- `--force` — rerender all scenes regardless of change detection
- `--compose` — after renders, re-insert scenes into the project video (uses core composition)

Change detection compares a hash of `props`, `timeline`, `transition`, `source_path`, and
engine source file mtime. Any change triggers a rerender.

After rerender, backend composition re-applies scene placement at `timeline.start_at_seconds`
with configured transitions — engines are not involved in that step.

---

## Assets library

Shared branding and reusable media live in `assets/` at the repo root. Engines may import
from `assets/` but must not duplicate binaries into engine folders.

---

## Agent responsibilities

| Agent context | Responsibility |
|---------------|----------------|
| Engine agent | Build scene code, accept props, render `render.mp4` |
| Backend core agent | Assembly, edit, compose, scene adaptor, rerender CLI |
| Planning agent (future) | Write scene JSON, set timing/props from transcript |
| This document | Keep engine boundaries and scene contract accurate |

When adding a new engine capability, update:

1. This file (`engines/AGENTS.md`)
2. Engine-local README if commands change
3. `backend/core/scenes/adaptor.py` if dispatch logic changes
4. Scene JSON schema examples in `projects/project_test_001/scenes/`

---

## Quick reference — what calls what

```text
plan.json / scenes/*.json
        │
        ▼
backend/core/scenes/rerender.py
        │
        ▼
backend/core/scenes/adaptor.py ──► engines/manim/scripts/render_scene.py
        │                          engines/remotion/ (future)
        │                          engines/ai/src/render.ts
        ▼
projects/.../scenes/<id>/render.mp4
        │
        ▼
backend/core/composition/ + assembly  ──►  final.mp4
```
