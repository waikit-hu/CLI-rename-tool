# Photorename project instructions

These instructions apply to this repository and all descendants.

## Mission and scope

- Maintain a small, personal macOS-friendly Python CLI that renames JPEG files from capture time.
- Keep v1 focused on a demonstrable local workflow. Do not add GUI, cloud storage, RAW/HEIC support, recursive traversal, configuration files, or an installer unless explicitly requested.
- Treat `README.md` as the user-facing specification and `skills/photorename-cli/SKILL.md` as the reusable maintenance workflow.

## Safety invariants

- Never modify the repository's sample JPG files during development or tests.
- Test real renames only on disposable copies in a temporary directory.
- Never overwrite an existing path. Preserve every original if an operation fails.
- Keep `--dry-run` output explicit about whether each timestamp came from EXIF or file mtime.
- Do not recurse into subdirectories in v1.

## Implementation conventions

- Support Python 3.9 or newer.
- Use `argparse`, `pathlib`, and Pillow; do not add a second EXIF library.
- Keep CLI behavior in `src/photorename/cli.py` and expose the `photorename` console script through `pyproject.toml`.
- Use deterministic filename allocation: `YYYY-MM-DD_HH-MM-SS.jpg`, then `_2`, `_3`, and so on.
- Return exit code 0 for success, 1 for operational failures, and let `argparse` use 2 for invalid arguments.

## Verification

Run these checks after relevant changes:

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 -m photorename --help
PYTHONPATH=src python3 -m photorename --version
```

Only run an end-to-end apply test against a newly created temporary directory containing copies.
