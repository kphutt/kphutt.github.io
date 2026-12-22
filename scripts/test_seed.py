"""Tests for the explorables repository name in infra/seed.py (no gh or tofu needed)."""

import re
import sys
import unittest
from pathlib import Path
from unittest import mock

INFRA = Path(__file__).resolve().parent.parent / "infra"
sys.path.insert(0, str(INFRA))
import seed  # noqa: E402


def variables_tf_default(name: str) -> str:
    text = (INFRA / "variables.tf").read_text(encoding="utf-8")
    block = re.search(rf'variable "{name}" \{{(.*?)^\}}', text, re.M | re.S)
    assert block, name
    default = re.search(r'^\s*default\s*=\s*"([^"]*)"', block.group(1), re.M)
    assert default, name
    return default.group(1)


class ExplorablesRepository(unittest.TestCase):
    def test_seed_default_matches_variables_tf(self):
        # The seed steps call gh against this name; tofu's default must name the same repository.
        self.assertEqual(seed.EXPLORABLES_REPOSITORY,
                         variables_tf_default("explorables_github_repository"))

    def test_site_tfvars_value_wins_over_the_default(self):
        with mock.patch.object(seed, "tfvars", return_value={"explorables_github_repository": "o/r"}):
            self.assertEqual(seed.explorables_repository(), "o/r")

    def test_default_is_used_when_site_tfvars_does_not_set_it(self):
        with mock.patch.object(seed, "tfvars", return_value={}):
            self.assertEqual(seed.explorables_repository(), seed.EXPLORABLES_REPOSITORY)


if __name__ == "__main__":
    unittest.main()
