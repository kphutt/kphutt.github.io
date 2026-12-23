"""The workflow's merge gate: what a failure in each check does to the required `build` check.

Branch protection on main requires one status check, `build`. The slow checks no longer run
at push (test_pre_commit_stages.py), so `build` is the only thing between a broken change and
a deploy of kphutt.com. These tests pin that `build` fails unless the site build, the image
smoke test and the infra checks all pass, on every pull request, whatever it touches.
"""

import re
import textwrap
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
GATED = ["site", "image", "infra"]

# The steps that are the checks the manual pre-commit hooks mirror, by job, each with its
# whole `run:` command. A whole-command match is what stops `|| true` slipping in.
CHECK_STEPS = {
    "site": {
        "Build with Hugo": "hugo \\\n  --gc \\\n  --minify",
        # The pipe hides check_build's exit status unless the shell runs with pipefail,
        # which the workflow-wide `shell: bash` default gives it.
        "Check the built site": 'python3 scripts/check_build.py public | tee "${{ runner.temp }}/check.txt"',
        "Run the gate unit tests": 'python3 -m unittest discover -s scripts -p "test_*.py"',
        "Check the backlog files": "python3 scripts/check_backlog.py kphutt.github.io KP",
    },
    "infra": {
        "Check infra": "python3 scripts/check_infra.py",
        "Cost cutoff function unit tests": "python3 -m unittest discover -s infra/cost-cutoff",
    },
    "image": {
        "Run it and smoke-test it": (
            "docker run -d --name site -p 8080:8080 --read-only site:candidate\n"
            "python3 scripts/smoke.py --local http://127.0.0.1:8080"
        ),
    },
    # The required check itself: an `|| true` here and nothing can ever block a merge.
    "build": {
        "All checks passed": (
            'echo "site, image, infra: $RESULTS"\n'
            "python3 -c 'import os,sys; r=os.environ[\"RESULTS\"].split(); "
            'sys.exit(0 if r == [\"success\"]*3 else \"a required check did not pass\")\''
        ),
    },
}


def workflow():
    return (REPO / ".github" / "workflows" / "hugo.yml").read_text(encoding="utf8")


def jobs(text):
    """Each job's name mapped to its text, from its header to the next job header."""
    body = text[text.index("\njobs:\n"):]
    return dict(re.findall(r"(?ms)^  (\w[\w-]*):\n(.*?)(?=^  \w[\w-]*:\n|\Z)", body))


def job_keys(job):
    """The job-level lines (four spaces in), where a job-wide `if:` or `needs:` sits."""
    return "\n".join(re.findall(r"(?m)^    \S.*$", job))


def run_command(block):
    """A step's whole `run:` command: the one-line value, or the dedented `|` block."""
    match = re.search(r"(?m)^(\s+)run: (.*)$", block)
    assert match, "step has no run:"
    indent, value = match.groups()
    if value != "|":
        return value
    body = re.match(rf"((?:{indent}  .*\n|\s*\n)*)", block[match.end() + 1:]).group(1)
    return textwrap.dedent(body).strip()


def step(job, name):
    match = re.search(rf"(?ms)^      - name: {re.escape(name)}\n(.*?)(?=^      - name:|\Z)", job)
    assert match, f"no step named {name!r}"
    return match.group(1)


class MergeGate(unittest.TestCase):
    def setUp(self):
        self.text = workflow()
        self.jobs = jobs(self.text)

    def test_every_pull_request_runs_it(self):
        triggers = self.text[self.text.index("\non:\n"):self.text.index("\npermissions:")]
        self.assertRegex(triggers, r"(?m)^  pull_request:\s*$")
        self.assertRegex(triggers, r'(?m)^  push:\n    branches: \["main"\]$')
        # A path filter would leave a PR that touches nothing listed with no `build` at all.
        self.assertNotRegex(triggers, r"paths")
        self.assertNotIn("branches-ignore", triggers)

    def test_build_waits_for_every_check_and_runs_even_when_one_fails(self):
        build = job_keys(self.jobs["build"])
        self.assertIn(f"needs: [{', '.join(GATED)}]", build)
        # Without always() a failed check skips `build`, and a skipped required check
        # does not block a merge.
        self.assertIn("if: always()", build)

    def test_build_passes_only_when_all_of_them_succeeded(self):
        build = self.jobs["build"]
        results = " ".join(f"${{{{ needs.{j}.result }}}}" for j in GATED)
        self.assertIn(f"RESULTS: {results}", build)
        # skipped, cancelled and failure all fail it
        self.assertIn('sys.exit(0 if r == ["success"]*3 else', build)
        self.assertNotIn("continue-on-error", build)

    def test_gated_jobs_cannot_skip_or_pass_on_failure(self):
        for name in GATED:
            job = self.jobs[name]
            self.assertNotRegex(job_keys(job), r"(?m)^    if:", f"{name} must run on every event")
            self.assertNotIn("continue-on-error", job, f"{name} must be able to fail")

    def test_the_mirrored_checks_run_unconditionally(self):
        for job_name, steps in CHECK_STEPS.items():
            for name, command in steps.items():
                block = step(self.jobs[job_name], name)
                self.assertEqual(run_command(block), command, name)
                self.assertNotRegex(block, r"(?m)^\s*shell:", f"{name} must use the default shell")
                self.assertNotRegex(block, r"(?m)^\s*if:", f"{name} must not be conditional")

    def test_steps_run_in_bash_with_pipefail(self):
        # GitHub's `shell: bash` runs `bash -e -o pipefail`. Without the default, steps run
        # as `bash -e`, and `check_build.py public | tee ...` returns tee's status.
        self.assertIn("\ndefaults:\n  run:\n    shell: bash\n", self.text)
        # A job's own `defaults:` overrides that one, e.g. `shell: bash -e {0}` drops pipefail.
        for name in [*GATED, "build"]:
            self.assertNotRegex(job_keys(self.jobs[name]), r"(?m)^    defaults:", name)

    def test_the_deploy_needs_the_same_checks(self):
        self.assertIn(f"needs: [{', '.join(GATED)}]", job_keys(self.jobs["cloud-run"]))

    def test_only_one_job_reports_as_build(self):
        # A job's `name:` is what its check reports as, so a second job named `build` could
        # satisfy branch protection on its own.
        for name, job in self.jobs.items():
            self.assertNotRegex(job_keys(job), r"(?m)^    name:", f"{name} must report as its key")
        rollback = (REPO / ".github" / "workflows" / "rollback.yml").read_text(encoding="utf8")
        self.assertNotRegex(rollback, r"(?m)^  build:")


if __name__ == "__main__":
    unittest.main()
