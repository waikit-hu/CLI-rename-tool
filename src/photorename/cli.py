"""Command-line interface for safely renaming JPEG photos."""

from __future__ import annotations

import argparse
import os
import sys
import uuid
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable, Iterable, List, Optional, Sequence, Tuple

from . import __version__


EXIF_DATETIME_ORIGINAL = 36867
SUPPORTED_SUFFIXES = {".jpg", ".jpeg"}


class PhotoRenameError(Exception):
    """An expected operational failure."""


@dataclass(frozen=True)
class RenamePlan:
    source: Path
    target: Path
    captured_at: datetime
    date_source: str


def parse_exif_datetime(value: object) -> Optional[datetime]:
    if isinstance(value, bytes):
        value = value.decode("ascii", errors="ignore")
    if not isinstance(value, str):
        return None
    try:
        return datetime.strptime(value.strip("\x00 "), "%Y:%m:%d %H:%M:%S")
    except ValueError:
        return None


def capture_time(path: Path) -> Tuple[datetime, str]:
    try:
        from PIL import Image, UnidentifiedImageError
    except ImportError as exc:
        raise PhotoRenameError(
            "Pillow is not installed; activate the project environment and run "
            "`python -m pip install -e .`"
        ) from exc

    try:
        with Image.open(path) as image:
            captured_at = parse_exif_datetime(image.getexif().get(EXIF_DATETIME_ORIGINAL))
    except (OSError, UnidentifiedImageError) as exc:
        raise PhotoRenameError(f"cannot read JPEG {path.name}: {exc}") from exc

    if captured_at is not None:
        return captured_at, "exif"
    return datetime.fromtimestamp(path.stat().st_mtime), "mtime"


def _next_available_name(stem: str, occupied: set[str]) -> str:
    suffix_number = 1
    while True:
        suffix = "" if suffix_number == 1 else f"_{suffix_number}"
        candidate = f"{stem}{suffix}.jpg"
        folded = candidate.casefold()
        if folded not in occupied:
            occupied.add(folded)
            return candidate
        suffix_number += 1


def build_plan(
    directory: Path,
    get_capture_time: Callable[[Path], Tuple[datetime, str]] = capture_time,
) -> Tuple[List[RenamePlan], List[str]]:
    if not directory.exists():
        raise PhotoRenameError(f"directory does not exist: {directory}")
    if not directory.is_dir():
        raise PhotoRenameError(f"not a directory: {directory}")

    entries = sorted(directory.iterdir(), key=lambda item: item.name.casefold())
    photos = [
        item
        for item in entries
        if item.is_file()
        and not item.is_symlink()
        and item.suffix.casefold() in SUPPORTED_SUFFIXES
    ]
    photo_names = {item.name.casefold() for item in photos}
    occupied = {
        item.name.casefold() for item in entries if item.name.casefold() not in photo_names
    }
    skipped = [item.name for item in entries if item.is_file() and item not in photos]
    plan: List[RenamePlan] = []

    for photo in photos:
        captured_at, date_source = get_capture_time(photo)
        stem = captured_at.strftime("%Y-%m-%d_%H-%M-%S")
        target_name = _next_available_name(stem, occupied)
        plan.append(
            RenamePlan(photo, directory / target_name, captured_at, date_source)
        )
    return plan, skipped


def _unique_temporary_path(source: Path) -> Path:
    while True:
        candidate = source.with_name(f".{source.name}.photorename-{uuid.uuid4().hex}.tmp")
        if not candidate.exists():
            return candidate


def apply_plan(plan: Iterable[RenamePlan]) -> None:
    moves = [item for item in plan if item.source != item.target]
    staged: List[Tuple[Path, Path, Path]] = []
    completed: List[Tuple[Path, Path, Path]] = []

    try:
        for item in moves:
            temporary = _unique_temporary_path(item.source)
            os.rename(item.source, temporary)
            staged.append((item.source, temporary, item.target))

        for original, temporary, target in staged:
            if target.exists():
                raise PhotoRenameError(f"target appeared during rename: {target.name}")
            os.rename(temporary, target)
            completed.append((original, temporary, target))
    except Exception as exc:
        for original, temporary, target in reversed(completed):
            if target.exists():
                os.rename(target, temporary)
        for original, temporary, _target in reversed(staged):
            if temporary.exists() and not original.exists():
                os.rename(temporary, original)
        if isinstance(exc, PhotoRenameError):
            raise
        raise PhotoRenameError(f"rename failed and was rolled back: {exc}") from exc


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="photorename",
        description="Rename JPEG photos using EXIF capture time or file mtime.",
    )
    parser.add_argument("directory", type=Path, nargs="?", help="photo directory")
    parser.add_argument(
        "--dry-run", action="store_true", help="preview changes without renaming files"
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def run(argv: Sequence[str] | None = None) -> int:
    parser = create_parser()
    args = parser.parse_args(argv)
    if args.directory is None:
        parser.error("the following arguments are required: directory")

    try:
        plan, skipped = build_plan(args.directory.expanduser())
        for name in skipped:
            print(f"[skip] {name} (not a JPEG)")
        for item in plan:
            label = "dry-run" if args.dry_run else "rename"
            print(
                f"[{label}] {item.source.name} -> {item.target.name} "
                f"({item.date_source})"
            )
        if not args.dry_run:
            apply_plan(plan)
        print(f"{len(plan)} photo(s) {'previewed' if args.dry_run else 'processed'}")
        return 0
    except PhotoRenameError as exc:
        print(f"photorename: error: {exc}", file=sys.stderr)
        return 1


def main() -> int:
    return run()
