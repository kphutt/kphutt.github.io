"""Tests for the production DNS guard in check_infra.py (no tofu needed)."""

import contextlib
import io
import re
import shutil
import sys
import tempfile
import unittest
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


VERSIONS = (c.INFRA / "versions.tf").read_text(encoding="utf-8")
LOCK = (c.INFRA / ".terraform.lock.hcl").read_text(encoding="utf-8")


def lock_check(lock_text: str, versions_text: str = VERSIONS) -> tuple[bool, str]:
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / ".terraform.lock.hcl").write_text(lock_text, encoding="utf-8")
        (Path(d) / "versions.tf").write_text(versions_text, encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            ok = c.check_lock_constraints(Path(d))
        return ok, out.getvalue()


def break_constraint(source: str) -> str:
    """The committed lock with one provider's constraints line made wrong."""
    marker = f'registry.opentofu.org/{source}"'
    head, tail = LOCK.split(marker, 1)
    return head + marker + tail.replace('constraints = "', 'constraints = "x', 1)


class LockConstraints(unittest.TestCase):
    def test_committed_files_pass(self):
        self.assertEqual(lock_check(LOCK), (True, ""))

    def test_stale_constraint_fails_and_says_how_to_fix_it(self):
        stale = LOCK.replace('constraints = "~> 8.12.0"', 'constraints = "~> 8.9.0"', 1)
        self.assertNotEqual(stale, LOCK)
        ok, out = lock_check(stale)
        self.assertFalse(ok)
        for part in ("hashicorp/google", "~> 8.9.0", "~> 8.12.0", "set the lock's constraints"):
            self.assertIn(part, out)

    def test_every_provider_is_compared(self):
        for source in ("cloudflare/cloudflare", "hashicorp/archive", "hashicorp/google",
                       "hashicorp/google-beta"):
            with self.subTest(source=source):
                ok, out = lock_check(break_constraint(source))
                self.assertFalse(ok)
                self.assertEqual(out.count("lock check:"), 1)
                self.assertIn(f"{source}:", out)

    def test_provider_missing_from_the_lock_fails(self):
        start = LOCK.index('provider "registry.opentofu.org/hashicorp/archive"')
        end = LOCK.index("\n}\n", start) + 3
        ok, out = lock_check(LOCK[:start] + LOCK[end:])
        self.assertFalse(ok)
        self.assertIn("hashicorp/archive: no block", out)

    def test_provider_without_a_constraints_line_fails(self):
        lines = [ln for ln in LOCK.splitlines(keepends=True) if '"~> 2.8.1"' not in ln]
        ok, out = lock_check("".join(lines))
        self.assertFalse(ok)
        self.assertIn("hashicorp/archive: .terraform.lock.hcl has 0 constraints lines", out)

    def test_two_constraints_lines_fail(self):
        line = '  constraints = "~> 2.8.1"\n'
        ok, out = lock_check(LOCK.replace(line, line * 2))
        self.assertFalse(ok)
        self.assertIn("has 2 constraints lines", out)

    def test_changed_versions_tf_is_compared(self):
        ok, out = lock_check(LOCK, VERSIONS.replace("~> 5.29.0", "~> 5.30.0"))
        self.assertFalse(ok)
        self.assertIn("cloudflare/cloudflare", out)
        self.assertIn("~> 5.30.0", out)

    def test_versions_tf_with_no_providers_fails_rather_than_passing(self):
        ok, out = lock_check(LOCK, "terraform {\n}\n")
        self.assertFalse(ok)
        self.assertIn("found no provider", out)

    def test_versions_tf_without_any_version_lines_fails(self):
        bare = re.sub(r'^\s*version\s*=.*$', "", VERSIONS, flags=re.M)
        ok, out = lock_check(LOCK, bare)
        self.assertFalse(ok)
        self.assertIn("found no provider", out)


if __name__ == "__main__":
    unittest.main()
