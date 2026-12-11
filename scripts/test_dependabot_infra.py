"""Dependabot's infra/ entry must use the `opentofu` ecosystem, which updates the lock file.

infra/.terraform.lock.hcl records providers from registry.opentofu.org. The `terraform`
ecosystem only edits versions.tf and leaves that lock file alone, so every provider PR it
opened failed `tofu init` in the infra check: the locked version no longer matched the
new constraint. Eight such PRs piled up, and none could merge.
"""

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def entries(config):
    """Each `updates:` entry, as text: from its `- package-ecosystem:` line to the next."""
    return re.findall(r"(?ms)^  - package-ecosystem:.*?(?=^  - package-ecosystem:|\Z)", config)


def infra_entry(config):
    found = [e for e in entries(config) if re.search(r"(?m)^    directory: /infra\s*$", e)]
    assert len(found) == 1, f"expected one Dependabot entry for /infra, found {len(found)}"
    return found[0]


class DependabotInfra(unittest.TestCase):
    def setUp(self):
        self.config = (REPO / ".github" / "dependabot.yml").read_text(encoding="utf8")
        self.entry = infra_entry(self.config)

    def test_lock_file_records_the_opentofu_registry(self):
        lock = (REPO / "infra" / ".terraform.lock.hcl").read_text(encoding="utf8")
        hosts = set(re.findall(r'(?m)^provider "([^/"]+)/', lock))
        self.assertEqual(hosts, {"registry.opentofu.org"})

    def test_infra_uses_the_opentofu_ecosystem(self):
        self.assertRegex(self.entry, r"(?m)\A  - package-ecosystem: opentofu\s*$")
        # A terraform entry anywhere would reopen the lock-file mismatch for these files.
        self.assertNotRegex(self.config, r"(?m)^  - package-ecosystem: terraform\b")

    def test_infra_keeps_its_release_age_delay(self):
        self.assertRegex(self.entry, r"(?m)^    cooldown:\n      default-days: 7\s*$")

    def test_google_providers_move_together(self):
        # google and google-beta release in lockstep; one PR keeps their versions equal.
        group = re.search(r"(?ms)^    groups:\n      google:\n        patterns:\n(.*?)(?=^    \S|\Z)",
                          self.entry)
        self.assertIsNotNone(group, "no `google` group in the infra entry")
        patterns = re.findall(r'(?m)^          - "([^"]+)"\s*$', group.group(1))
        self.assertEqual(sorted(patterns), ["hashicorp/google", "hashicorp/google-beta"])


if __name__ == "__main__":
    unittest.main()
