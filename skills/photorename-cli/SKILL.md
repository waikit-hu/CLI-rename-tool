---
name: photorename-cli
description: Develop, review, test, or demo this repository's Python photo-renaming CLI. Use for changes to EXIF/mtime date selection, collision-safe JPEG renaming, argparse behavior, dry-run/apply output, packaging, tests, or project documentation in the photorename repository.
---

# Photorename CLI

Maintain the v1 CLI without expanding its frozen scope. Read the repository `AGENTS.md` and `README.md` before changing code.

## Workflow

1. Inspect `src/photorename/cli.py`, `pyproject.toml`, and relevant tests.
2. Preserve these invariants:
   - Prefer EXIF `DateTimeOriginal`; use mtime only when that value is absent or invalid.
   - Rename only direct-child `.jpg` and `.jpeg` files.
   - Format names as `YYYY-MM-DD_HH-MM-SS.jpg`, then `_2`, `_3`, and so on.
   - Never overwrite any existing non-source path.
   - Include `exif` or `mtime` in every planned rename line.
   - Leave unreadable JPEGs untouched and return an operational error.
3. Make the smallest coherent change. Use Pillow as the only EXIF library.
4. Add or update a focused `unittest` for behavior changes.
5. Run:

```sh
python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 -m photorename --help
PYTHONPATH=src python3 -m photorename --version
```

6. For an apply demo, create a temporary directory and copy test images into it. Never apply renames to the repository JPG files.

## Review checks

- Treat loss, overwrite, partial rename, or editing original samples as release-blocking.
- Treat recursive scanning or v2 features as out of scope unless explicitly requested.
- Keep Python 3.9 compatibility; avoid `X | None` annotations and other newer-only syntax.
- Keep README commands copy-pasteable and state whether new software is required.
