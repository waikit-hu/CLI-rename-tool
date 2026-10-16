import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from photorename.cli import apply_plan, build_plan, run


class PlanTests(unittest.TestCase):
    def test_build_plan_uses_stable_collision_suffixes_and_skips_non_jpeg(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            first = root / "A.JPG"
            second = root / "b.jpeg"
            first.write_bytes(b"first")
            second.write_bytes(b"second")
            (root / "notes.txt").write_text("keep", encoding="utf-8")
            stamp = datetime(2026, 5, 24, 11, 55, 25)

            plan, skipped = build_plan(root, lambda _path: (stamp, "exif"))

            self.assertEqual(
                [item.target.name for item in plan],
                ["2026-05-24_11-55-25.jpg", "2026-05-24_11-55-25_2.jpg"],
            )
            self.assertEqual(skipped, ["notes.txt"])

    def test_existing_non_source_name_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            (root / "source.JPG").write_bytes(b"source")
            occupied = root / "2026-05-24_11-55-25.jpg"
            occupied.mkdir()
            stamp = datetime(2026, 5, 24, 11, 55, 25)

            plan, _ = build_plan(root, lambda _path: (stamp, "mtime"))
            self.assertEqual(plan[0].target.name, "2026-05-24_11-55-25_2.jpg")
            apply_plan(plan)

            self.assertTrue(occupied.is_dir())
            self.assertEqual((root / plan[0].target.name).read_bytes(), b"source")

    def test_apply_handles_targets_that_are_current_source_names(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            first = root / "2026-05-24_11-55-25.jpg"
            second = root / "later.JPG"
            first.write_bytes(b"first")
            second.write_bytes(b"second")
            times = {
                first.name: datetime(2026, 5, 24, 11, 55, 26),
                second.name: datetime(2026, 5, 24, 11, 55, 25),
            }

            plan, _ = build_plan(root, lambda path: (times[path.name], "exif"))
            apply_plan(plan)

            self.assertEqual((root / "2026-05-24_11-55-25.jpg").read_bytes(), b"second")
            self.assertEqual((root / "2026-05-24_11-55-26.jpg").read_bytes(), b"first")


class CliTests(unittest.TestCase):
    def test_dry_run_never_applies_the_plan(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            photo = root / "photo.JPG"
            photo.write_bytes(b"photo")
            plan, _ = build_plan(
                root,
                lambda _path: (datetime(2026, 5, 24, 11, 55, 25), "exif"),
            )
            output = StringIO()

            with patch("photorename.cli.build_plan", return_value=(plan, [])):
                with patch("photorename.cli.apply_plan") as mocked_apply:
                    with redirect_stdout(output):
                        result = run([str(root), "--dry-run"])

            self.assertEqual(result, 0)
            mocked_apply.assert_not_called()
            self.assertTrue(photo.exists())
            self.assertIn("(exif)", output.getvalue())

    def test_dry_run_does_not_change_file(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            photo = root / "photo.JPG"
            photo.write_bytes(b"not a jpeg")
            before = sorted(item.name for item in root.iterdir())
            output = StringIO()

            with redirect_stdout(output):
                result = run([str(root), "--dry-run"])

            # The unreadable JPEG is reported safely rather than renamed.
            self.assertEqual(result, 1)
            self.assertEqual(sorted(item.name for item in root.iterdir()), before)

    def test_missing_directory_returns_operational_error(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            missing = Path(temporary_directory) / "missing"
            self.assertEqual(run([str(missing), "--dry-run"]), 1)


if __name__ == "__main__":
    unittest.main()
