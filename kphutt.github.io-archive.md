<!-- backlog-format: 4 -->
# kphutt.github.io archive

Closed work, newest first. Open work is in [kphutt.github.io-backlog.md](kphutt.github.io-backlog.md). Only the maintainer's backlog-sync PRs (titled `chore(backlog):`) edit this file.

| # | Closed | Item | What wrapped up | Shipped in |
|---|---|---|---|---|
| <a id="kp-6"></a>KP-6 | 2026-12-12 | Drop the private merge alias from Git attribution | `AGENTS.md` no longer names the alias; it says to take the squash message from the PR body, leave out any added footer and end with the `Closes:` paragraph | [#105](https://github.com/kphutt/kphutt.github.io/pull/105), de850772ff3cfe57ec9fdea696b9ed22b02b57e7 |
| <a id="kp-4"></a>KP-4 | 2026-12-12 | Say Pages cannot be turned off in the docs | `docs/design/cutover-runbook.md`, `docs/decisions/0001-custom-domain-on-cloud-run.md` and `docs/design/site-move.md` say Pages stays on, serving a 404, and why | [#103](https://github.com/kphutt/kphutt.github.io/pull/103), c8263b083f53a4eaa30a8798f01c6533c524f068 |
| <a id="kp-5"></a>KP-5 | 2026-12-12 | Use one tagline on both preview images | `TAGLINE` in `scripts/make_og_image.py` reads "systems", and `static/og-image.png` is regenerated from it | [#104](https://github.com/kphutt/kphutt.github.io/pull/104), 9fcd9c46523b714e6fd228b4350ca78a929ce1b6 |
| <a id="kp-8"></a>KP-8 | 2026-12-12 | Catch a stale constraint in the provider lock | `scripts/check_infra.py` fails when a lock `constraints` line differs from `infra/versions.tf`, with tests, and the two stale google lines are fixed | [#102](https://github.com/kphutt/kphutt.github.io/pull/102), ca3e2810d8f1f7cdafee8f3ad519b6bba4ada131 |
| <a id="kp-7"></a>KP-7 | 2026-12-12 | Prove Python tests with a mutation tool | `AGENTS.md` ("Proving a change") gives the one mutation command for changed Python lines and says how YAML and other config changes are proved | [#101](https://github.com/kphutt/kphutt.github.io/pull/101), 8471425df63c3628da4838ced46f00be68bb37c3 |
| <a id="kp-3"></a>KP-3 | 2026-12-11 | Write down the Closes format and the backlog step | `AGENTS.md`, a new `CONTRIBUTING.md` and `.github/PULL_REQUEST_TEMPLATE.md` each show the `Closes: KP-12` and `Closes: none, <reason>` forms, and `AGENTS.md` lists the backlog step | [#97](https://github.com/kphutt/kphutt.github.io/pull/97), 9b9b492a19079f6b4e803bdbf7374ad6e7ebe975 |
| <a id="kp-2"></a>KP-2 | 2026-12-11 | Run the backlog check in the gate | `scripts/check_backlog.py` runs in the `site` job of `.github/workflows/hugo.yml` and in `scripts/local_verify.py` with the same command, pinned by two tests in `scripts/test_ci_runs_unit_tests.py` | [#96](https://github.com/kphutt/kphutt.github.io/pull/96), a4c1dd88ef4d160340eb2fbcf4a750a4cd7cc4c4 |
