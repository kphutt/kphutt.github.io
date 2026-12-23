"""The CI `site` job installs the Hugo that mise.toml pins, and writes no version of its own.

mise.toml and the workflow once each held a Hugo version, with nothing to check they agreed.
If they drift, the local check grades a build CI never makes. The workflow now reads the
version from mise.toml; these tests fail if that wiring is undone.
"""

import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_ci_runs_unit_tests import site_job, step_block

REPO = Path(__file__).resolve().parent.parent
READ_STEP = "Read the Hugo pin from mise.toml"
INSTALL_STEP = "Install Hugo CLI"
CHECKOUT_STEP = "Checkout"


def workflow_text():
    return (REPO / ".github" / "workflows" / "hugo.yml").read_text(encoding="utf8")


def reader_code(job):
    """The Python the read step runs (the text inside `python3 -c '...'`)."""
    match = re.search(r"python3 -c '(.*)' >> \"\$GITHUB_OUTPUT\"", step_block(job, READ_STEP))
    assert match, "the read step does not run python3 -c '...' into $GITHUB_OUTPUT"
    return match.group(1)


def read_pin(mise_text):
    """Run the workflow's own reader against `mise_text` in an empty directory."""
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "mise.toml").write_text(mise_text, encoding="utf8")
        done = subprocess.run([sys.executable, "-c", reader_code(site_job(workflow_text()))],
                              cwd=tmp, capture_output=True, text=True)
    return done


class HugoPin(unittest.TestCase):
    def test_reader_returns_the_hugo_extended_pin(self):
        text = (REPO / "mise.toml").read_text(encoding="utf8")
        want = re.search(r'^hugo-extended\s*=\s*"([^"]+)"', text, re.M).group(1)
        done = read_pin(text)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout.strip(), f"version={want}")

    def test_reader_follows_a_change_to_mise_toml(self):
        done = read_pin('[tools]\nopentofu = "9.9.9"\nhugo-extended = "1.2.3"\n')
        self.assertEqual(done.stdout.strip(), "version=1.2.3")

    def test_reader_does_not_take_another_tools_version(self):
        done = read_pin('[tools]\nopentofu = "9.9.9"\n')
        self.assertNotEqual(done.returncode, 0)

    def test_install_step_uses_the_read_version(self):
        install = step_block(site_job(workflow_text()), INSTALL_STEP)
        self.assertIn("HUGO_VERSION: ${{ steps.hugo_pin.outputs.version }}", install)
        self.assertIn("id: hugo_pin", step_block(site_job(workflow_text()), READ_STEP))

    def test_site_job_hardcodes_no_hugo_version(self):
        job = site_job(workflow_text())
        self.assertNotRegex(job, r"HUGO_VERSION:\s*\d")
        install = step_block(job, INSTALL_STEP)
        self.assertNotRegex(install, r"\d+\.\d+\.\d+")

    def test_steps_run_in_order_checkout_read_install(self):
        job = site_job(workflow_text())
        pos = {n: job.index(f"- name: {n}\n") for n in (CHECKOUT_STEP, READ_STEP, INSTALL_STEP)}
        self.assertLess(pos[CHECKOUT_STEP], pos[READ_STEP])
        self.assertLess(pos[READ_STEP], pos[INSTALL_STEP])


if __name__ == "__main__":
    unittest.main()
