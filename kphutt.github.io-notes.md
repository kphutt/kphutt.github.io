<!-- backlog-format: 4 -->
# kphutt.github.io notes

What git can't show: facts, and dated decisions, that are not a how-to (those go in `AGENTS.md` or `CONTRIBUTING.md`). A design decision with long reasoning still gets its own decision record, and its line here links to it. Only the maintainer's backlog-sync PRs (titled `chore(backlog):`) edit this file.

- **One bold fact.** Then the reason, in one or two sentences.
- **A measured number is a dated past run.** Write "took 58 to 71 ms in those runs", with the version, the machine and the run count, never a fixed property of the code.

## Decisions

Newest first.

- 2026-12-10. Decision: kphutt.com rollback is tested. Data: https://github.com/kphutt/kphutt.github.io/pull/90#issuecomment-7613894293. Cost accepted: about one minute on the previous revision. Revisit: when rollback.yml or the service changes.
- 2026-12-11. Decision: explainables rollback is tested and the deploy-identity change is live. Data: https://github.com/kphutt/kphutt.github.io/pull/89#issuecomment-7614053606. Cost accepted: none. Revisit: when rollback.yml or the identity condition changes.
- 2026-12-11. Decision: GitHub Pages stays on. Data: `gh api -X DELETE repos/kphutt/kphutt.github.io/pages` returned HTTP 422 "Deactivating GitHub pages for this repository is not allowed" (a `<user>.github.io` repo is a user site); kphutt.github.io serves 404 and nothing depends on it. Cost accepted: none. Revisit: only if the repo is renamed (not planned).
- 2026-12-11. Decision: /infra Dependabot uses the opentofu ecosystem. Data: [#91](https://github.com/kphutt/kphutt.github.io/pull/91) and its PR body. Cost accepted: none. Revisit: if the first opentofu PR fails the infra check.
