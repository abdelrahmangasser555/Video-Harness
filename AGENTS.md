# VideoOS — Agent Guide

VideoOS is an AI-powered video production system. It turns raw footage into structured, editable projects and eventually into polished branded videos with animations, transitions, and scene planning.

This document is the **top-level guide** for agents working anywhere in the repository. Backend-specific rules live in `backend/AGENTS.md` and `backend/core/AGENT.md`. Engine rules live in [`engines/AGENTS.md`](engines/AGENTS.md).

---

## Repository layout

```text
personal video automation/
  AGENTS.md                 # this file — project vision and pipeline
  backend/                  # Python orchestration, media utilities, tests
    core/                   # canonical reusable functions (engine-independent)
    integrations/
    tests/
    pyproject.toml
  engines/                  # rendering engines — see engines/AGENTS.md
    remotion/               # React UI & motion graphics (not initialized yet)
    manim/                  # Python / Manim CE
    ai/                     # TypeScript / Node AI assets
  projects/                 # declarative video projects (one folder per video)
  assets/                   # shared branding assets
```

---

## The three production steps (canonical pipeline)

Every standard talking-head or screen-recording project follows **three steps**. Each step
produces **one source of truth** — never duplicate or fork canonical files in place.

```text
  STEP 1 — ASSEMBLY          STEP 2 — EDITING           STEP 3 — FINAL
  ─────────────────          ────────────────           ──────────────
  raw/ clips                 assembled.mp4              edited.mp4
       │                          │                          │
       ▼                          ▼                          ▼
  per-clip transcript        pause/filler cut           plan + scenes
  (order & sequence)         layout sync w/ speech      render scenes
       │                     camera / split screen      compose final.mp4
       ▼                          │                          │
  assembled.mp4              edited.mp4                 final.mp4
```

### Step 1 — Assembly

**Input:** `raw/` footage  
**Output:** `out/assembled.mp4` (single canonical file)

Before merging clips, **transcribe each raw video** so the system knows:

- Clip order and who comes before whom
- Per-clip speech content for sequencing decisions

Then merge into one unedited `assembled.mp4`. No polish edits, no animations, no branding.

Supporting artifacts: `transcript.json`, `words.json`, `video_structure.json`, etc.

### Step 2 — Editing

**Input:** `out/assembled.mp4` + transcript artifacts  
**Output:** `out/edited.mp4` (single canonical file)

Content cleanup and layout sync:

- Remove pauses, filler, dead air
- Camera transitions and movements
- Split screen / PiP shown at the right time aligned with speech
- **No** animation scenes, **no** motion graphics

`assembled.mp4` is preserved and never overwritten.

### Step 3 — Final

**Input:** `out/edited.mp4` + scene plan  
**Output:** `out/final.mp4` (single canonical file)

Between Step 2 and Step 3:

1. **Plan** — what animations, where, how (synced to speech), props, transitions
2. **Render scenes** — engines produce `scenes/<id>/render.mp4` only
3. **Compose** — backend places scene renders on the `edited.mp4` timeline → `final.mp4`

### Dependency rules (critical)

| You change… | What reruns | What is untouched |
|-------------|-------------|---------------------|
| Raw footage or assembly config | Step 1 → 2 → 3 | — |
| Edit decisions (pauses, cuts) | Step 2 → 3 | Scene JSON / engine code |
| Scene props, timing, duration | Step 3 only | `edited.mp4` |
| Scene engine source code | That scene render → Step 3 compose | `edited.mp4` |

There is always **exactly one** `assembled.mp4`, **one** `edited.mp4`, and **one** `final.mp4`
per project under `out/`.

### Project modes without raw video

| Mode | Base timeline | Path to final |
|------|---------------|---------------|
| **Standard** | `raw/` → assembled → edited | edited + scenes → final |
| **Voiceover** | `out/voiceover.mp3` (no assembled/edited) | voice + scenes → final |
| **Fully animated** | No base video at all | scenes only → final |

Detected by `core.pipeline.detect_project_mode()`.

### Scene artifact rule

Each scene folder contains **only**:

- `config.json` — timeline, props, engine reference (tracked in git)
- `render.mp4` — the single rendered output (gitignored)

When a scene is updated, **all old artifacts are deleted** before rerender. No `.manim_media`,
no partial files, no sidecars. Caches live in `out/.scene_cache/` and `out/.engine_scratch/`.

---

## Typical `out/` artifacts

```text
assembled.mp4          # Step 1 — canonical merged source
edited.mp4             # Step 2 — canonical clean cut
final.mp4              # Step 3 — canonical export with scenes
transcript.json
words.json
video_structure.json
.scene_cache/          # render fingerprints (gitignored)
.engine_scratch/       # temporary engine output (gitignored)
```

Versioned exports may be copied as `final_v0_N.mp4` but `final.mp4` is always the current best.

---

## Python environment

- Python 3.12, **uv** only (never `pip install`)
- Run from `backend/`: `uv run python …`, `uv run pytest`
- Engine envs are separate: `engines/manim/` (uv), `engines/ai/` (npm)

---

## Phase map (implementation status)

| Step | Phase | Status |
|------|-------|--------|
| Assembly | Phase 1–2 | Partially implemented |
| Editing | Phase 3 | Implemented |
| Composition utilities | Phase 4 | Implemented (engine-independent) |
| Scene plan + render + final | Phase 5 | In progress (engines + adaptor) |

### Phase 0 — Raw intake and classification

Classify each raw clip (headshot, screen recording, B-roll, etc.) before assembly.

### Phase 4 — Composition utilities

FFmpeg-based transitions, layouts, hooks, overlays — used when composing `final.mp4`.
See `backend/core/AGENT.md`. **Not** the same as engine scene rendering.

### Engines

Remotion, Manim, and AI engines create scene renders only. See [`engines/AGENTS.md`](engines/AGENTS.md).

**Rerender changed scenes:**

```bash
cd backend
uv run python -m core.scenes.rerender --project project_test_001
```

---

## Phase rules (critical)

1. After assembly, later phases must **not** read `raw/` — use `assembled.mp4` or `edited.mp4`.
2. Transcript during assembly is for **sequencing**; full-package transcript on assembled video is Phase 2.
3. Editing must **not** add animations or engine scenes.
4. Scene changes must **not** trigger re-editing — only `final.mp4` rerender.
5. Core utilities must **never** import Remotion or Manim packages.
6. Engines create scenes/assets only; composition is **backend core**.

---

## Current implementation map

| Area | Location |
|------|----------|
| Canonical paths | `backend/core/pipeline/canon.py` |
| Scene adaptor | `backend/core/scenes/` |
| Assembly | `backend/core/assembly/` |
| Editing | `backend/core/editing/` |
| Composition | `backend/core/composition/` |
| Transcript | `backend/core/transcript/` |
| Engines | `engines/` |

---

## Running tests

```bash
cd backend
uv run pytest tests/test_phase1.py tests/test_phase2.py tests/test_phase3.py tests/test_scenes.py
```
