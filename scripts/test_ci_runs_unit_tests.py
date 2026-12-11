"""The CI `site` job must run the same gate unit tests that scripts/local_verify.py runs.

local_verify.py says it matches CI one for one. Once the unit tests ran only there, so a
push that skipped the local hook merged with them never having run.
"""

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
COMMAND = 'python3 -m unittest discover -s scripts -p "test_*.py"'
BACKLOG_COMMAND = "python3 scripts/check_backlog.py kphutt.github.io KP"
BACKLOG_ARGV = '"scripts/check_backlog.py", "kphutt.github.io", "KP"'
ARGV = '"-m", "unittest", "discover", "-s", "scripts", "-p", "test_*.py"'


def site_job(workflow):
    """The text of the `site` job: from its header to the next job header."""
    match = re.search(r"^  site:\n(.*?)(?=^  \w[\w-]*:\n|\Z)", workflow, re.M | re.S)
    assert match, "no `site` job in the workflow"
    return match.group(1)


def step_block(job, name):
    """The text of one step: from its `- name:` line to the next step."""
    match = re.search(rf"^      - name: {re.escape(name)}\n(.*?)(?=^      - name:|\Z)", job, re.M | re.S)
    assert match, f"no step named {name!r} in the site job"
    return match.group(1)


class CiRunsUnitTests(unittest.TestCase):
    def test_local_verify_runs_the_command_it_documents(self):
        verify = (REPO / "scripts" / "local_verify.py").read_text(encoding="utf8")
        self.assertIn(COMMAND, verify)  # the docstring
        self.assertIn(ARGV, verify)     # the argv it actually runs

    def test_site_job_runs_it_and_can_fail_the_build(self):
        workflow = (REPO / ".github" / "workflows" / "hugo.yml").read_text(encoding="utf8")
        block = step_block(site_job(workflow), "Run the gate unit tests")
        self.assertIn(f"run: {COMMAND}", block)
        job = site_job(workflow)
        job_head = "\n".join(re.findall(r"(?m)^    \S.*$", job))  # job-level keys, wherever they sit
        for where, text in (("the step", block), ("the site job", job_head)):
            # A condition can skip it, and continue-on-error makes a failure report success.
            self.assertNotRegex(text, r"(?m)^\s*if:", f"{where} must not be conditional")
            self.assertNotIn("continue-on-error", text, f"{where} must be able to fail the build")

    def test_local_verify_runs_the_backlog_check_it_documents(self):
        verify = (REPO / "scripts" / "local_verify.py").read_text(encoding="utf8")
        self.assertIn(BACKLOG_COMMAND, verify)  # the docstring
        self.assertIn(BACKLOG_ARGV, verify)     # the argv it actually runs

    def test_site_job_runs_the_backlog_check_and_can_fail_the_build(self):
        workflow = (REPO / ".github" / "workflows" / "hugo.yml").read_text(encoding="utf8")
        job = site_job(workflow)
        block = step_block(job, "Check the backlog files")
        self.assertIn(f"run: {BACKLOG_COMMAND}", block)
        job_head = "\n".join(re.findall(r"(?m)^    \S.*$", job))
        for where, text in (("the step", block), ("the site job", job_head)):
            self.assertNotRegex(text, r"(?m)^\s*if:", f"{where} must not be conditional")
            self.assertNotIn("continue-on-error", text, f"{where} must be able to fail the build")


if __name__ == "__main__":
    unittest.main()
