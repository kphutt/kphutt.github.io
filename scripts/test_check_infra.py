"""Tests for the production DNS guard in check_infra.py (no tofu needed)."""

import contextlib
import io
import re
import shutil
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_infra as c  # noqa: E402

DNS = (c.INFRA / "dns.tf").read_text(encoding="utf-8")


def guard(dns_text: str) -> tuple[bool, str]:
    with tempfile.TemporaryDirectory() as d:
        for f in c.INFRA.glob("*.tf"):
            shutil.copy(f, d)
        (Path(d) / "dns.tf").write_text(dns_text, encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            ok = c.check_cloudflare(Path(d))
        return ok, out.getvalue()


def with_name(old_line_start: str, new_name: str) -> str:
    """Rename the record on the list entry that starts with old_line_start."""
    lines = DNS.splitlines()
    for i, line in enumerate(lines):
        if line.strip().startswith(old_line_start):
            head, rest = line.split('name = "', 1)
            lines[i] = head + 'name = "' + new_name + rest[rest.index('"'):]
            return "\n".join(lines) + "\n"
    raise AssertionError(old_line_start)


class IdentityRecordGuard(unittest.TestCase):
    def test_committed_config_passes(self):
        self.assertTrue(guard(DNS)[0])

    def test_handle_name_variants_are_refused_in_the_mail_list(self):
        for name in ("_atproto.kphutt.com", "_ATPROTO.kphutt.com", "_atproto.kphutt.com.",
                     "_AtProto.Kphutt.COM."):
            with self.subTest(name=name):
                ok, out = guard(with_name('"txt-dmarc"', name))
                self.assertFalse(ok)
                self.assertIn("txt-dmarc", out)

    def test_handle_name_variants_are_refused_in_the_services_list(self):
        for name in ("_ATPROTO.kphutt.com", "_atproto.kphutt.com."):
            with self.subTest(name=name):
                self.assertFalse(guard(with_name('"lodestar"', name))[0])

    def test_identity_name_must_be_the_exact_spelling(self):
        for name in ("_ATPROTO.kphutt.com", "_atproto.kphutt.com.", "_atproto.KPHUTT.com"):
            with self.subTest(name=name):
                ok, out = guard(with_name('"atproto"', name))
                self.assertFalse(ok)
                self.assertIn("identity_records", out)

    def test_wildcard_is_refused_in_mail(self):
        self.assertFalse(guard(with_name('"txt-spf"', "*.kphutt.com"))[0])

    def test_non_canonical_spellings_stay_refused_in_mail_and_services(self):
        # Refused by the zone check or the services pattern on the raw name, as before.
        for line, name in (('"txt-spf"', "kphutt.com."), ('"txt-spf"', "next.kphutt.com."),
                           ('"txt-spf"', "_dmarc.kphutt.com."), ('"lodestar"', "Lodestar.kphutt.com"),
                           ('"lodestar"', "lodestar.kphutt.com."), ('"lodestar"', "lodestar.KPHUTT.com")):
            with self.subTest(line=line, name=name):
                self.assertFalse(guard(with_name(line, name))[0])

    def test_handle_and_wildcard_have_their_own_message(self):
        for line in ('"txt-spf"', '"lodestar"'):
            ok, out = guard(with_name(line, "_ATPROTO.kphutt.com"))
            self.assertFalse(ok)
            self.assertIn("lives only in the identity list", out)
            ok, out = guard(with_name(line, "*.kphutt.com"))
            self.assertIn("no wildcard names", out)

    def test_changed_did_is_refused(self):
        self.assertFalse(guard(DNS.replace("25m67qcipzldd2mitkbaqth4", "other"))[0])


# A made-up fixture, so a provider bump never breaks these tests (the committed files get one test).
from lock_fixture import ARCHIVE, CLOUDFLARE, GOOGLE, LOCK, VERSIONS  # noqa: E402


def lock_check(lock_text: str, versions_text: str = VERSIONS) -> tuple[bool, str]:
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / ".terraform.lock.hcl").write_text(lock_text, encoding="utf-8")
        (Path(d) / "versions.tf").write_text(versions_text, encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            ok = c.check_lock_constraints(Path(d))
        return ok, out.getvalue()


def break_constraint(source: str) -> str:
    """The fixture lock with one provider's constraints line made wrong."""
    marker = f'registry.opentofu.org/{source}"'
    head, tail = LOCK.split(marker, 1)
    return head + marker + tail.replace('constraints = "', 'constraints = "x', 1)


def guard_explorables(text: str) -> tuple[bool, str]:
    """check_cloudflare on a copy of infra/ with explorables.tf replaced by text."""
    with tempfile.TemporaryDirectory() as d:
        for f in c.INFRA.glob("*.tf"):
            shutil.copy(f, d)
        (Path(d) / c.EXPLORABLES_TF).write_text(text, encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            ok = c.check_cloudflare(Path(d))
        return ok, out.getvalue()


class ExplorablesMappingGuard(unittest.TestCase):
    """Each name of the explorables service is held to the full mapping rule, not just its name."""

    TEXT = (c.INFRA / c.EXPLORABLES_TF).read_text(encoding="utf-8")

    def test_each_mapping_needs_prevent_destroy(self):
        for name in ("explorables", "explainables", "explainers"):
            with self.subTest(name=name):
                head, tail = self.TEXT.split(f'resource "google_cloud_run_domain_mapping" "{name}" {{', 1)
                self.assertIn("prevent_destroy = true", tail)
                text = (head + f'resource "google_cloud_run_domain_mapping" "{name}" {{'
                        + tail.replace("prevent_destroy = true", "prevent_destroy = false", 1))
                ok, out = guard_explorables(text)
                self.assertFalse(ok)
                self.assertIn(f"google_cloud_run_domain_mapping.{name}", out)


class LockConstraints(unittest.TestCase):
    def test_fixture_passes(self):
        ok, out = lock_check(LOCK)
        self.assertIs(ok, True)
        self.assertEqual(out, "")

    def test_committed_files_pass(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertIs(c.check_lock_constraints(), True)
        self.assertEqual(out.getvalue(), "")

    def test_stale_constraint_fails_and_says_how_to_fix_it(self):
        stale = LOCK.replace(f'constraints = "{GOOGLE}"', 'constraints = "~> 7.1.0"', 1)
        self.assertNotEqual(stale, LOCK)
        ok, out = lock_check(stale)
        self.assertFalse(ok)
        for part in ("hashicorp/google", "~> 7.1.0", GOOGLE, "set the lock's constraints"):
            self.assertIn(part, out)

    def test_every_provider_is_compared(self):
        for source in ("cloudflare/cloudflare", "hashicorp/archive", "hashicorp/google",
                       "hashicorp/google-beta"):
            with self.subTest(source=source):
                ok, out = lock_check(break_constraint(source))
                self.assertIs(ok, False)
                self.assertEqual(out.count("lock check:"), 1)
                self.assertTrue(out.startswith(f"lock check: {source}: "), out)

    def test_provider_missing_from_the_lock_fails(self):
        start = LOCK.index('provider "registry.opentofu.org/hashicorp/archive"')
        end = LOCK.index("\n}\n", start) + 3
        ok, out = lock_check(LOCK[:start] + LOCK[end:])
        self.assertFalse(ok)
        self.assertIn("hashicorp/archive: no block", out)

    def test_provider_without_a_constraints_line_fails(self):
        lines = [ln for ln in LOCK.splitlines(keepends=True) if f'"{ARCHIVE}"' not in ln]
        ok, out = lock_check("".join(lines))
        self.assertFalse(ok)
        self.assertIn("hashicorp/archive: .terraform.lock.hcl has 0 constraints lines", out)

    def test_two_constraints_lines_fail(self):
        line = f'  constraints = "{ARCHIVE}"\n'
        ok, out = lock_check(LOCK.replace(line, line * 2))
        self.assertFalse(ok)
        self.assertIn("has 2 constraints lines", out)

    def test_other_spellings_of_a_provider_address_match_its_lock_block(self):
        for spelling in ("registry.opentofu.org/hashicorp/google", "HashiCorp/Google"):
            with self.subTest(spelling=spelling):
                versions = VERSIONS.replace('"hashicorp/google"', f'"{spelling}"')
                self.assertNotEqual(versions, VERSIONS)
                self.assertEqual(lock_check(LOCK, versions), (True, ""))

    def test_changed_versions_tf_is_compared(self):
        ok, out = lock_check(LOCK, VERSIONS.replace(CLOUDFLARE, "~> 5.2.0"))
        self.assertFalse(ok)
        self.assertIn("cloudflare/cloudflare", out)
        self.assertIn("~> 5.2.0", out)

    def test_versions_tf_with_no_providers_fails_rather_than_passing(self):
        ok, out = lock_check(LOCK, "terraform {\n}\n")
        self.assertIs(ok, False)
        self.assertTrue(out.startswith("lock check: found no provider"), out)

    def test_versions_tf_without_any_version_lines_fails(self):
        bare = re.sub(r'^\s*version\s*=.*$', "", VERSIONS, flags=re.M)
        ok, out = lock_check(LOCK, bare)
        self.assertIs(ok, False)
        self.assertTrue(out.startswith("lock check: found no provider"), out)

    def test_every_problem_is_reported_not_just_the_first(self):
        start = LOCK.index('provider "registry.opentofu.org/hashicorp/google"')
        end = LOCK.index("\n}\n", start) + 3
        broken = LOCK[:start] + LOCK[end:]
        head, tail = broken.split('registry.opentofu.org/cloudflare/cloudflare"', 1)
        broken = head + 'registry.opentofu.org/cloudflare/cloudflare"' + tail.replace('constraints = "', 'constraints = "x', 1)
        ok, out = lock_check(broken)
        self.assertIs(ok, False)
        self.assertIn("hashicorp/google: no block", out)
        self.assertIn("cloudflare/cloudflare: .terraform.lock.hcl says", out)
        self.assertTrue(all(ln.startswith("lock check: ") for ln in out.splitlines()), out)

    def test_a_missing_constraints_line_does_not_hide_later_providers(self):
        no_google = LOCK.replace(f'  constraints = "{GOOGLE}"\n', "", 1)
        ok, out = lock_check(no_google.replace(f'constraints = "{CLOUDFLARE}"', 'constraints = "~> 5.0.0"'))
        self.assertIs(ok, False)
        self.assertIn("hashicorp/google: .terraform.lock.hcl has 0", out)
        self.assertIn("cloudflare/cloudflare: .terraform.lock.hcl says", out)


class MainRunsTheLockCheck(unittest.TestCase):
    def run_main(self, lock_ok: bool):
        err = io.StringIO()
        with mock.patch.object(c, "check_deployer_commands", return_value=True), \
                mock.patch.object(c, "check_revision_naming", return_value=True), \
                mock.patch.object(c, "check_lock_constraints", return_value=lock_ok), \
                mock.patch.object(c, "snapshot", side_effect=RuntimeError("reached tofu")), \
                contextlib.redirect_stderr(err):
            try:
                return c.main(), err.getvalue()
            except RuntimeError:
                return "reached tofu", err.getvalue()

    def test_a_failing_lock_check_stops_the_run_with_exit_1(self):
        code, err = self.run_main(False)
        self.assertEqual(code, 1)
        self.assertEqual(
            err, "\ninfra check FAILED: a lock constraints line differs from infra/versions.tf\n")

    def test_a_passing_lock_check_lets_the_run_go_on_to_tofu(self):
        code, err = self.run_main(True)
        self.assertEqual(code, "reached tofu")
        self.assertEqual(err, "")


if __name__ == "__main__":
    unittest.main()
