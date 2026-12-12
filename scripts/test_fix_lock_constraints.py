"""Tests for fix_lock_constraints.py (no tofu needed)."""

import contextlib
import io
import runpy
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_infra as c  # noqa: E402
import fix_lock_constraints as f  # noqa: E402

# A Windows checkout may hold these with CRLF; the tests start from LF and add CRLF themselves.
VERSIONS = (c.INFRA / "versions.tf").read_bytes().decode("utf-8").replace("\r\n", "\n")
LOCK = (c.INFRA / ".terraform.lock.hcl").read_bytes().decode("utf-8").replace("\r\n", "\n")
STALE_LINE = 'constraints = "~> 8.9.0"'
GOOD_LINE = 'constraints = "~> 8.12.0"'
STALE = LOCK.replace(GOOD_LINE, STALE_LINE, 1)


def run_fix(lock_text: str, versions_text: str = VERSIONS) -> tuple[bool, str, bytes, bytes]:
    """Run the fixer on a scratch infra folder. Returns ok, output, lock bytes, and the check's output."""
    with tempfile.TemporaryDirectory() as d:
        lock_path = Path(d) / ".terraform.lock.hcl"
        lock_path.write_bytes(lock_text.encode("utf-8"))
        (Path(d) / "versions.tf").write_bytes(versions_text.encode("utf-8"))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            ok = f.fix_lock_constraints(Path(d))
        after = lock_path.read_bytes()
        check = io.StringIO()
        with contextlib.redirect_stdout(check):
            passes = c.check_lock_constraints(Path(d))
        return ok, out.getvalue(), after, passes


class FixLockConstraints(unittest.TestCase):
    def test_fixture_is_stale_and_committed_files_are_not(self):
        self.assertNotEqual(STALE, LOCK)
        self.assertEqual(run_fix(LOCK)[3], True)

    def test_only_the_stale_line_changes_and_the_check_then_passes(self):
        ok, out, after, passes = run_fix(STALE)
        self.assertTrue(ok)
        self.assertEqual(after, LOCK.encode("utf-8"))  # byte for byte the correct lock
        self.assertTrue(passes)
        self.assertEqual(out, 'fixed: hashicorp/google: constraints = "~> 8.9.0" is now "~> 8.12.0"\n')

    def test_the_check_fails_before_and_names_the_command(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / ".terraform.lock.hcl").write_text(STALE, encoding="utf-8")
            (Path(d) / "versions.tf").write_text(VERSIONS, encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertFalse(c.check_lock_constraints(Path(d)))
        self.assertIn("run `python scripts/fix_lock_constraints.py`", out.getvalue())

    def test_several_stale_lines_are_all_fixed(self):
        lock = STALE.replace('constraints = "~> 2.8.1"', 'constraints = "~> 2.0.0"', 1)
        ok, out, after, passes = run_fix(lock)
        self.assertTrue(ok)
        self.assertEqual(after, LOCK.encode("utf-8"))
        self.assertTrue(passes)
        self.assertEqual(out.count("fixed:"), 2)

    def test_edits_of_different_lengths_do_not_move_each_other(self):
        lock = (LOCK.replace('constraints = "~> 5.29.0"', 'constraints = "~> 5.0"')
                .replace('constraints = "~> 2.8.1"', 'constraints = "~> 2.8.100000"')
                .replace(GOOD_LINE, 'constraints = "x"'))
        self.assertEqual(lock.count('constraints = "x"'), 2)  # google and google-beta, same text
        ok, out, after, passes = run_fix(lock)
        self.assertTrue(ok)
        self.assertEqual(after, LOCK.encode("utf-8"))
        self.assertTrue(passes)
        self.assertEqual(out.count("fixed:"), 4)

    def test_a_correct_lock_is_left_untouched_and_prints_nothing(self):
        ok, out, after, passes = run_fix(LOCK)
        self.assertTrue(ok)
        self.assertEqual(out, "")
        self.assertEqual(after, LOCK.encode("utf-8"))
        self.assertTrue(passes)

    def test_a_file_that_is_not_stale_is_not_rewritten(self):
        with tempfile.TemporaryDirectory() as d:
            lock = Path(d) / ".terraform.lock.hcl"
            lock.write_text(LOCK, encoding="utf-8")
            (Path(d) / "versions.tf").write_text(VERSIONS, encoding="utf-8")
            before = lock.stat().st_mtime_ns
            with contextlib.redirect_stdout(io.StringIO()):
                f.fix_lock_constraints(Path(d))
            self.assertEqual(lock.stat().st_mtime_ns, before)

    def test_crlf_line_endings_are_kept(self):
        crlf = STALE.replace("\n", "\r\n")
        ok, _, after, passes = run_fix(crlf)
        self.assertTrue(ok)
        self.assertEqual(after, LOCK.replace("\n", "\r\n").encode("utf-8"))
        self.assertTrue(passes)

    def test_mixed_line_endings_are_kept(self):
        head, tail = STALE.split(STALE_LINE)
        mixed = head.replace("\n", "\r\n") + STALE_LINE + tail
        _, _, after, _ = run_fix(mixed)
        self.assertEqual(after, (head.replace("\n", "\r\n") + GOOD_LINE + tail).encode("utf-8"))

    def test_other_spellings_of_a_provider_address_are_fixed(self):
        for spelling in ("registry.opentofu.org/hashicorp/google", "HashiCorp/Google"):
            with self.subTest(spelling=spelling):
                versions = VERSIONS.replace('"hashicorp/google"', f'"{spelling}"')
                self.assertNotEqual(versions, VERSIONS)
                ok, out, after, passes = run_fix(STALE, versions)
                self.assertTrue(ok)
                self.assertEqual(after, LOCK.encode("utf-8"))
                self.assertTrue(passes)
                self.assertIn("hashicorp/google: constraints", out)

    def assert_nothing_written(self, lock_text: str, want_in_output: str):
        ok, out, after, passes = run_fix(lock_text)
        self.assertIs(ok, False)
        self.assertEqual(after, lock_text.encode("utf-8"))
        self.assertFalse(passes)
        self.assertIn(want_in_output, out)
        self.assertNotIn("fixed:", out)
        self.assertIn("tofu init", out)

    def test_a_provider_with_no_lock_block_writes_nothing_even_if_another_is_stale(self):
        start = STALE.index('provider "registry.opentofu.org/hashicorp/archive"')
        end = STALE.index('provider "', start + 1)
        self.assert_nothing_written(STALE[:start] + STALE[end:], "hashicorp/archive: no block")

    def test_a_provider_with_no_constraints_line_writes_nothing(self):
        archive = 'constraints = "~> 2.8.1"'
        self.assert_nothing_written(STALE.replace(archive, "", 1), "hashicorp/archive: .terraform.lock.hcl has 0")

    def test_a_provider_with_two_constraints_lines_writes_nothing(self):
        line = "  " + STALE_LINE + "\n"
        self.assertIn(line, STALE)
        self.assert_nothing_written(STALE.replace(line, line * 2, 1), "has 2 constraints lines")

    def test_a_versions_file_with_no_providers_writes_nothing(self):
        ok, out, after, _ = run_fix(STALE, "terraform {\n}\n")
        self.assertIs(ok, False)
        self.assertEqual(after, STALE.encode("utf-8"))
        self.assertTrue(out.startswith("lock check: found no provider"), out)

    def test_versions_and_hashes_are_never_touched(self):
        _, _, after, _ = run_fix(STALE)
        for line in LOCK.splitlines():
            if line.strip().startswith(("version", '"h1:', '"zh:')):
                self.assertIn(line.encode("utf-8"), after)

    def run_as_script(self, lock_text: str) -> tuple[object, str]:
        """Run the file as `python scripts/fix_lock_constraints.py` would, on a scratch infra folder."""
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / ".terraform.lock.hcl").write_text(lock_text, encoding="utf-8")
            (Path(d) / "versions.tf").write_text(VERSIONS, encoding="utf-8")
            out = io.StringIO()
            with mock.patch.object(c, "INFRA", Path(d)), contextlib.redirect_stdout(out), \
                    self.assertRaises(SystemExit) as raised:
                runpy.run_path(str(Path(f.__file__)), run_name="__main__")
            return raised.exception.code, out.getvalue()

    def test_the_script_exits_0_after_a_fix_and_when_nothing_is_stale(self):
        self.assertEqual(self.run_as_script(STALE)[0], 0)
        self.assertEqual(self.run_as_script(LOCK)[0], 0)

    def test_the_script_exits_1_when_only_tofu_init_can_fix_it(self):
        code, out = self.run_as_script(STALE.replace(STALE_LINE, ""))
        self.assertEqual(code, 1)
        self.assertIn("tofu init", out)


if __name__ == "__main__":
    unittest.main()
