# photorename

`photorename` is a small personal CLI that renames JPEG photos by capture time. It uses EXIF `DateTimeOriginal` when available and falls back to the file modification time.

## Safety contract

- v1 scans only the selected directory, never its subdirectories.
- Existing files are never overwritten.
- Name collisions receive `_2`, `_3`, and later suffixes.
- Use `--dry-run` before every real photo batch. The preview reports `exif` or `mtime` for each date.
- Develop and test with copies, not the only copy of a photo library.

The output format is `YYYY-MM-DD_HH-MM-SS.jpg`.

## Requirements

- macOS, Linux, or Windows
- Python 3.9 or newer
- Pillow (installed by the project command below)

VS Code is optional and is not required to install, run, preview, or test this CLI. Git is useful for version control but is not a runtime dependency. ExifTool is not used.

## Set up

From this directory:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

If choosing a new Python installation, Python 3.11 or newer is recommended. The macOS system Python 3.9 can run this v1, but keeping project dependencies in `.venv` is important.

## Demo

Always work with disposable copies:

```sh
photorename --help
photorename ./samples --dry-run
photorename ./samples
```

A preview line looks like:

```text
[dry-run] IMG_0001.JPG -> 2026-05-24_11-55-25.jpg (exif)
```

Files that are not `.jpg` or `.jpeg` are skipped with a message. Files without a usable EXIF capture time use their mtime. Unreadable JPEGs produce an error and are not renamed.

## Development

The test suite uses temporary directories and does not touch the JPG files in the repository:

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 -m photorename --version
```

The project-local Codex workflow is in `skills/photorename-cli/SKILL.md`.

## Frozen v1 scope

The first demo includes help/version output, EXIF and mtime selection, dry-run, apply, collision suffixes, non-overwrite behavior, and clear errors. Recursive mode, custom patterns, undo logs, HEIC, RAW, a GUI, cloud features, and packaging as a single binary belong to a later version.
