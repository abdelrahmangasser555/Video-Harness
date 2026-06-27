# VideoOS Backend — Agent Guide

AI-powered video generation platform backend.

## Layout

```text
backend/
  core/
  engines/
  integrations/
  projects/
  tests/
  main.py          # environment validation entrypoint
  pyproject.toml
  uv.lock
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

On Windows, native packages (for example `torchcodec` / `sentence-transformers`) require an FFmpeg **shared** build with DLLs in `bin/`. The essentials FFmpeg build is not sufficient for those imports. Either:

- set `VIDEOOS_FFMPEG_SHARED_BIN` to the shared FFmpeg `bin` directory, or
- extract a shared build under `backend/.ffmpeg-shared/` (gitignored).
