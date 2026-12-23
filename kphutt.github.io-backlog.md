<!-- backlog-format: 4 -->
# kphutt.github.io backlog

Open work for kphutt.github.io. Closed work is in [kphutt.github.io-archive.md](kphutt.github.io-archive.md). Facts git can't show are in [kphutt.github.io-notes.md](kphutt.github.io-notes.md). The rules for this file are at the [bottom](#how-this-file-works).

## Links

- Repo: https://github.com/kphutt/kphutt.github.io
- Board: this file
- Ask for work: [open an issue](https://github.com/kphutt/kphutt.github.io/issues/new/choose)

Next ID: KP-17

## Needs the maintainer

- KP-1: run `python scripts/apply_infra.py` from current `main` and approve its 1Password prompt
- KP-10: give one to three symbol ideas for the favicon
- KP-11: say whether your yes to the explainers alerts covers updating the two existing alert policies
- KP-12: write one plain sentence naming the kind of identity work for the home page
- KP-13: say yes, edit or no to the held home-page essay and posts-page intro edits
- KP-14: run `python scripts/apply_infra.py` so the lodestar, explainers and Bluesky handle record ids can be read from the live zone

## In progress

| # | Item | Who | Description | Next step | Done when |
|---|---|---|---|---|---|
| | Nothing in progress | | | | |

## Blocked

| # | Item | Who | Description | Next step | Done when | Since |
|---|---|---|---|---|---|---|
| KP-1 | Verify the opentofu Dependabot entry | maintainer | The first weekly run of the `opentofu` entry from [#91](https://github.com/kphutt/kphutt.github.io/pull/91) opened [#92](https://github.com/kphutt/kphutt.github.io/pull/92), [#93](https://github.com/kphutt/kphutt.github.io/pull/93) and [#94](https://github.com/kphutt/kphutt.github.io/pull/94), all merged; only the apply is left. The archive bump may plan a replace of `google_storage_bucket_object.cost_cutoff_source` (`infra/cost-cutoff.tf`), which is harmless. | Waiting on: the maintainer to run `python scripts/apply_infra.py` from `main` (it reads secrets through one 1Password prompt), rerunning with `--allow-replace` for that one resource only if the plan wants to replace it, and, on a checkout older than [#102](https://github.com/kphutt/kphutt.github.io/pull/102), discarding the lock-file rewrite `tofu init` leaves; then the agent checks the re-plan is clean and takes up [#99](https://github.com/kphutt/kphutt.github.io/pull/99), which is held until this apply so it starts from a clean state | Each opened PR changes `infra/.terraform.lock.hcl` with hashes for every platform, passes the `infra` check, and is planned and applied through `python scripts/apply_infra.py` with a clean re-plan | 2026-12-11 |
| KP-11 | Add the explainers.kphutt.com uptime check and alerts | maintainer | The change is ready on a local branch and not pushed. It adds one uptime check and updates the two existing alert policies (site down, certificate expiring) in place to include it, bringing all five hostnames to about 44,640 checks a month, under 5% of the [1,000,000 free monthly checks](https://cloud.google.com/stackdriver/pricing). | Waiting on: the maintainer to say whether their yes to the alerts covers updating the two existing policies. Recommendation: yes, because the policies change only to include the new check, nothing is destroyed, and it costs nothing | `explainers.kphutt.com` has an uptime check that both alert policies include, and the plan shows 0 to destroy | 2026-12-22 |
| KP-12 | Reword "consulted on human identity systems" on the home page | maintainer | The suggested replacement changes what the phrase means, and no source in the repo shows what the work was. | Waiting on: the maintainer's own wording. Recommendation: write one plain sentence naming the kind of work | `content/_index.md` carries the maintainer's sentence in place of the phrase | 2026-12-22 |
| KP-13 | Decide on the held home-page and posts-page edits | maintainer | Edits that tighten the wording of the home-page essay and the posts-page intro are drafted and held locally. No essay or prose edit goes out without the maintainer's yes, so the draft is not published, even as a draft PR. | Waiting on: the maintainer's yes, edit or no. Recommendation: say yes or edit after reading the draft | The maintainer has answered, and a merged PR carries the edits they approved, or the row is dropped on a no | 2026-12-22 |
| KP-14 | Fill in the Cloudflare record ids for lodestar, explainers and the Bluesky handle | maintainer | In `infra/dns.tf`, `id` is `null` for `lodestar` and `explainers` in `service_records` and for `atproto` in `identity_records`. One live read of the zone gives all three ids, so a fresh state adopts the records instead of making copies. | Waiting on: the maintainer to run `python scripts/apply_infra.py` (it needs 1Password), then an agent writes the ids in | `infra/dns.tf` holds all three records' real ids and the re-plan is clean | 2026-12-22 |

## Ready to build

| # | Item | Who | Description | Next step | Done when |
|---|---|---|---|---|---|
| KP-15 | Project table matches the profile | agent | The project table in `content/_index.md` should list the same public projects as the [GitHub profile README](https://github.com/kphutt/kphutt), and the purnell-maneuver line should match its GitHub description. | Start from `content/_index.md` and the profile README, and change only table rows | The two lists match, checked against the profile README at merge time, and the purnell-maneuver line matches its GitHub description |
| KP-16 | Metrics that drive decisions | agent | Find one to three numbers that help this site make decisions, verify its own work and test itself. Each has a question, a way to measure it, a pass mark, the decision it changes, where the data comes from, today's value, and the result that would change the decision; drop any that would change nothing. | Start from `scripts/local_verify.py` and the data the repo already has, then outside evidence cited by URL. Use the top model tier to work out the metrics; running the finished checks needs no special model. Each number comes from one committed command, shown to catch a known-bad case. Anything paid, any visitor tracking, or anything visitors would see goes to the maintainer first. Ideas: page speed and accessibility scores, broken links, how long a bad deploy stays live before a check catches it | The numbers are recorded with their baselines, and one real decision has been made with them |

## Needs definition

| # | Item | Who | Description | Next step | Done when |
|---|---|---|---|---|---|
| KP-10 | Pick a personal symbol for the favicon | maintainer | The maintainer wants a personal symbol in place of the favicon that `scripts/make_favicons.py` generates. No symbol has been picked, so nothing can be drawn yet. | Missing: one to three symbol ideas for an agent to draw as favicon options | A merged change to `kphutt.github.io-notes.md` § Decisions |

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
