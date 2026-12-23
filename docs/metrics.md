# Site metrics

Two numbers the site measures about itself. Each one has a pass mark and a decision that it
changes. One command prints both, and it runs on every pull request, in the `site` job:

```bash
python scripts/site_metrics.py public
```

A number that could change no decision is not here. Those are listed at the end with the
reason.

## 1. Dead anchors

- **Question.** Does every link to a place inside a page still land on it?
- **How it is measured.** For each link in the built pages that ends in `#something` and
  points at this site, the page it points at must have an element with that id. The count
  is the links that fail. `#top` and a bare `#` are skipped, because a browser goes to the
  top of the page for both.
- **Pass mark.** 0.
- **Decision it changes.** Whether a change can merge. One dead anchor fails the `site` job.
- **Where the data comes from.** The built pages in `public/`.
- **Baseline.** 0 dead anchors on 2026-12-22, measured on a copy of the live site's four
  pages, fetched that day. Each page has one link that names a heading: the menu's Projects
  link, `/#what-ive-been-building`.
- **The result that would change the decision.** Any count above 0.
- **Known-bad case.** The Projects link depends on the id Hugo makes from the heading
  "What I've been building" in `content/_index.md`. Reword the heading and the id changes.
  `scripts/check_build.py` cannot see that: it checks that the page exists and drops the
  part after the `#`. In the same copy with only that id changed, this command reported 4
  dead anchors, one per page, and exited 1.

## 2. First-load bytes

- **Question.** Can a first visit show the home page without waiting on an extra round trip?
- **How it is measured.** The home page's HTML plus every stylesheet it links, each
  compressed with gzip at level 9, added up. The live server picks the compression each
  browser asks for, so the bytes it sends differ a little from this count.
- **Pass mark.** 14,000 bytes or less. A new connection may send ten segments, at most
  14,600 bytes, before it has to wait for the other end to answer
  ([RFC 6928](https://www.rfc-editor.org/rfc/rfc6928)). The total is held under that, so
  each file alone fits too. The other 600 bytes are room for the response headers.
- **Decision it changes.** Whether a change can merge. That covers a theme update, which
  arrives as an automatic pull request and can grow the stylesheet without anyone here
  editing a line. It also settles whether the site needs a page-speed score in CI (below).
- **Where the data comes from.** `public/index.html` and the stylesheets it links.
- **Baseline.** 8,334 bytes on 2026-12-22, measured with Python 3.13 on a copy of the live
  site fetched that day: 3,770 for the HTML and 4,564 for the one stylesheet. That is 60% of
  the pass mark.
- **The result that would change the decision.** A total above 14,000 bytes. Then the change
  is trimmed, or the pass mark is raised by a recorded decision that says what was bought
  with the extra round trip.
- **Known-bad case.** In the same copy, the link-preview image (`og-image.png`, 25 KB) was
  added to the stylesheet as a `data:` URL, one way a stylesheet grows. The command
  reported 31,088 bytes and exited 1.

## The decision made with them

Both numbers gate every merge, and the site gets no page-speed score job.

A Lighthouse performance score is a weighted mix of five timings: Total Blocking Time 30%,
Largest Contentful Paint 25%, Cumulative Layout Shift 25%, First Contentful Paint 10% and
Speed Index 10%
([Lighthouse performance scoring](https://developer.chrome.com/docs/lighthouse/performance/performance-scoring)).
The site runs no script, so nothing blocks, and the home page shows no image, so its largest
paint is text. What is left to move the score is how many bytes arrive before the first
paint, which is number 2, and the network on the day of the run. The same page says the
score changes between runs for reasons outside the page. A byte count is the same on every
run of one build, needs no browser, and fails for one reason.

Revisit when a page shows an image or the first-load bytes pass 10,000.

## Considered and left out

- **Menu links that something covers, at phone sizes.** This is the miss the gate has had
  most often: review twice caught the 404 page's text lying over the menu on a narrow or
  short screen. Counting it needs a real browser: load each page at a few screen sizes and
  ask which element is at the centre of each menu link. That is a browser download in CI
  and on every machine that runs the gate, so it waits for its own change. The pass mark
  would be 0, and the known-bad case is the build without the `.not-found` rule in
  `assets/css/extended/custom.css`.
- **An accessibility score.** The standard engines run inside a browser too, so this
  belongs in the same change as the item above.
- **Broken links to other sites.** A check by hand on 2026-12-22 found none. A link out
  breaks because of someone else's change, at any time, so a merge gate is the wrong place
  for it: it would fail a pull request that did nothing wrong. Links inside the site are
  already checked by `scripts/check_build.py`.
- **How long the site can be down before the alert.** The uptime check runs every 15
  minutes and emails after 30 minutes of failures (`infra/uptime.tf`), so 30 to 45 minutes.
  A bad deploy is stopped earlier: the new revision is smoke-tested before it gets traffic.
  Shortening the window means more checks, which is a cost question for the maintainer,
  and nothing else would change on this number.
- **Files that differ between two builds of one commit.** One: `.well-known/security.txt`,
  whose Expires line comes from the build time. The pull request report
  (`scripts/compare_builds.py`) lists it as changed, but that report never fails a build, so
  the number would decide nothing.
