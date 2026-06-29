# VideoOS Manim Engine

Python/Manim CE environment for explanatory and geometric animation scenes.

See [`../AGENTS.md`](../AGENTS.md) for responsibilities and scene workflow.

## Setup

```bash
cd engines/manim
uv sync
```

## Render a scene

```bash
uv run python scripts/render_scene.py \
  --project project_test_001 \
  --scene chapter_intro \
  --props projects/project_test_001/props/chapter_intro.json \
  --output ../../projects/project_test_001/scenes/chapter_intro/render.mp4
```

Scene Python files live in `projects/<project_name>/<scene_id>.py`.

Props JSON is merged into the scene at render time via `VIDEOOS_SCENE_PROPS` or `--props`.
