# VideoOS Backend — Agent Guide

AI-powered video generation platform backend.

## Layout

```text
backend/
  core/
    scenes/          # scene adaptor, rerender CLI (orchestrates engines/)
  integrations/
  projects/
  tests/
  main.py          # environment validation entrypoint
  pyproject.toml
  uv.lock
engines/             # isolated render environments — see engines/AGENTS.md
  remotion/
  manim/
  ai/
```

# Python Environment

- **uv** is the official package manager for this project. All agents must use uv exclusively.
- **`pyproject.toml`** is the source of truth for dependencies and project metadata.
- **`uv.lock`** must be committed to version control so environments are reproducible.
- **`.venv`** must never be committed; it is created locally by `uv sync`.
- **Never use `pip install`** or create `requirements.txt` files. Add dependencies with:

  ```bash
  uv add package-name
  uv add --dev package-name   # development dependencies
  ```

- Synchronize the environment with `uv sync`.
- Run scripts with `uv run python file.py` or `uv run pytest`.
- All future agents should assume uv usage for any Python package or environment task.

## Engines (rendering layer)

Rendering engines live at the **repo root** in `engines/`, not inside `backend/`.
Each engine has its own environment (uv for Manim, npm for AI and Remotion).

- **Canonical guide:** [`engines/AGENTS.md`](../engines/AGENTS.md)
- Engines create **scenes** and **AI assets** only.
- Backend `core/scenes/` adapts project scene JSON → engine render commands.
- Rerender changed scenes:

  ```bash
  cd backend
  uv run python -m core.scenes.rerender --project project_test_001
  ```

Do not put Manim or Remotion dependencies in `backend/pyproject.toml`.

## Canonical pipeline

See root [`AGENTS.md`](../AGENTS.md) and `core/pipeline/canon.py`.

- **One** `out/assembled.mp4`, **one** `out/edited.mp4`, **one** `out/final.mp4` per project.
- Scene changes rerender `final.mp4` only — never `edited.mp4`.
- Edit changes rerun editing and final — never engine scene source.

On Windows, native packages (for example `torchcodec` / `sentence-transformers`) require an FFmpeg **shared** build with DLLs in `bin/`. The essentials FFmpeg build is not sufficient for those imports. Either:

- set `VIDEOOS_FFMPEG_SHARED_BIN` to the shared FFmpeg `bin` directory, or
- extract a shared build under `backend/.ffmpeg-shared/` (gitignored).
