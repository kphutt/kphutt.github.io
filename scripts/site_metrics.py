#!/usr/bin/env python3
"""Measure the built site: two numbers, each with a pass mark. docs/metrics.md explains them.

    python3 scripts/site_metrics.py public

1. Dead anchors. A link such as /#what-ive-been-building works only while the page it points
   at has an element with that id. scripts/check_build.py checks that the page exists and
   drops the part after the #, so a reworded heading leaves the menu's Projects link going
   nowhere while every other check passes. Pass mark: 0.

2. First-load bytes. The home page's HTML plus the stylesheets it links, each gzipped: what a
   first visit must download before anything shows. Pass mark: FIRST_LOAD_BUDGET.

Standard library only, like the rest of the gate. Finding a page from a link is
check_build.resolve_ref, so the two scripts cannot disagree about where a link leads.
"""

from __future__ import annotations

import gzip
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_build  # noqa: E402

# A new connection may send 10 segments, at most 14,600 bytes, before it has to wait for the
# visitor's device to answer (RFC 6928, https://www.rfc-editor.org/rfc/rfc6928). Under that,
# the first paint needs no extra round trip for either file. The rest is room for the headers.
FIRST_LOAD_BUDGET = 14_000


class _Page(HTMLParser):
    """The ids a page defines, the links it makes, and the stylesheets it loads."""

    def __init__(self):
        super().__init__()
        self.ids, self.links, self.stylesheets = set(), [], []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.ids.add(attrs["id"])
        if tag == "a" and attrs.get("name"):
            self.ids.add(attrs["name"])  # the old way to name a place in a page
        href = attrs.get("href")
        if tag == "a" and href:
            self.links.append(href)
        if tag == "link" and href and "stylesheet" in (attrs.get("rel") or "").lower().split():
            self.stylesheets.append(href)


def parse(path: Path) -> _Page:
    page = _Page()
    page.feed(path.read_text(encoding="utf-8", errors="replace"))
    return page


def dead_anchors(root: Path, base: str) -> list:
    """Every link to a place on this site that names an id its target page does not have."""
    # Resolved, so that ../ in a link and the page it means are one key.
    root = root.resolve()
    pages = {path: parse(path) for path in sorted(root.rglob("*.html"))}
    dead = []
    for path, page in pages.items():
        for href in page.links:
            ref, _, fragment = href.partition("#")
            # Browsers drop a text directive (#id:~:text=...) before they look for the id.
            fragment = unquote(fragment.partition(":~:")[0])
            # An empty fragment and "top" both mean the top of the page, with or without an id.
            if not fragment or fragment.lower() == "top":
                continue
            target = check_build.resolve_ref(ref, base, root, path) if ref else path
            # Another site, or a page that is missing: the second is check_build's failure.
            if target is None or target.resolve() not in pages:
                continue
            target = target.resolve()
            if fragment not in pages[target].ids:
                dead.append(f"{path.relative_to(root).as_posix()}: {href}")
    return dead


def first_load(root: Path, base: str) -> dict:
    """Gzipped size of the home page and each stylesheet it links, by path.

    The live server picks the compression each browser asks for, so the served sizes differ
    a little. One fixed setting here makes two runs on one build agree.
    """
    home = root / "index.html"
    files = [home]
    for href in parse(home).stylesheets:
        target = check_build.resolve_ref(href, base, root, home)
        if target is not None and target.is_file() and target not in files:
            files.append(target)
    return {f.relative_to(root).as_posix(): len(gzip.compress(f.read_bytes(), 9, mtime=0)) for f in files}


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "public")
    if not (root / "index.html").is_file():
        sys.exit(f"FAIL: no built home page in {root}")
    base = check_build.expected_base_url()

    dead = dead_anchors(root, base)
    print(f"dead anchors: {len(dead)} (pass mark 0)")
    for line in dead:
        print(f"  - {line}")

    sizes = first_load(root, base)
    total = sum(sizes.values())
    print(f"first-load bytes: {total} (pass mark {FIRST_LOAD_BUDGET} or less)")
    for name, size in sizes.items():
        print(f"  - {name}: {size}")

    if dead or total > FIRST_LOAD_BUDGET:
        print("Site metrics FAILED")
        return 1
    print("Site metrics passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
