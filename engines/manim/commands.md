# Manim engine commands

All commands run from `engines/manim/` unless noted.

```bash
cd engines/manim
```

---

## Environment

| Command | Description |
|---------|-------------|
| `uv sync` | Install / update the Manim Python environment |

---

## Project scenes

Render a scene for a VideoOS project (called by backend adaptor or manually):

```bash
uv run python scripts/render_scene.py \
  --project project_test_001 \
  --scene chapter_intro \
  --props projects/project_test_001/props/chapter_intro.json \
  --output ../../projects/project_test_001/scenes/chapter_intro/render.mp4 \
  --quality m
```

| Flag | Description |
|------|-------------|
| `--project` | VideoOS project name |
| `--scene` | Scene id (matches `projects/<project>/<scene>.py`) |
| `--props` | JSON props file (optional) |
| `--output` | Destination `render.mp4` path |
| `--media-dir` | Scratch folder for Manim media (optional) |
| `--quality` | `l` / `m` / `h` / `p` / `k` (default `m` = 720p30) |

---

## Component library

### Library layout

```text
components/
  verified/          # production components (tracked in git)
    animations/
    transitions/
    shapes/
    utilities/
    wrappers/
  extended/          # per-project experiments (gitignored)
    <project_name>/
      <category>/
  renders/           # preview videos per component (gitignored mp4)
    <component_name>/
      preview.mp4
templates/
  verified/          # large multi-step sequences
  extended/          # per-project templates (gitignored)
```

**Rules**

- Scenes should compose **verified components** — do not reimplement logic inline when a component exists.
- New reusable pieces start in `extended/<project>/` for that project only.
- Promote to `verified/` when ready for global use.
- Each component module documents props in its top docstring and exposes a `*Props` dataclass.
- Components with `PreviewScene` must also export `PREVIEW_PROPS` (used for `renders/<name>/props.json`).

### Sync component preview renders

Re-render all verified component preview videos (medium quality by default):

```bash
uv run python scripts/sync_component_renders.py
```

| Flag | Description |
|------|-------------|
| `--quality` | Manim quality flag (default `m`) |
| `--only` | Single component name, e.g. `fade_in_title` |
| `--variant` | Single preview variant, e.g. `grid_bg` (requires `PREVIEW_VARIANTS` on component) |
| `--category` | Limit to `animations`, `transitions`, or `shapes` |

Output: `components/renders/<component_name>/preview.mp4` and `props.json` (the props used for that preview).

Components with `PREVIEW_VARIANTS` also emit `preview_<variant>.mp4` and `props_<variant>.json` per variant.

Utilities and wrappers (no preview video) are skipped.

### Promote extended → verified

```bash
uv run python scripts/promote_to_verified.py \
  --kind component \
  --category animations \
  --name my_custom_card \
  --project project_test_001
```

Template promotion:

```bash
uv run python scripts/promote_to_verified.py \
  --kind template \
  --name chapter_full_reveal \
  --project project_test_001
```

---

## Backend integration

Rerender project scenes from the backend:

```bash
cd backend
uv run python -m core.scenes.rerender --project project_test_001
```

---

## Verified components (initial set)

| Name | Category | Purpose |
|------|----------|---------|
| `fade_in_title` | animations | Title + subtitle with Write, grid/dotted bg, optional zoom punch |
| `dual_column_lists` | animations | Two tinted columns (adv/dis or any pair) with timed/sequential Write |
| `comparison_list` | animations | Benchmark table — boolean, rank, or number rows at explicit times |
| `text_list` | animations | Title moves top-left then bullet/numbered list with timed reveals |
| `graph_nodes` | animations | Node tree — root center reveal, children branch with edges |
| `equation_step` | animations | LaTeX equation write-in |
| `slide_up` | transitions | Fade in from below |
| `jump_in` | transitions | Bounce scale entrance |
| `glide_to` | transitions | Move between positions |
| `labeled_arrow` | shapes | Arrow + label group |
| `backgrounds` | utilities | Solid / grid / dotted full-frame backgrounds |
| `zoom_in_on_text` | utilities | Cinematic zoom punch after text appears |
| `timed_reveal` | utilities | Absolute-time or sequential Write scheduling |
| `rtl_text` | utilities | Arabic RTL via Pango logical order + `make_text` / `make_list_line` |
| `image_display` | utilities | Load local path or URL into ``ImageMobject`` |
| `background_wrapper` | wrappers | Mix-in background props (none/solid/grid/dotted) for any animation |
| `axes_helper` | utilities | Styled Axes builder |
| `calculus_labels` | utilities | Derivative / integral LaTeX strings |
| `interpolation` | utilities | lerp, smoothstep, clamp |
| `props_merge` | utilities | Prop dataclass helpers |

---

## Importing in scene code

```python
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # engines/manim

from components.verified.animations.fade_in_title import (
    FadeInTitleProps,
    build_fade_in_title,
    play_fade_in_title,
)
```
