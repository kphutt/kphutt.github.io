"""The CI `site` job must run the same gate unit tests that scripts/local_verify.py runs.

local_verify.py says it matches CI one for one. Once the unit tests ran only there, so a
push that skipped the local hook merged with them never having run.
"""

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
COMMAND = 'python3 -m unittest discover -s scripts -p "test_*.py"'


class CiRunsUnitTests(unittest.TestCase):
    def test_workflow_runs_the_command_local_verify_documents(self):
        verify = (REPO / "scripts" / "local_verify.py").read_text(encoding="utf8")
        self.assertIn(COMMAND, verify)
        workflow = (REPO / ".github" / "workflows" / "hugo.yml").read_text(encoding="utf8")
        runs = re.findall(r"^\s*run: (.+)$", workflow, re.M)
        self.assertIn(COMMAND, runs)


if __name__ == "__main__":
    unittest.main()
