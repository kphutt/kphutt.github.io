"""tools.Dockerfile must name every tool mise.toml pins, at the same version.

Dependabot cannot read mise.toml, so Hugo and OpenTofu once fell several releases behind
with nothing saying so. It watches tools.Dockerfile instead. If the two files disagreed, a
bump could merge without changing the version anything uses.
"""

import re
import tomllib
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

# The official image for each tool, and what its tags put before the version.
IMAGES = {
    "hugo-extended": ("ghcr.io/gohugoio/hugo", "v"),
    "opentofu": ("ghcr.io/opentofu/opentofu", ""),
}


def expected_lines(mise_text):
    """The FROM lines mise.toml calls for. A tool with no known image is a KeyError."""
    tools = tomllib.loads(mise_text)["tools"]
    return sorted(f"FROM {IMAGES[name][0]}:{IMAGES[name][1]}{version}" for name, version in tools.items())


def from_lines(dockerfile_text):
    return sorted(re.findall(r"(?mi)^\s*FROM\b.*?(?=\s*$)", dockerfile_text))


class ToolVersions(unittest.TestCase):
    def test_both_files_name_the_same_versions(self):
        mise = (REPO / "mise.toml").read_text(encoding="utf8")
        watched = (REPO / "tools.Dockerfile").read_text(encoding="utf8")
        self.assertEqual(from_lines(watched), expected_lines(mise),
                         "put the same version in mise.toml and tools.Dockerfile")

    def test_a_bump_in_one_file_alone_is_a_mismatch(self):
        mise = '[tools]\nhugo-extended = "1.2.3"\nopentofu = "4.5.6"\n'
        same = "FROM ghcr.io/gohugoio/hugo:v1.2.3\nFROM ghcr.io/opentofu/opentofu:4.5.6\n"
        self.assertEqual(from_lines(same), expected_lines(mise))
        for old, new in (("v1.2.3", "v1.2.4"), ("4.5.6", "4.5.7")):
            self.assertNotEqual(from_lines(same.replace(old, new)), expected_lines(mise))

    def test_a_tool_with_no_known_image_is_refused(self):
        with self.assertRaises(KeyError):
            expected_lines('[tools]\nnewtool = "1.0.0"\n')

    def test_dependabot_watches_docker_files_in_the_root(self):
        config = (REPO / ".github" / "dependabot.yml").read_text(encoding="utf8")
        self.assertRegex(config, r"(?m)^  - package-ecosystem: docker\n    directory: /$")


if __name__ == "__main__":
    unittest.main()
