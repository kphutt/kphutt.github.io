"""Which local hook runs at which stage, in .pre-commit-config.yaml.

This repo is public, so its full checks run on GitHub and a push stays light: the secret
scan runs at commit and at push, and the slow checks run only by hand
(`pre-commit run --hook-stage manual --all-files`). A hook that drifts back to pre-push makes
every push slow again; one that loses its `stages:` line runs at every installed stage.
test_merge_gate.py pins that GitHub runs the manual ones before any merge.
"""

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

EXPECTED = {
    "gitleaks": ["pre-commit"],
    "gitleaks-push": ["pre-push"],
    "local-verify": ["manual"],
    "check-infra": ["manual"],
    "cost-cutoff-tests": ["manual"],
}

# Each manual hook's command, and the workflow job that runs the same check on GitHub.
MANUAL_ENTRIES = {
    "local-verify": "python scripts/local_verify.py",
    "check-infra": "python scripts/check_infra.py",
    "cost-cutoff-tests": "python -m unittest discover -s infra/cost-cutoff",
}

# Every unpushed commit on HEAD or any local branch, so pushing a branch that is not checked
# out is covered too. -m gives merge commits a diff, or a secret added in one goes unseen.
PUSH_SCAN_ENTRY = 'gitleaks git --redact --verbose "--log-opts=-m HEAD --branches --not --remotes"'


def hooks(config):
    """Each hook's name (its alias, else its id) mapped to its keys, as raw strings.

    The file is plain block YAML, and the CI runner has no YAML library, so this reads it
    line by line: a `- id:` starts a hook, and the indented `key: value` lines that follow
    belong to it.
    """
    found, current = [], None
    for line in config.splitlines():
        start = re.match(r"^\s+- id: (\S+)\s*$", line)
        if start:
            current = {"id": start.group(1)}
            found.append(current)
            continue
        key = re.match(r"^\s{8}([a-z_]+): (.*?)\s*$", line)
        if current is not None and key:
            if key.group(1) in current:
                raise AssertionError(f"hook {current['id']} sets {key.group(1)} twice")
            current[key.group(1)] = key.group(2)
        elif re.match(r"^\s{0,4}\S", line):
            current = None  # a new repo or top-level key ends the hook
    named = {}
    for hook in found:
        name = hook.get("alias", hook["id"])
        if name in named:
            raise AssertionError(f"two hooks named {name}")
        named[name] = hook
    return named


def stages(hook):
    raw = hook.get("stages")
    if raw is None:
        return None
    match = re.fullmatch(r"\[(.*)\]", raw)
    assert match, f"stages for {hook['id']} is not a flow list: {raw!r}"
    return [s.strip() for s in match.group(1).split(",") if s.strip()]


class PreCommitStages(unittest.TestCase):
    def setUp(self):
        self.config = (REPO / ".pre-commit-config.yaml").read_text(encoding="utf8")
        self.hooks = hooks(self.config)

    def test_each_hook_runs_only_at_its_stage(self):
        got = {name: stages(hook) for name, hook in self.hooks.items()}
        self.assertEqual(got, EXPECTED)

    def test_no_default_stages_widen_them(self):
        self.assertNotRegex(self.config, r"(?m)^default_stages:")

    def test_manual_hooks_run_the_checks_ci_runs(self):
        for name, entry in MANUAL_ENTRIES.items():
            self.assertEqual(self.hooks[name]["entry"], entry, name)

    def test_push_scan_covers_the_commits_being_pushed(self):
        # The upstream hook scans staged changes only, which is nothing at push time.
        self.assertEqual(self.hooks["gitleaks-push"]["entry"], PUSH_SCAN_ENTRY)

    def test_push_scan_runs_when_no_file_changed(self):
        # pre-commit skips a hook with no changed files. A pushed range that adds a secret
        # and then deletes it changes no file, and history still holds the secret.
        self.assertEqual(self.hooks["gitleaks-push"].get("always_run"), "true")


if __name__ == "__main__":
    unittest.main()
