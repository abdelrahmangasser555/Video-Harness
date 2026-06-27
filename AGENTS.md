# VideoOS — Agent Guide

VideoOS is an AI-powered video production system. It turns raw footage into structured, editable projects and eventually into polished branded videos with animations, transitions, and scene planning.

This document is the **top-level guide** for agents working anywhere in the repository. Backend-specific rules also live in `backend/AGENTS.md` and `backend/core/AGENT.md`.

---

## Repository layout

```text
personal video automation/
  AGENTS.md                 # this file — project vision and pipeline outline
  backend/                  # Python orchestration, media utilities, tests
    core/                   # canonical reusable functions (engine-independent)
    engines/                # rendering engines (Remotion, Manim) — isolated
    integrations/           # external APIs (Gemini, etc.)
    tests/
    main.py                 # dependency validation entrypoint
    pyproject.toml
    uv.lock
  projects/                 # declarative video projects (one folder per video)
    project_xxx/
      config.json           # style, branding, input, transcript, assembly intent
      raw/                  # source footage (gitignored media)
      plan.json / plan.md   # generated edit and animation plan
      scenes/               # per-scene configs and renders
      out/                  # generated artifacts (gitignored)
  assets/                   # shared branding assets
```

### Project folder rules

- Projects are **declarative specifications**, not timelines or render compositions.
- Projects describe **intent**; videos under `out/` are **compiled artifacts**.
- Only JSON specs and `scenes/` metadata are tracked in git; `raw/`, `out/`, and media files are ignored.
- Each project owns an `out/` directory for all generated files.

### Typical `out/` artifacts

```text
assembled.mp4          # canonical merged source (Phase 1–2)
edited.mp4             # cleaned cut (future Phase 3)
transcript.srt
transcript.json
words.json
timestamps.json
language.json
video_structure.json
scene_segments.json
frames/
extracted_audio.wav
final.mp4              # always the current best export
final_v0_1.mp4         # versioned exports
```

---

## Python environment

- Python 3.12, **uv** only (never `pip install`)
- Run from `backend/`: `uv run python …`, `uv run pytest`
- On Windows, FFmpeg **shared** DLLs are required for some native packages — see `backend/AGENTS.md`

---

## Pipeline vision (target end-to-end flow)

The full VideoOS pipeline is **not fully implemented yet**. The sections below describe the intended agent workflow. Implement only the phase you are assigned; do not skip ahead.

### Phase 0 — Raw intake and classification

Before any plan, merge, or animation work, inspect raw footage:

- Extract frames / shots from each raw clip
- Classify clip type: **screen recording**, **headshot / talking head**, **voice-only**, **B-roll**, **mixed**, etc.
- The detected format drives every later decision — layout, transitions, whether animations overlay the video or appear as cutouts, and how multiple clips combine on a timeline

Raw classification must happen **before** reading or applying `plan.json`.

### Phase 1 — Assembly (canonical base video)

Merge raw inputs into **one complete unedited video** (`assembled.mp4`):

- Combine multiple clips on a timeline when needed
- Apply layout rules from `config.json` → `assembly` (e.g. headshot + screen recording with transitions)
- Respect user intent such as “only me on camera” vs picture-in-picture
- **No** polish edits, **no** animations, **no** branding overlays in this step

Output: `assembled.mp4`, `video_structure.json`, supporting media (`extracted_audio.wav`, `frames/`, etc.)

**Status:** partially implemented (`compose_base_video`, `merge_videos`, `classify_video_type`)

### Phase 2 — Transcript and timing (no creative edits)

On the assembled video, produce a full transcript package:

- Speech-to-text with word-level timestamps
- Mixed Arabic/English support (`transcript.language: "mixed"`)
- SRT, JSON, words, language metadata, scene segment hints

**No** cutting, **no** animations, **no** branding. This is synchronization and text extraction only.

**Status:** implemented (`transcribe_video`, `generate_srt`, `save_transcript`, `detect_scene_segments`)

**Status:** implemented (`clean_video`, pause/filler detection, `edited.mp4` output)

### Phase 3 — Clean edit (content edit only)

Operate on `assembled.mp4` + transcript artifacts:

- Remove pauses, filler, false starts, and dead air
- Produce `edited.mp4` — clean and clear, still **no** animations or motion graphics

**Status:** implemented (`backend/core/editing/`)

### Phase 4 — Planning (sections, transitions, animations)

With a clean video and transcript, generate the creative plan:

- Sections and scene boundaries
- Transition types (each with preset configuration in project/scene config)
- Animation placement relative to the clean video timeline
- Branding kit from project `style` and `branding`
- Per-animation decisions: in-video overlay vs separate cutout vs full-screen insert
- Background, transition timing, and cutout behavior controlled via config (later via a local dashboard)

Outputs: `plan.json`, `plan.md`, `scenes/`, `scenes.json`, `projections.json`

**Status:** not yet implemented

### Phase 5 — Render and version

- Render scenes via Remotion / Manim engines
- Compose final output, version as `final_v0_N.mp4`
- Copy latest to `final.mp4`

**Status:** not yet implemented

### Future — Local dashboard

A local UI will open projects, preview artifacts, edit scenes, tweak configs, and re-run phases. Config files written now should stay dashboard-friendly (explicit props, documented option references).

---

## Phase rules (critical)

1. After assembly, **later phases must not read raw videos** — use `assembled.mp4` (or `edited.mp4` after Phase 3).
2. Phase 2 must **not** edit video content.
3. Phase 3 must **not** add animations or branding.
4. Phase 4 plans only; rendering happens in Phase 5.
5. Core utilities in `backend/core/` must **never** depend on Remotion or Manim internals.

---

## Current implementation map

| Area | Location | Key functions |
|------|----------|---------------|
| Project loader | `backend/core/media/` | `get_project`, `load_project`, `validate_project` |
| Video utilities | `backend/core/media/video.py` | `get_video_info`, `extract_audio`, `extract_frames`, `merge_videos`, `classify_video_type` |
| Assembly | `backend/core/assembly/` | `compose_base_video` |
| Transcript | `backend/core/transcript/` | `transcribe_video`, `generate_srt`, `save_transcript`, `detect_scene_segments` |
| Models | `backend/core/models/` | Pydantic project and transcript schemas |
| Tests | `backend/tests/` | pytest + Rich demo scripts |
| Test project | `projects/project_test_001/` | integration fixture with sample raw videos |

---

## Transcript configuration (quick reference)

See `transcript_options_reference` in any project `config.json` for inline documentation.

| Field | Values | Notes |
|-------|--------|-------|
| `language` | `auto`, `ar`, `en`, `mixed` | Use `mixed` for Arabic with embedded English terms |
| `primary_language` | `ar`, `en` | Tie-breaker for mixed-script alignment |
| `model` | `tiny` … `large-v3` | Default `medium`; tests use `VIDEOOS_WHISPER_MODEL=tiny` |
| `accuracy` | `standard`, `high` | Higher beam search for difficult audio |
| `hotwords` | string list | Technical English terms to preserve |
| `mixed_chunk_seconds` | 5–30 | Smaller = more frequent language re-detection |

---

## Running the Phase 2 demo

```bash
cd backend
uv run python tests/run_full_pipeline.py
```

Integration tests (one file per phase, configured via `tests/test_config.py`):

```bash
cd backend
uv run pytest tests/test_phase1.py tests/test_phase2.py tests/test_phase3.py
```
