"""The manually started mutation workflow must keep what makes it safe and what AGENTS.md names."""

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
WORKFLOW = (REPO / ".github" / "workflows" / "mutation.yml").read_text(encoding="utf8")
AGENTS = (REPO / "AGENTS.md").read_text(encoding="utf8")
PIN = re.search(r"checkout of the public `kphutt/skills` repo at commit `([0-9a-f]{40})`", AGENTS)
COMMAND = 'python skills-checkout/scripts/mutation/mutate.py "$FILE" --base origin/main --timeout 600'


class MutationWorkflow(unittest.TestCase):
    def test_only_a_manual_trigger_with_a_file_input(self):
        self.assertRegex(WORKFLOW, r"(?m)^on:\n  workflow_dispatch:\n    inputs:\n      file:\n")
        on_block = re.search(r"(?ms)^on:\n(.*?)(?=^\w)", WORKFLOW).group(1)
        self.assertEqual(re.findall(r"(?m)^  (\w+):", on_block), ["workflow_dispatch"])

    def test_a_surviving_mutant_fails_the_run(self):
        self.assertNotIn("continue-on-error", WORKFLOW)

    def test_permissions_are_read_only(self):
        self.assertRegex(WORKFLOW, r"(?m)^permissions:\n  contents: read\n\n")
        self.assertNotRegex(WORKFLOW, r"(?m)^\s+\w[\w-]*: write\b")
        self.assertNotIn("secrets.", WORKFLOW)

    def test_checkouts_keep_no_credentials(self):
        self.assertEqual(WORKFLOW.count("actions/checkout@"), 2)
        self.assertEqual(WORKFLOW.count("persist-credentials: false"), 2)

    def test_skills_commit_matches_agents_md(self):
        self.assertIsNotNone(PIN, "AGENTS.md no longer names the skills commit")
        self.assertIn(f"          repository: kphutt/skills\n          ref: {PIN.group(1)}\n          path: skills-checkout\n", WORKFLOW)

    def test_runs_the_documented_command(self):
        self.assertIn(f"        run: {COMMAND}\n", WORKFLOW)
        self.assertIn("python skills-checkout/scripts/mutation/mutate.py <file> --base origin/main --timeout 600".replace("<file>", "scripts/NAME.py").replace("skills-checkout", "<skills>"), AGENTS)

    def test_has_a_job_timeout_longer_than_the_command(self):
        self.assertRegex(WORKFLOW, r"(?m)^    timeout-minutes: 30$")

    def test_every_action_is_pinned_by_full_sha(self):
        uses = re.findall(r"(?m)^\s*- uses: (\S+)", WORKFLOW)
        self.assertEqual(len(uses), 3)
        for use in uses:
            self.assertRegex(use, r"^[\w./-]+@[0-9a-f]{40}$")

    def test_uv_comes_from_the_hash_pinned_file(self):
        self.assertIn("pip install --require-hashes --only-binary :all: -r .github/ci-requirements.txt", WORKFLOW)
        reqs = (REPO / ".github" / "ci-requirements.txt").read_text(encoding="utf8")
        self.assertRegex(reqs, r"(?m)^uv==\d+\.\d+\.\d+ \\\n    --hash=sha256:[0-9a-f]{64}")

    def test_dependabot_watches_the_uv_pin(self):
        config = (REPO / ".github" / "dependabot.yml").read_text(encoding="utf8")
        entries = re.findall(r"(?ms)^  - package-ecosystem: pip\n.*?(?=^  - |\Z)", config)
        self.assertEqual(len(entries), 1)
        self.assertRegex(entries[0], r"(?m)^    directory: /\.github$")
        self.assertRegex(entries[0], r"(?m)^    schedule:\n      interval: weekly$")
        self.assertRegex(entries[0], r"(?m)^    cooldown:\n      default-days: 7$")


if __name__ == "__main__":
    unittest.main()
