#!/usr/bin/env python3
"""Set each stale `constraints` line in infra/.terraform.lock.hcl to its version in infra/versions.tf.

Dependabot moves a provider's `version` and hashes in the lock but leaves the old `constraints`
line, and scripts/check_infra.py fails until the two agree. Run this after a provider bump:

    python scripts/fix_lock_constraints.py

It rewrites only the stale values, in place, and every other byte stays as it was. It prints
each change and changes nothing when nothing is stale. It never touches a version or a hash and
needs no OpenTofu. When a provider has no lock block, or not exactly one constraints line, it
writes nothing and exits 1: only `tofu init` fixes that. A person or an agent runs it; no workflow does.
"""

from __future__ import annotations

import sys
from pathlib import Path

import check_infra


def fix_lock_constraints(infra: Path | None = None) -> bool:
    """Fix every stale line, or write nothing and return False if any finding is unfixable."""
    infra = infra or check_infra.INFRA
    findings = check_infra.lock_findings(infra)
    unfixable = [f for f in findings if f.fix is None]
    for f in unfixable:
        print(f"lock check: {f.message}")
    if unfixable:
        return False
    path = infra / ".terraform.lock.hcl"
    with open(path, encoding="utf-8", newline="") as f:
        lock = f.read()
    for finding in findings:
        start, end, text = finding.fix
        print(f'fixed: {finding.source}: constraints = "{lock[start:end]}" is now "{text}"')
    # Back to front, so an earlier edit does not move the offsets of a later one.
    for finding in sorted(findings, key=lambda f: f.fix[0], reverse=True):
        start, end, text = finding.fix
        lock = lock[:start] + text + lock[end:]
    if findings:
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(lock)
    return True


if __name__ == "__main__":
    sys.exit(0 if fix_lock_constraints() else 1)
