# Extended components

Place project-specific reusable pieces here:

```text
extended/<project_name>/<category>/<component_name>.py
```

Promote to `verified/` when ready:

```bash
uv run python scripts/promote_to_verified.py --category animations --name my_component --project my_project
```

This folder's contents are gitignored (except this README).
