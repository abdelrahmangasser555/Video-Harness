# VideoOS Manim Engine

Python/Manim CE environment with a **component library** and **template library**.

See [`commands.md`](commands.md) for every CLI command.

## Library layers

1. **Components** (`components/verified/`) — small reusable primitives: animations, transitions, shapes, utilities.
2. **Templates** (`templates/verified/`) — large multi-step sequences built from components.
3. **Project scenes** (`projects/<name>/`) — scene files that compose components (+ raw Manim when needed).

Extended tiers (`components/extended/`, `templates/extended/`) hold per-project experiments until promoted.

## Setup

```bash
cd engines/manim
uv sync
```

## Quick start

```bash
# Sync component preview videos
uv run python scripts/sync_component_renders.py

# Render a project scene
uv run python scripts/render_scene.py --project project_test_001 --scene chapter_intro \
  --props projects/project_test_001/props/chapter_intro.json \
  --output ../../projects/project_test_001/scenes/chapter_intro/render.mp4
```
