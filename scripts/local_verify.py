#!/usr/bin/env python3
"""Run the CI build gate locally, on the same terms CI runs it.

A manual-stage pre-commit hook (.pre-commit-config.yaml), so it runs when asked, not at
push; the `site` job runs the same checks on GitHub before any merge. The point is
that this file adds no checks of its own -- it runs the build commands from the `site`
job in .github/workflows/hugo.yml verbatim:

    hugo --gc --minify
    python3 scripts/check_build.py public
    python3 scripts/site_metrics.py public

and the unit tests:

    python3 -m unittest discover -s scripts -p "test_*.py"

and the backlog check:

    python3 scripts/check_backlog.py kphutt.github.io KP

What it does add is CI's *preconditions*, which a working tree does not have for free.
Both of these were real failures, not theory:

1. The right Hugo. Hugo versions render and minify differently, so the wrong Hugo
   builds a site CI never builds. A local 0.157.0 once failed the check on every page
   while CI was green (the check then compared hashes of inline scripts, which pin exact
   bytes). mise.toml pins the version; this script refuses to run on anything else
   rather than emit failures that look like site bugs.

2. A clean output directory. CI builds into a fresh checkout. A working tree accumulates:
   public/ is gitignored, Hugo does not purge files that no longer correspond to any
   content, and `hugo server` injects livereload into what it leaves behind. This tree
   held public/notes/ from March, four months after content/notes/ stopped existing, and
   the check duly failed on it. So public/ is removed before building.

Run it directly any time:  python scripts/local_verify.py
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BUILD_DIR = REPO / "public"

# CI sets both explicitly in the build step. TZ decides how dates render, and Hugo's
# environment decides which config and minification path applies, so a local build that
# leaves them to the machine is not the build CI graded.
CI_ENV = {"HUGO_ENVIRONMENT": "production", "TZ": "America/Los_Angeles"}


def fail(msg: str) -> "typing.NoReturn":  # noqa: F821
    print(f"\nlocal gate FAILED: {msg}", file=sys.stderr)
    sys.exit(1)


def pinned_hugo_version() -> str:
    """The single source of truth for which Hugo this repo builds with."""
    text = (REPO / "mise.toml").read_text(encoding="utf-8")
    m = re.search(r'^hugo-extended\s*=\s*"([^"]+)"', text, re.M)
    if not m:
        fail("no hugo-extended pin found in mise.toml")
    return m.group(1)


def hugo_command() -> list[str]:
    """Prefer the mise-pinned Hugo; fall back to PATH only if it happens to match."""
    if shutil.which("mise"):
        return ["mise", "exec", "--", "hugo"]
    if shutil.which("hugo"):
        return ["hugo"]
    fail("neither mise nor hugo found on PATH -- see mise.toml for install instructions")


def check_version(hugo: list[str], want: str) -> None:
    out = subprocess.run(
        [*hugo, "version"], capture_output=True, text=True, cwd=REPO
    ).stdout
    m = re.search(r"hugo v(\S+?)[-+]", out)
    got = m.group(1) if m else "unknown"
    if got != want:
        fail(
            f"Hugo {got} is not the pinned {want}.\n"
            f"  A different Hugo builds a different site from the one CI checks, so its\n"
            f"  results say nothing about CI's. Install the pin with: mise install"
        )
    print(f"hugo {got} (pinned)")


def run(cmd: list[str], label: str) -> None:
    print(f"\n$ {' '.join(cmd)}")
    env = {**os.environ, **CI_ENV}
    if subprocess.run(cmd, cwd=REPO, env=env).returncode != 0:
        fail(label)


def main() -> int:
    hugo = hugo_command()
    check_version(hugo, pinned_hugo_version())

    # lastmod comes from git (enableGitInfo in hugo.toml), so a shallow clone would date
    # every page by its one commit. CI refuses one; so does this.
    shallow = subprocess.run(["git", "rev-parse", "--is-shallow-repository"],
                             capture_output=True, text=True, cwd=REPO).stdout.strip()
    if shallow != "false":
        fail("this is a shallow clone (or not a git checkout): lastmod comes from git history, "
             "so the build needs full history. Run: git fetch --unshallow")

    # CI builds into a fresh checkout. Reproduce that precondition.
    if BUILD_DIR.exists():
        shutil.rmtree(BUILD_DIR)
        print(f"removed stale {BUILD_DIR.name}/")

    run([*hugo, "--gc", "--minify"], "hugo build failed")
    run([sys.executable, "scripts/check_build.py", "public"], "build check failed")
    run([sys.executable, "scripts/site_metrics.py", "public"], "site metrics failed")

    run([sys.executable, "-m", "unittest", "discover", "-s", "scripts", "-p", "test_*.py"], "gate unit tests failed")
    run([sys.executable, "scripts/check_backlog.py", "kphutt.github.io", "KP"], "backlog check failed")

    print("\nlocal gate passed -- matches the CI site job")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
