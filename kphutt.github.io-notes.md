<!-- backlog-format: 4 -->
# kphutt.github.io notes

What git can't show: facts, and dated decisions, that are not a how-to (those go in `AGENTS.md` or `CONTRIBUTING.md`). A design decision with long reasoning still gets its own decision record, and its line here links to it. Only the maintainer's backlog-sync PRs (titled `chore(backlog):`) edit this file.

- **One bold fact.** Then the reason, in one or two sentences.
- **A measured number is a dated past run.** Write "took 58 to 71 ms in those runs", with the version, the machine and the run count, never a fixed property of the code.

## Decisions

Newest first.

- 2026-12-22. Decision: KP-15 goes above KP-16 in Ready to build. Data: KP-15 fixes a table that can mislead visitors today and has a one-step check (compare two lists), while KP-16 is open-ended research that changes no visible page. Cost accepted: the metrics wait behind a small fix. Revisit: when KP-15 is closed.
- 2026-12-12. Decision: a stale lock constraint gets fixed by a script someone runs (KP-9), not by a workflow that pushes to Dependabot's branch. Data: [GitHub's docs](https://docs.github.com/en/code-security/reference/supply-chain-security/troubleshoot-dependabot/dependabot-on-actions) say workflows Dependabot triggers get a read-only token by default, so pushing would mean granting one write access. Cost accepted: one command per provider bump. Revisit: if running it by hand becomes a burden.
- 2026-12-12. Decision: KP-7 and KP-8 go above KP-4. Data: KP-5 and KP-8 both change Python under `scripts/`, so KP-7 settles how their tests are proved; the stale constraint KP-8 catches came in all four provider bumps so far ([#92](https://github.com/kphutt/kphutt.github.io/pull/92), [#93](https://github.com/kphutt/kphutt.github.io/pull/93), [#94](https://github.com/kphutt/kphutt.github.io/pull/94), [#99](https://github.com/kphutt/kphutt.github.io/pull/99)). Cost accepted: the docs fix in KP-4 waits two rows. Revisit: when KP-7 and KP-8 are closed.
- 2026-12-10. Decision: kphutt.com rollback is tested. Data: https://github.com/kphutt/kphutt.github.io/pull/90#issuecomment-7613894293. Cost accepted: about one minute on the previous revision. Revisit: when rollback.yml or the service changes.
- 2026-12-11. Decision: explainables rollback is tested and the deploy-identity change is live. Data: https://github.com/kphutt/kphutt.github.io/pull/89#issuecomment-7614053606. Cost accepted: none. Revisit: when rollback.yml or the identity condition changes.
- 2026-12-11. Decision: GitHub Pages stays on. Data: `gh api -X DELETE repos/kphutt/kphutt.github.io/pages` returned HTTP 422 "Deactivating GitHub pages for this repository is not allowed" (a `<user>.github.io` repo is a user site); kphutt.github.io serves 404 and nothing depends on it. Cost accepted: none. Revisit: only if the repo is renamed (not planned).
- 2026-12-11. Decision: /infra Dependabot uses the opentofu ecosystem. Data: [#91](https://github.com/kphutt/kphutt.github.io/pull/91) and its PR body. Cost accepted: none. Revisit: if the first opentofu PR fails the infra check.
