"""Tests for scripts/site_metrics.py: the dead-anchor count and the first-load byte count.

Each number is shown catching the case it exists for: a menu link to a heading that was
reworded, and a home page whose stylesheet outgrew the budget.

    python -m unittest discover -s scripts -p "test_*.py"
"""

from __future__ import annotations

import contextlib
import gzip
import io
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import site_metrics as sm  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
BASE = "https://kphutt.com"
COMMAND = "python3 scripts/site_metrics.py public"
ARGV = '"scripts/site_metrics.py", "public"'


class Site(unittest.TestCase):
    """A throwaway build directory, written one page at a time."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def write(self, rel, body):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body if isinstance(body, bytes) else body.encode("utf-8"))
        return path

    def run_main(self):
        out = io.StringIO()
        with mock.patch.object(sys, "argv", ["site_metrics.py", str(self.root)]), \
                contextlib.redirect_stdout(out):
            code = sm.main()
        return code, out.getvalue()


class DeadAnchors(Site):
    def dead(self):
        return sm.dead_anchors(self.root, BASE)

    def test_a_menu_link_to_a_heading_that_exists_passes(self):
        self.write("index.html", "<h2 id=what-ive-been-building>x</h2>")
        self.write("posts/index.html", "<a href=/#what-ive-been-building>Projects</a>")
        self.assertEqual(self.dead(), [])

    def test_a_reworded_heading_leaves_the_menu_link_dead(self):
        self.write("index.html", "<h2 id=what-i-built>x</h2><a href=/#what-ive-been-building>Projects</a>")
        self.write("posts/index.html", "<a href=/#what-ive-been-building>Projects</a>")
        self.assertEqual(self.dead(), ["index.html: /#what-ive-been-building",
                                       "posts/index.html: /#what-ive-been-building"])

    def test_a_link_within_the_page_is_checked_against_that_page(self):
        self.write("index.html", "<h2 id=here>x</h2>")
        self.write("posts/a/index.html", "<a href=#here>x</a><p id=here>")
        self.write("posts/b/index.html", "<a href=#here>x</a>")
        self.assertEqual(self.dead(), ["posts/b/index.html: #here"])

    def test_the_full_site_address_and_a_relative_path_both_resolve(self):
        self.write("index.html", "<h2 id=a>x</h2>")
        self.write("posts/index.html", f'<a href="{BASE}/#a">x</a><a href="../#a">x</a><a href="../#b">x</a>')
        self.assertEqual(self.dead(), ["posts/index.html: ../#b"])

    def test_top_and_an_empty_fragment_need_no_id(self):
        self.write("index.html", "<a href=#top>x</a><a href=#TOP>x</a><a href=#>x</a><a href=/#>x</a>")
        self.assertEqual(self.dead(), [])

    def test_an_escaped_fragment_matches_the_id_it_spells(self):
        self.write("index.html", '<h2 id="caf\u00e9">x</h2><a href="#caf%C3%A9">x</a><a href="#caf%C3%A8">x</a>')
        self.assertEqual(self.dead(), ["index.html: #caf%C3%A8"])

    def test_a_text_directive_is_dropped_before_the_id_is_looked_up(self):
        self.write("index.html", '<h2 id=a>x</h2><a href="/#:~:text=Hugo">x</a>'
                   '<a href="/#a:~:text=Hugo">x</a><a href="/#gone:~:text=Hugo">x</a>')
        self.assertEqual(self.dead(), ["index.html: /#gone:~:text=Hugo"])

    def test_an_old_style_named_anchor_counts(self):
        self.write("index.html", "<a name=old></a><a href=#old>x</a>")
        self.assertEqual(self.dead(), [])

    def test_another_site_and_a_missing_page_are_not_counted(self):
        self.write("index.html", '<a href="https://example.com/#x">x</a><a href="/gone/#x">x</a>')
        self.assertEqual(self.dead(), [])

    def test_a_fragment_on_a_file_that_is_not_a_page_is_not_counted(self):
        self.write("index.html", '<a href="/feed.xml#x">x</a>')
        self.write("feed.xml", "<rss/>")
        self.assertEqual(self.dead(), [])

    def test_only_links_count_not_other_tags_that_carry_an_href(self):
        self.write("index.html", '<link rel=canonical href="/#nope">')
        self.assertEqual(self.dead(), [])


class FirstLoad(Site):
    CSS = b"body{margin:0}" * 40

    def test_it_counts_the_home_page_and_each_stylesheet_once(self):
        home = self.write("index.html", '<link rel="preload stylesheet" href=/a.css>'
                                        '<link rel=STYLESHEET href=/a.css><link rel=icon href=/i.png>')
        self.write("a.css", self.CSS)
        self.write("i.png", os.urandom(500))
        self.write("unused.css", self.CSS)
        self.assertEqual(sm.first_load(self.root, BASE), {
            "index.html": len(gzip.compress(home.read_bytes(), 9, mtime=0)),
            "a.css": len(gzip.compress(self.CSS, 9, mtime=0)),
        })

    def test_the_sizes_are_compressed_sizes(self):
        self.write("index.html", "<p>" + "a" * 5000)
        self.assertLess(sm.first_load(self.root, BASE)["index.html"], 200)

    def test_a_stylesheet_on_another_site_or_missing_is_left_out(self):
        self.write("index.html", '<link rel=stylesheet href="https://example.com/a.css">'
                                 "<link rel=stylesheet href=/gone.css>")
        self.assertEqual(list(sm.first_load(self.root, BASE)), ["index.html"])


class Main(Site):
    def test_a_small_site_with_live_anchors_passes(self):
        self.write("index.html", "<link rel=stylesheet href=/a.css><h2 id=a>x</h2><a href=#a>x</a>")
        self.write("a.css", FirstLoad.CSS)
        code, out = self.run_main()
        self.assertEqual(code, 0)
        self.assertIn("dead anchors: 0 (pass mark 0)", out)
        self.assertIn("Site metrics passed", out)

    def test_one_dead_anchor_fails_and_is_named(self):
        self.write("index.html", "<a href=#gone>x</a>")
        code, out = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn("dead anchors: 1 (pass mark 0)", out)
        self.assertIn("  - index.html: #gone", out)
        self.assertIn("Site metrics FAILED", out)

    def test_a_stylesheet_over_the_budget_fails(self):
        self.write("index.html", "<link rel=stylesheet href=/a.css>")
        self.write("a.css", os.urandom(sm.FIRST_LOAD_BUDGET))  # random bytes do not compress
        code, out = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn("Site metrics FAILED", out)

    def test_exactly_the_budget_passes_and_one_byte_more_fails(self):
        self.write("index.html", "<p>")
        for total, want in ((sm.FIRST_LOAD_BUDGET, 0), (sm.FIRST_LOAD_BUDGET + 1, 1)):
            with mock.patch.object(sm, "first_load", return_value={"index.html": total}):
                code, out = self.run_main()
            self.assertEqual(code, want, total)
            self.assertIn(f"first-load bytes: {total} (pass mark {sm.FIRST_LOAD_BUDGET} or less)", out)

    def test_the_budget_is_inside_one_first_flight(self):
        # RFC 6928: ten segments, at most 14,600 bytes. Raising the budget past that removes
        # the reason for it; docs/metrics.md must say the same number.
        self.assertLessEqual(sm.FIRST_LOAD_BUDGET, 14_600)
        doc = (REPO / "docs" / "metrics.md").read_text(encoding="utf-8")
        self.assertIn(f"{sm.FIRST_LOAD_BUDGET:,} bytes or less", doc)

    def test_no_home_page_is_an_error_not_a_pass(self):
        with self.assertRaises(SystemExit) as stop:
            self.run_main()
        self.assertIn("no built home page", str(stop.exception.code))


class GateRunsIt(unittest.TestCase):
    """A number nobody runs checks nothing: both halves of the gate must run the command."""

    def test_local_verify_runs_the_command_it_documents(self):
        verify = (REPO / "scripts" / "local_verify.py").read_text(encoding="utf-8")
        self.assertIn(COMMAND, verify)  # the docstring
        self.assertIn(ARGV, verify)     # the argv it actually runs

    def test_site_job_runs_it_after_the_build_and_can_fail_the_build(self):
        workflow = (REPO / ".github" / "workflows" / "hugo.yml").read_text(encoding="utf-8")
        job = re.search(r"^  site:\n(.*?)(?=^  \w[\w-]*:\n|\Z)", workflow, re.M | re.S).group(1)
        step = re.search(r"^      - name: Measure the built site\n(.*?)(?=^      - name:|\Z)", job, re.M | re.S)
        self.assertIsNotNone(step, "no step named 'Measure the built site' in the site job")
        block = step.group(1)
        self.assertRegex(block, rf"(?m)^        run: {re.escape(COMMAND)}$")
        self.assertNotRegex(block, r"(?m)^\s*if:", "the step must not be conditional")
        self.assertNotIn("continue-on-error", block, "the step must be able to fail the build")
        self.assertLess(job.index("- name: Build with Hugo"), step.start())


if __name__ == "__main__":
    unittest.main()
