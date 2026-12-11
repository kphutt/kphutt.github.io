<!-- backlog-format: 4 -->
# kphutt.github.io backlog

Open work for kphutt.github.io. Closed work is in [kphutt.github.io-archive.md](kphutt.github.io-archive.md). Facts git can't show are in [kphutt.github.io-notes.md](kphutt.github.io-notes.md). The rules for this file are at the [bottom](#how-this-file-works).

## Links

- Repo: https://github.com/kphutt/kphutt.github.io
- Board: this file
- Ask for work: [open an issue](https://github.com/kphutt/kphutt.github.io/issues/new/choose)

Next ID: KP-7

## In progress

| # | Item | Who | Description | Next step | Done when |
|---|---|---|---|---|---|
| | Nothing in progress | | | | |

## Blocked

| # | Item | Who | Description | Next step | Done when | Since |
|---|---|---|---|---|---|---|
| | Nothing blocked | | | Waiting on: ... | | 2026-12-11 |

## Ready to build

| # | Item | Who | Description | Next step | Done when |
|---|---|---|---|---|---|
| KP-1 | Verify the opentofu Dependabot entry | agent | Since [#91](https://github.com/kphutt/kphutt.github.io/pull/91), the weekly `opentofu` entry in `.github/dependabot.yml` should open replacement PRs: one grouped google and google-beta PR, one cloudflare PR and one archive PR. The archive bump may plan a replace of `google_storage_bucket_object.cost_cutoff_source` (`infra/cost-cutoff.tf:198`, whose object name comes from `output_md5`), which is harmless. | The first weekly run opened [#92](https://github.com/kphutt/kphutt.github.io/pull/92) (google group), [#93](https://github.com/kphutt/kphutt.github.io/pull/93) (cloudflare) and [#94](https://github.com/kphutt/kphutt.github.io/pull/94) (archive), each changing `infra/versions.tf` and `infra/.terraform.lock.hcl`. The agent checks each PR's lock hashes and plan once its checks pass; the maintainer applies each through `scripts/apply_infra.py` (it reads secrets through one 1Password prompt), rerunning with `--allow-replace` for that one resource only if the plan wants to replace it | Each opened PR changes `infra/.terraform.lock.hcl` with hashes for every platform, passes the `infra` check, and is planned and applied through `python scripts/apply_infra.py` with a clean re-plan |
| KP-4 | Say Pages cannot be turned off in the docs | agent | `docs/design/cutover-runbook.md` ("Retiring Pages") still tells the reader to unpublish Pages, and `docs/decisions/0001-custom-domain-on-cloud-run.md` ("To revisit") says Pages "can be switched off now", but GitHub refuses to turn Pages off for a `<user>.github.io` repo (the notes' 2026-12-11 Decision). A reader following either doc cold would try a step that cannot work. | Start from the notes' "GitHub Pages stays on" Decision: say in both docs that the custom domain was removed and the `github-pages` environment deleted, that Pages stays on and serves a 404 at kphutt.github.io, and why; leave `docs/design/site-move.md` as it is | Neither doc tells the reader to turn Pages off or says it can be, and both link to or restate the reason it stays on |
| KP-5 | Use one tagline on both preview images | agent | `scripts/make_og_image.py` (`TAGLINE`, which renders `static/og-image.png`, the JSON-LD image in `layouts/partials/templates/schema_json.html`) says "identity and security infrastructure", while `scripts/make_profile_card.py`, `hugo.toml` `description` and `content/_index.md` say "identity and security systems". The newer wording came in with [#75](https://github.com/kphutt/kphutt.github.io/pull/75), so the older image is the odd one out. | Change `TAGLINE` in `scripts/make_og_image.py` to match `hugo.toml`'s description, rerun it and commit the regenerated `static/og-image.png` | `TAGLINE` in `scripts/make_og_image.py` reads "systems", matching `scripts/make_profile_card.py` and `hugo.toml`, and `static/og-image.png` is regenerated from it |
| KP-6 | Drop the private merge alias from Git attribution | agent | The "Git attribution" section of `AGENTS.md` tells contributors to merge with `gh merge-safe <pr> --squash --body …`, which is a local alias, not a `gh` command, in a public file. A contributor reading it cold cannot run it, and the rule needs only the squash merge's own message. | Reword the last sentence of `AGENTS.md` "Git attribution" to say the squash merge gets its own message ending with the `Closes:` paragraph, without naming the alias; keep the trailer names the rule forbids, since they are its subject | `AGENTS.md` names no `gh merge-safe` and still says to squash with a message ending in the `Closes:` paragraph |

## Needs definition

| # | Item | Who | Description | Next step | Done when |
|---|---|---|---|---|---|

## How this file works

<!-- backlog-rules v2. -->
<!-- Rules block from kphutt/skills backlogs at b67f5c49f60251cf986d77e7fbe2a32c468c0404. -->

- One writer. Only the maintainer's backlog-sync PRs (titled `chore(backlog):`) edit this file, the archive and the notes. The backlog step runs from `main` after merges, as its own small PR, one at a time. Feature PRs, contributor PRs included, never edit these three files.
- Closing. A PR names the item it finishes with a `Closes: KP-12` line in its body, or `Closes: none, <reason>`. After merge, the backlog step moves the row to the archive with the PR, the commit and, once a release contains it, the version. If a PR closes a row and also edits the board, its archive row cites "the commit that adds this row", and the next sync replaces that with the full hash. If the PR that opened a row never merged, the archive row cites the PR that replaced it, and that sync PR says `Closes: none, <reason>`.
- IDs. Every item has a permanent ID that is never reused. The `KP-` prefix keeps GitHub from reading it as an issue or PR number. Only the backlog step assigns IDs, from the `Next ID` line near the top of this file, and raises it in the same commit.
- Order. A row's position is its order. The next item is the top row of In progress, or else the top row of Ready to build. A Features table ranks Ready to build (see Features). The top In progress row names its PR in Description or Next step, and its Next step says when with `Waiting on:`, once, when, if, until or after; the top Ready to build row names a PR, path or link to start from.
- Sections are status. In progress: one of our own open PRs, draft allowed, carries the item's `Closes:` line. Blocked: waiting on something named in Next step, since the date in Since. A row that reads "blocked, then only if X" is a decision, not a wait: it goes in Needs definition with Who set to the person who decides. Ready to build: defined, with a Done when. Needs definition: not yet ready to build. On hold: parked by the maintainer (see On hold).
- Decision rows. A design question is a Needs definition row with Who `maintainer`. Its Next step starts `Missing: ` and names the choice still to make. Its Done when is "a merged change to <doc> § <section>", naming the doc and the section that will hold the answer.
- Features. An optional `## Features` section holds one table that says which open rows serve which feature: a short name, the outcome in one sentence that says who notices it, a runnable Done when, and the row IDs in the Rows cell, the only place that link is written. Every open row, Needs definition, On hold and Research included, is listed under exactly one feature. A Rows cell lists only open rows, never archived ones. The maintainer reviews features and sets their order.
- Features for review. A sync PR that adds, changes, reorders or finishes a feature, or moves a row out of On hold, starts its body with a short list of each, saying what changed and why. A feature is archived only after the maintainer confirms, so that PR is held until they answer. A PR that changes only rows needs no list.
- Feature order. The top feature comes first, and Ready to build rows follow it, except where a Blocks or Blocked by link says otherwise.
- Finishing a feature. Once the maintainer confirms its Done when held, the same PR adds one line under `## Features done` in the notes file (the date, the feature name, the IDs of the rows it shipped (from the archive), and the PR or check that showed the Done when held) and removes the feature's row from the table.
- Needs the maintainer. An optional `## Needs the maintainer` section, after `Next ID` and above In progress, lists in one place every open row whose Who is `maintainer`. Each line is `- <ID>: <the one thing the maintainer must do, in plain words>` (a decision, an approval, a login, or a reserved action such as a publish, new access or a secret value), or the one line `- none`. It is an index, not a status: nothing moves, and the row's Who and its own section stay the source of truth. Every listed row exists, is open and has Who `maintainer`, and every open row with Who `maintainer` is listed. Who is `maintainer` here only when the maintainer must act now: a reserved action (a publish, an install, new access, a secret value, a public post), or a decision that blocks ready work and that data cannot settle. A row the maintainer parked in On hold also has Who `maintainer`, since only they can move it out, and its index line says what they must decide (for example "say go or keep holding"). A row parked under a recorded Deferred line with a reopen trigger has Who `agent`, even in On hold, and the agent re-checks the trigger. When the trigger fires, the agent sets Who to `maintainer`, says in the Next step that the trigger fired, and lists the row in the index, so the maintainer decides whether to move it out. A choice that no data ranks becomes a Dial or Deferred line with Who `agent`, never an ask, unless deferring it would block ready work (then it is a decision row with Who `maintainer`), and a wording approval is settled by review, so Who is `agent`.
- On hold. An optional `## On hold` section, after Needs definition, parks work until the maintainer says go. It is not Blocked: nobody else is being waited on. Columns are the Blocked ones, Who is `maintainer` unless the row is parked under a recorded Deferred line with a reopen trigger, which sets Who to `agent` and names the line as `Deferred line of <date>` in its Next step, and Since is the date it was parked. Next step starts `Ready: ` and the first concrete step (Done when is then a runnable check. `Open:` marks a Done when that is still a question, so a `Ready:` row never starts it) or `Needs definition: ` and what is missing. Agents never pick an On hold row. Only the maintainer moves one out, in a `chore(backlog):` PR listed under Features for review, or stated in the PR body for a row in no feature, in a backlog with no Features table. A row in In progress or Ready to build never says `Blocked by` an On hold row. A feature whose open rows are all On hold stays in the Features table, last.
- Decide before measuring (optional). When work runs experiments, a migration or a measured comparison, its plan merges as its own PR before the first run. The check: the plan PR's merge time comes before the first run's start time. Delete this line if the project runs no such work.
- Work with no PR, such as a settings change, stays in Ready to build until the backlog step archives it. A settings row closes only after the setting is read back.
- Who. Whoever must act now. `agent`: any agent may pick it up. `maintainer`: the maintainer must act now, for a reserved action (such as a secret value or an account setting) or a decision that blocks ready work and that data cannot settle. A row set to `maintainer` only for a policy decision goes back to `agent` once that decision is written down, for example in AGENTS.md.
- Row bar. A Description is at most two sentences: what the item is and why it matters. Detail goes in the linked issue or decision record, or in the notes file when the row has neither. A Next step names the condition to check, not a snapshot of today: "update the branch if it conflicts with main", not "it is behind main".
- Public. This file is public. It never holds an unfixed security issue, a private link, personal data or a local path. People appear only by @handle.
- Seeding. A backlog PR from `main` may add or re-plan many rows at once. It follows every other rule here.
- Asking for work. Open a GitHub issue. Accepted issues become rows that cite the issue number. The board holds planned work: ours, plus accepted issues.
- Outside pull requests. An outside PR never edits a row while it is open. At merge, the maintainer's squash message adds `Closes: KP-12`, and the next backlog step archives the row with the PR and credits the @handle. Before starting a row, check for an open PR that links its issue, and review that PR instead. Open PRs are reviewed before the board's next item.
