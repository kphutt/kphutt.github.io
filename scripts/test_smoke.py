"""The smoke test must fail when the site it looks at is broken.

It decides whether a new revision gets traffic, and a healthy build never makes one of its
checks fail, so a check that stopped working would go unnoticed. These tests run it against
a small local server: once healthy, then once per break, expecting exactly that problem.
"""

import contextlib
import io
import threading
import tomllib
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

import smoke

ORIGIN = smoke.site_origin()
WANT = smoke.expected_headers()
CSS = "/assets/css/stylesheet.0a1b.css"
HOME = f'<link rel="stylesheet" href="{CSS}"><link rel="icon" href="/favicon.ico">'
TITLE = tomllib.loads(smoke.HUGO.read_text(encoding="utf-8"))["title"]
MISSING = "/this-page-does-not-exist/"


def healthy_site():
    """path -> [status, headers, body] for a site that passes every check."""
    def page(content_type, body="", cache="public, max-age=300", status=200):
        return [status, {**WANT, "Content-Type": content_type, "Cache-Control": cache}, body]

    html, xml, text = "text/html", "application/xml", "text/plain; charset=utf-8"
    sitemap = "".join(f"<loc>{ORIGIN}{path}</loc>" for path in ("/", "/about/"))
    return {
        "/": page(html, HOME),
        "/about/": page(html),
        "/sitemap.xml": page(xml, sitemap),
        "/robots.txt": page(text),
        "/llms.txt": page(text),
        "/.well-known/security.txt": page(text, "Contact: x\nExpires: y\n"),
        "/index.xml": page(xml),
        "/og-image.png": page("image/png", cache="public, max-age=86400"),
        "/favicon.ico": page("image/x-icon", cache="public, max-age=86400"),
        CSS: page("text/css", cache="public, max-age=31536000, immutable"),
        "/posts": [308, {**WANT, "Location": "/posts/"}, ""],
        MISSING: page(html, f"<title>{TITLE}</title>{HOME}", status=404),
        "www": [301, {"Location": f"{ORIGIN}/posts/brochure/"}, ""],
    }


def run_smoke(site, *flags):
    """Serve `site`, run the smoke test on it, and return (exit code, problems it listed)."""
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            key = "www" if self.headers["Host"].startswith("www.") else self.path
            status, headers, body = site.get(key, [404, WANT, ""])
            self.send_response(status)
            for name, value in headers.items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(body.encode())

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
    out = io.StringIO()
    argv = ["smoke.py", *flags, f"http://127.0.0.1:{server.server_port}"]
    try:
        with (mock.patch("sys.argv", argv), mock.patch.object(smoke.time, "sleep"),
              contextlib.redirect_stdout(out)):
            code = smoke.main()
    finally:
        server.shutdown()
        server.server_close()
    return code, [line[4:] for line in out.getvalue().splitlines() if line.startswith("  - ")]


class Smoke(unittest.TestCase):
    def assert_fails(self, change, *problems, flags=()):
        site = healthy_site()
        change(site)
        self.assertEqual(run_smoke(site, *flags), (1, list(problems)))

    def test_a_healthy_site_passes(self):
        self.assertEqual(run_smoke(healthy_site()), (0, []))
        self.assertEqual(run_smoke(healthy_site(), "--local"), (0, []))

    def test_each_security_header_missing_from_one_page(self):
        self.assertEqual(len(WANT), 7)
        for name, value in WANT.items():
            with self.subTest(name):
                self.assert_fails(lambda s: s["/about/"][1].pop(name),
                                  f"/about/: {name} is None, expected {value!r}")

    def test_a_security_header_missing_from_the_redirect(self):
        name, value = next(iter(WANT.items()))
        self.assert_fails(lambda s: s["/posts"][1].pop(name),
                          f"/posts redirect: {name} is None, expected {value!r}")

    def test_a_sitemap_page_that_is_gone(self):
        self.assert_fails(lambda s: s["/about/"].__setitem__(0, 404),
                          "/about/: status 404, expected 200")

    def test_a_sitemap_that_lists_nothing_or_another_site(self):
        self.assert_fails(lambda s: s["/sitemap.xml"].__setitem__(2, ""), "sitemap.xml lists no pages")
        self.assert_fails(lambda s: s["/sitemap.xml"].__setitem__(2, "<loc>https://example.com/</loc>"),
                          f"sitemap lists https://example.com/, which is not under {ORIGIN}")

    def test_a_stylesheet_linked_by_an_absolute_url(self):
        for href in (ORIGIN + CSS, "//example.com" + CSS):
            with self.subTest(href):
                self.assert_fails(lambda s: s["/"].__setitem__(2, HOME.replace(CSS, href)),
                                  f"homepage loads {href}, which is not a relative URL on this host",
                                  "homepage links no fingerprinted stylesheet")

    def test_a_wrong_posts_redirect(self):
        for status, location in ((308, "/posts"), (308, f"{ORIGIN}/posts/"), (302, "/posts/"), (200, "")):
            with self.subTest(status=status, location=location):
                self.assert_fails(lambda s: s.update({"/posts": [status, {**WANT, "Location": location}, ""]}),
                                  f"/posts: status {status} Location {location!r}, expected a redirect to exactly /posts/")

    def test_a_wrong_content_type_or_cache_rule(self):
        self.assert_fails(lambda s: s["/robots.txt"][1].update({"Content-Type": "text/html"}),
                          "/robots.txt: Content-Type 'text/html', expected text/plain")
        self.assert_fails(lambda s: s[CSS][1].update({"Cache-Control": "no-cache"}),
                          f"{CSS}: Cache-Control 'no-cache', expected 'public, max-age=31536000, immutable'")

    def test_a_path_that_should_not_answer(self):
        for path in ("/livez", "/readyz", "/metrics", "/.git/config"):
            with self.subTest(path):
                self.assert_fails(lambda s: s.update({path: [200, WANT, ""]}), f"{path}: status 200, expected 404")

    def test_an_etag_on_the_homepage(self):
        self.assert_fails(lambda s: s["/"][1].update({"ETag": "x"}),
                          "/: has an ETag header, so etag = false did not take effect")

    def test_a_security_txt_without_its_fields(self):
        self.assert_fails(lambda s: s["/.well-known/security.txt"].__setitem__(2, "Contact: x"),
                          "/.well-known/security.txt has no Contact or Expires field")

    def test_the_servers_own_404_page(self):
        self.assert_fails(lambda s: s[MISSING].__setitem__(2, "<style></style>404 Not Found"),
                          "404 response is not this site's 404 page (no site stylesheet or title, or an inline <style>)")

    def test_a_wrong_www_redirect_is_seen_with_local_only(self):
        def change(site):
            site["www"][1]["Location"] = ORIGIN + "/"
        self.assert_fails(change, f"www.kphutt.com/posts/brochure/: status 301 Location '{ORIGIN}/', "
                                  f"expected 301 to {ORIGIN}/posts/brochure/", flags=["--local"])
        site = healthy_site()
        change(site)
        self.assertEqual(run_smoke(site), (0, []))


if __name__ == "__main__":
    unittest.main()
