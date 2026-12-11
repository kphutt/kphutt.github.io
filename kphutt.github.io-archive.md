<!-- backlog-format: 4 -->
# kphutt.github.io archive

Closed work, newest first. Open work is in [kphutt.github.io-backlog.md](kphutt.github.io-backlog.md). Only the maintainer's backlog-sync PRs (titled `chore(backlog):`) edit this file.

| # | Closed | Item | What wrapped up | Shipped in |
|---|---|---|---|---|
| <a id="kp-3"></a>KP-3 | 2026-12-11 | Write down the Closes format and the backlog step | `AGENTS.md`, a new `CONTRIBUTING.md` and `.github/PULL_REQUEST_TEMPLATE.md` each show the `Closes: KP-12` and `Closes: none, <reason>` forms, and `AGENTS.md` lists the backlog step | [#97](https://github.com/kphutt/kphutt.github.io/pull/97), 9b9b492a19079f6b4e803bdbf7374ad6e7ebe975 |
| <a id="kp-2"></a>KP-2 | 2026-12-11 | Run the backlog check in the gate | `scripts/check_backlog.py` runs in the `site` job of `.github/workflows/hugo.yml` and in `scripts/local_verify.py` with the same command, pinned by two tests in `scripts/test_ci_runs_unit_tests.py` | [#96](https://github.com/kphutt/kphutt.github.io/pull/96), a4c1dd88ef4d160340eb2fbcf4a750a4cd7cc4c4 |
