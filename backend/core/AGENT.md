# VideoOS Core — Agent Guide

VideoOS is an AI-powered video production system. The backend orchestrates media analysis, planning, and utilities. Rendering engines are isolated and live outside the backend.

```text
backend/
engines/remotion/
engines/manim/
projects/
assets/
```

## Core Utilities

Core utilities are the **canonical reusable functions** of VideoOS.

- Always prefer **composition** and **reuse** existing utilities instead of rewriting logic.
- Core utilities are **engine-independent**.
- Core utilities must **never** depend on Remotion internals.
- Core utilities must **never** depend on Manim internals.

Core utilities operate only on:

- projects
- media
- assets
- metadata
- plans
- scenes

## Python Environment

- Python 3.12
- **uv** exclusively for package management — never use `pip install`
- Add packages: `uv add package`
- Dev packages: `uv add --dev package`
- Run scripts: `uv run python file.py`
- Run tests: `uv run pytest`
- Commit `pyproject.toml` and `uv.lock`; never commit `.venv/`

---

# Project Structure

```text
projects/

    project_xxx/

        config.json

        raw/

            *.mp4

            *.mov

            *.wav

        plan.json
        plan.md

        scenes/

            scene_id/

                config.json

                render.mp4

                thumbnail.png

                source/

                engine/

        scenes.json

        projections.json

        cut_outs.json

        out/

            final.mp4

            final_v0_1.mp4

            final_v0_2.mp4

            assembled.mp4

            edited.mp4

            transcript.srt

            transcript.json

            words.json

            frames/

            extracted_audio.wav
```

## Rules

- Projects are **declarative specifications**.
- Projects are **not** timelines.
- Projects are **not** Remotion compositions.
- Projects describe **intent**.
- Videos are **compiled artifacts**.

---

## config.json

Contains:

- style
- branding
- orientation
- fps
- resolution
- raw video locations

Example:

```json
{
  "style": "tech",
  "branding": {
    "primary_color": "#2563eb",
    "font": "Inter"
  },
  "orientation": "vertical",
  "fps": 30,
  "resolution": "1080x1920",
  "input": {
    "mode": "folder",
    "path": "./raw"
  }
}
```

---

## Scenes

Scenes are configurable. Each scene owns `config.json`.

Example:

```json
{
  "engine": "remotion",
  "entry": "scene.tsx",
  "props": {
    "title": {
      "type": "string",
      "value": "Revenue"
    },
    "theme": {
      "type": "select",
      "options": ["dark", "light"],
      "value": "dark"
    }
  }
}
```

Scene props should always describe editable configuration. Future dashboard applications will modify props and trigger rerenders. The rendered scene replaces the previous render.

---

## out/ folder

Each project owns `out/` for generated artifacts.

Examples:

```text
assembled.mp4
edited.mp4
transcript.srt
transcript.json
words.json
frames/
final_v0_1.mp4
final_v0_2.mp4
final.mp4
```

The newest version must always be copied to `final.mp4`.

Example:

```text
final_v0_3.mp4  →  copy  →  final.mp4
```

`final.mp4` always represents the current best export.

---

## Phase 1 — Project Loader

The first core utility category lives in `backend/core/media/`:

- `get_project()` — load and validate a project
- `load_project()` — parse `config.json` into a `Project` model
- `validate_project()` — verify layout and create missing directories
- `get_raw_videos()` — resolve configured raw video paths
- `save_project()` — persist project configuration
- `get_video_info()` — ffprobe metadata
- `extract_audio()` — write `out/extracted_audio.wav`
- `extract_frames()` — write `out/frames/`
- `classify_video_type()` — heuristic media classification
- `merge_videos()` — write `out/assembled.mp4`

All generated artifacts must be saved under the project's `out/` directory.

# Phase 2 Rules

- `assembled.mp4` becomes the **canonical project source** after assembly.
- After assembly, **no later phase should operate on raw videos**.
- Phase 2 outputs used by later phases:
  - `assembled.mp4` (input to Phase 3 editing)
  - `transcript.srt`
  - `transcript.json`
  - `words.json`
  - `scene_segments.json`
- Phase 3 editing operates only on `assembled.mp4`.
- After Phase 3, planning and animation operate on `edited.mp4` (see Editing Rules).

---

## Phase 2 — Assembly and Transcript Pipeline

Utilities live in `backend/core/assembly/` and `backend/core/transcript/`:

- `compose_base_video()` — produce `out/assembled.mp4` and `video_structure.json`
- `transcribe_video()` — WhisperX transcription of assembled video
- `generate_srt()` — write `out/transcript.srt`
- `generate_word_timestamps()` — write `out/words.json`
- `save_transcript()` — write `transcript.json`, `timestamps.json`, `language.json`
- `detect_scene_segments()` — write `scene_segments.json`

Phase 2 performs **no editing**, **no animations**, **no overlays**, **no branding**, and **no transitions**. It only synchronizes and composes media into the canonical source video.

### Transcript languages

Configure transcription in `config.json`:

```json
{
  "transcript": {
    "language": "mixed",
    "primary_language": "ar",
    "accuracy": "high",
    "model": "large-v3"
  }
}
```

Supported `transcript.language` values:

- `mixed` — recommended for Arabic speech with English words mixed in (default)
- `auto` — WhisperX auto detection
- `ar` — force Arabic decoding
- `en` — force English decoding

`primary_language: "ar"` keeps Arabic as the base while still allowing English words in the transcript. Word alignment uses Arabic or English models per segment based on script.

`accuracy: "high"` increases beam search width for better Arabic recognition. Default Whisper model is `large-v3` (override with `transcript.model` or `VIDEOOS_WHISPER_MODEL`).

Explicit `transcribe_video(project, language="mixed")` overrides project config. JSON and SRT outputs are UTF-8.

---

## Phase 3 — Editing Pipeline

Utilities live in `backend/core/editing/`:

- `detect_pauses()` — silence detection via FFmpeg `silencedetect` with librosa fallback
- `detect_transcript_gaps()` — dead air between transcript speech segments
- `detect_fillers()` — rule-based filler detection from `transcript.json`
- `build_edit_decisions()` — conservative merge of pause and filler removals
- `trim_video_segments()` — FFmpeg segment export and concat
- `apply_edits()` — apply `edit_decisions.json` to `assembled.mp4`
- `clean_video()` — orchestrate the full Phase 3 pipeline
- `save_edit_decisions()` — write editing artifacts and reports

Phase 3 performs **content cleanup only** — pause and filler removal. No animations, overlays, branding, or scene planning.

Default editing settings:

- `minimum_pause_duration`: 1.2 seconds
- `maximum_cut_duration`: 5.0 seconds
- intro/outro protection: first and last 3 seconds are never cut

Outputs in `out/`:

```text
edited.mp4
edit_decisions.json
removed_segments.json
editing_report.md
editing_report.json
```

# Editing Rules

- `edited.mp4` becomes the **canonical video source** after Phase 3.
- `assembled.mp4` remains preserved and must **never** be overwritten.
- Future planning phases must always consume:
  - `edited.mp4`
  - `transcript.json`
  - `words.json`
- Future animation phases must consume:
  - `edited.mp4`
- Future scene generation must consume:
  - `edited.mp4`
- `edited.mp4` represents the clean source of truth for all creative phases.

---

## Phase 4 — Composition Utilities

Utilities live in `backend/core/composition/`:

- `transitions/` — FFmpeg xfade transitions between clips
- `overlays/` — video, image, text, logo, branding overlays (**aspect ratio preserved**)
- `layouts/` — picture-in-picture, split screen, headshot layouts, **YouTube speaker layout**
- `layouts/youtube_layout.py` — `youtube_speaker_animation_layout()` smooth talk → center animation → speaker moves to pip
- `animation/` — zoom, pan, opacity, shake, rotate, blur motion
- `hooks/` — timed pattern interrupts (`punch_in`, `crash_zoom`, `shake`, `flash`, etc.)
- `audio/` — sound effects, background music, ducking, fades
- `layers/` — declarative layer stacks and rendering
- `effects/` — blur, vignette, glow, chroma key, gradients
- `compose.py` — `compose_scene`, `compose_project`, scene splicing helpers
- `testing/` — synthetic media generators (optional dev use)

Phase 4 utilities are **engine-independent**. They must not depend on Remotion or Manim.

### Aspect ratio rules

- **PiP and overlays** never stretch the source. `compute_fit_dimensions()` scales to a
  canvas fraction while preserving the original width/height ratio.
- **Split screen** letterboxes each side (decrease + pad), no cropping.
- **YouTube layout** keeps speaker audio on the speaker track even when animation covers the frame.

### YouTube layout timeline (`youtube_speaker_animation_layout`)

Configure via `YoutubeLayoutConfig`:

1. Speaker alone, centered and letterboxed.
2. Animation fades into the center.
3. Speaker smoothly moves from center to a corner pip (aspect preserved).
4. Speaker audio continues throughout.

### Phase 4 test

Single configurable integration test: `backend/tests/test_phase4.py`

All variables are at the top of that file (resolution, raw clip names, pip corner,
transition demos, timing). Outputs go to `projects/<project>/out/phase4/`.

```text
phase4_final.mp4          # main YouTube layout (talk → animation → pip)
pip_top_right.mp4         # static corner demos (optional)
pip_top_left.mp4
pip_bottom_right.mp4
pip_bottom_left.mp4
split_screen.mp4          # animation left, speaker right
transition_fade.mp4       # transition demos (optional)
transition_slide_left.mp4
phase4_report.json
```

Default test canvas: **1920x1080** (YouTube landscape) at **30 fps**.

The Phase 4 test uses **one raw speaker clip** plus a **synthetic wide reveal animation**
(`generate_wide_reveal_animation`). Modern transitions use FFmpeg `easing` curves;
in-clip animations use `zoompan` with `d=1` so frames keep advancing (no frozen output).

### Hooks (`hooks/hooks.py`)

Hooks are **fixed timed effects** applied at a specific second — pattern interrupts common
in short-form and YouTube edits:

| Hook | Effect |
|------|--------|
| `punch_in` | Fast aggressive zoom-in |
| `crash_zoom` | Harder, snappier crash zoom |
| `punch_out` | Quick zoom-out snap |
| `slow_push` | Gradual push-in over the hook duration |
| `double_punch` | Two quick punches back-to-back |
| `shake` | Horizontal camera shake |
| `whip_shake` | Aggressive whip + vertical jitter |
| `flash` | Brief white flash overlay |
| `zoom_pulse` | Zoom in and back within the window |

Configure via `VideoHook` in `core/models/composition.py`. Apply with `apply_hook()` or
`apply_hooks()` (multiple hooks in one pass). The Phase 4 test writes `hooks_showcase.mp4`
with hooks at staggered intervals and different intensities.

