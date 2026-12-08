# 0013: Pins that keep up with projects, and caps that say when they come off

<!-- Add a line for this record to the index in docs/decisions/README.md (CI checks). -->

Status: Approved (2026-12-08, agreed by the reviewer and the planner)
Date: 2026-12-08
Authors: Stephen Cox

## Context

Two kinds of version limit reach Python projects from this overlay, and both have gone wrong.

### Pins: Renovate has never bumped a template pin on its schedule

template-base's decision 0002 runs self-hosted Renovate weekly in every template repository
(`pin-bumps.yml`, calling base's at a pinned SHA, with base's preset `renovate/templates.json5`), so that a
pin in a template moves within a week of a project's Dependabot moving it. It doesn't:

- Every template still pins `astral-sh/setup-uv` at v10.3.3 (released 2026-10-28). v10.4.0 came out on
  2026-11-20 and v10.4.2 on 2026-12-03. Projects' Dependabot has moved them on: trackie's `stack-ci.yml` and
  `base-ci.yml` are on v10.4.2, qbt-rules' on v10.4.0. Those lines are in template-owned files, so the next
  template update that touches them is a three-way conflict (base's `test_a_conflict_is_staged_for_the_pr`
  is exactly this case), resolved by hand in the update PR.
- **The cause.** The preset says `schedule: ["before 4am on sunday"]` (UTC: it sets no timezone), and the
  callers' cron is `43 2 * * 0` (python) or `23 2 * * 0` (base). GitHub starts scheduled workflows late
  under load: all 35 scheduled `Pin bumps` runs in the seven template repositories since 2026-11-08 started
  between 09:00 and 11:59 UTC, none before 04:00. Outside its schedule Renovate extracts and looks up every
  dependency, then creates no branch, and says so only at debug level. template-python's run of 2026-12-06
  shows it: 49 dependencies extracted, an upgrade computed for `ghcr.io/astral-sh/uv` (0.13.6 to 0.13.13,
  logged as an "upgrade collision" in the `renovate/template-pins` branch: two different targets for the
  same image in `includes/docker/builder.Dockerfile.jinja`, 0.13.13 and 0.13.12), no branch, no PR,
  exit 0. The
  only Renovate PR Courier ever opened in any template repository (template-container#8, 2026-11-02) came
  from a manual run, where `pin-bumps.yml` lifts the schedule with `RENOVATE_FORCE`.
  The run times and the log are kept privately, not in this repository.
- **Even when it works, projects get ahead.** 0002's open question 4 kept projects' Dependabot bumping
  template-owned workflows, on the grounds that an identical bump in the template merges cleanly, and said
  to revisit "if `copier update` conflicts on pins after a month of weekly bumps". The month never ran,
  because of the schedule. But the two projects above show the general case: Dependabot's weekly PR is
  merged on a different day in each project, or not at all, so a project is often on a different version
  from the template, not the same one, and that conflicts.

### Caps: one cap, three copies, no exit

- template-python 2.8.0 (#87) added `"opentelemetry-api<1.46"` to a service's `dependencies`, because
  opentelemetry-api 1.46.0 makes every FastAPI request raise `TypeError` from `get_logger` (FastAPI 0.165
  depends on opentelemetry-api directly). Its comment says to remove the line "when a fastapi release
  works with it".
- qbt-rules and trackie added the same cap by hand on 2026-12-04, one with its own comment. trackie then
  took the template's line through an update and now lists `opentelemetry-api<1.46` **twice**: the three-way
  merge kept both insertions.
- **The break was in opentelemetry-api, and it is already fixed.** Checked 2026-12-08 with a request
  through FastAPI's `TestClient` (the probe output is kept privately):

  | fastapi | opentelemetry-api | Result |
  |---|---|---|
  | 0.165.1 | 1.46.0 | `TypeError: get_logger() takes 1 positional argument but 3 …` |
  | 0.165.1 | 1.46.1 | 200 |
  | 0.165.2 | 1.46.1 | 200 |
  | 0.165.2 | 1.45.2 | 200 |

  So `<1.46` now holds projects off a working release, and its comment's exit ("a fastapi release works
  with it") would never be met, because no fastapi release was needed.
- Nothing checks that a cap says why it is there or when it can go, nothing notices a duplicate, and the
  project-side rule that grew around it (the cap must be in place before FastAPI lock updates) has no end
  either.

### Constraints

- template-base owns the Renovate preset, the called `pin-bumps.yml`, and the workflows `base-*.yml`,
  `pr-title.yml` and `template-update.yml`. Changes there are out of this record's reach (the pin and cap
  work is cleared for template-python and template-container only); they are listed as follow-ups.
- This overlay owns `.github/dependabot.yml` (a stack slot, decision 0001), `pyproject.toml.jinja`, the
  `python-*` workflows, `stack-ci.yml` and `scripts/checks.d/20-python.sh`. template-container owns its
  own `renovate.json` and `container-*.yml`.
- `template/.agents/stack.md.jinja` sits near the 6,750-character AGENTS.md budget (2026-12-04 trims): a
  new rule must live in a check's message and the wiki, not there.

## Decision

### 1. Renovate runs whenever its workflow runs (template-python, template-container)

Each repository's own `renovate.json` overrides the preset's window:

```json
"schedule": ["at any time"]
```

The workflow's cron is then the only schedule: one place, not two that can disagree. A repository's own
config wins over an `extends` preset in Renovate, so nothing else changes. This is a repository file, not
under `template/`: `ci:`, no release.

It is a stopgap for one line of base's preset. The right fix is in `renovate/templates.json5` (follow-up
A), after which these two lines come out again. Until then template-base, -typescript, -obsidian, -go and
-actors keep the fault.

Once it merges, one manual run of `Pin bumps` in each of the two repositories (`gh workflow run
pin-bumps.yml -R andronics/template-python`, and the same for container) brings the backlog as Courier's
`fix(deps)` and `chore(deps)` PRs, reviewed and merged as usual. No pin is bumped by hand (AGENTS.md).

### 2. Projects' Dependabot leaves template-owned workflows to the templates

The stack slot `.github/dependabot.yml.jinja` adds to its `github-actions` entry:

```yaml
    # Template-owned workflows move with the template (template-python decision 0013): a bump here
    # would be a project edit on a template-owned file, and the next update a conflict.
    exclude-paths:
      - ".github/workflows/base-*.yml"
      - ".github/workflows/pr-title.yml"
      - ".github/workflows/template-update.yml"
      - ".github/workflows/python-*.yml"
      - ".github/workflows/stack-ci.yml"
[% if container_image %]
      - ".github/workflows/container-*.yml"
[% endif %]
```

A project's own workflows and composite actions are still bumped weekly. GitHub's options reference
marks `exclude-paths` "Version updates only" with an icon, but has no sentence saying security updates
ignore it, and the security-updates page does not mention it. So it is documented as version-updates-only
(by the icon, not in prose), a strong hint rather than a known fact. If it holds, Dependabot security
updates still reach template-owned workflows at once, which answers 0002's reason for keeping them in
("excluding them delays security fixes"); the rare security bump then conflicts once, as every bump does
today. The support check below settles it.

Two conditions, both checked before this step is released:

- **Order.** Excluding base's files hands their pins wholly to template-base's Renovate, which has the
  same schedule fault. So the base-owned names (`base-*.yml`, `pr-title.yml`, `template-update.yml`) are
  added only once follow-up A has shipped; the python and container names can go first.
- **Support.** GitHub's options reference documents `exclude-paths` for each ecosystem without a
  per-ecosystem table, so two things are checked on one trial project before release. First, whether the
  `github-actions` ecosystem honours it: its Dependabot job log must skip the excluded files. Second,
  that a security update still opens for an excluded workflow, or that GitHub's docs say so in words (a
  sentence, not only the icon). If either check fails, or the second can show neither, this step waits
  or is dropped and the record says so; Decision 1 alone still shrinks the gap to a week.

A changed slot reaches every project by update: `feat:`, a minor release.

### 3. Caps: the narrowest limit, with a reason and an exit, checked

A **cap** is any version limit other than a lower bound on a dependency in `pyproject.toml`
(`[project] dependencies`, `[project.optional-dependencies]`, `[dependency-groups]`): `<`, `<=`, `!=`,
`~=`, or `==` on a PyPI requirement. A git-tag requirement (`@ git+…@vX.Y.Z`) is a pin, not a cap
(decisions 0002, 0003).

- **Narrowest form.** One broken release is excluded (`!=1.46.0`), not capped below (`<1.46`), so the
  fixed release lifts it by itself. `<` only when every later release is known to break.
- **A reason and an exit, on the line above, in one form:**

  ```toml
  # cap: opentelemetry-api 1.46.0 makes FastAPI requests raise TypeError from get_logger.
  # lift when: opentelemetry-api 1.46.0 is yanked on PyPI, or review on 2027-06-01. since: 2026-12-04
  "opentelemetry-api!=1.46.0",
  ```

  `lift when:` names something that will happen and that a reader can check in a minute (a release
  yanked, a requirement in a package's metadata, an issue closed), or a review date, which always
  arrives. Not "when it works", and not a condition that may never come true.
- **One place.** A cap needed because of a template-owned dependency (fastapi, uvicorn, interpose,
  typer, pyyaml) goes in this template, with a patch release. A project may add the same line as a
  stopgap; when the template's release arrives, the update PR removes the project's copy (the check below
  fails until it does).
- **The check.** `scripts/check-caps.py` (template-owned: template-python, standard library, `tomllib`
  plus a line scan for the comments), run by `checks.d/20-python.sh`, so in base-ci's `checks` job and
  pre-commit. It fails on a cap without a `# cap:` line and a `# lift when:` line directly above it, and on
  a package named twice in one list. Its message gives the form above, which is where the convention is
  written down (not `stack.md`, for the budget). On a pass it adds nothing to `20-python OK`.
  `python3 scripts/check-caps.py --list` prints each cap with its lift condition and date, so "what is
  held back, and until when" is one command, for a person or the watcher's sweep.
- **This template's cap now:** `"opentelemetry-api!=1.46.0"` with the comment above.
  `test_opentelemetry_cap` asserts no service locks 1.46.0 (not `< 1.46`) and that the comment is there,
  with its yank-or-review-date exit.
  A `fix:` patch release, separate from the check so it can ship first.

### Build order (each its own PR, after approval)

1. template-python and template-container: `renovate.json` `schedule` (`ci:`). Then one manual
   `Pin bumps` run in each. The same change updates the cron comment in this repository's
   `.github/workflows/pin-bumps.yml` (`# Sunday, inside the preset's "before 4am on sunday"`), which goes
   stale under `at any time`. Check: the first `template-pins` PR after the manual run must move every
   `uv` line in `includes/docker/builder.Dockerfile.jinja` to one version (the 2026-12-06 log shows a
   collision there between 0.13.13 and 0.13.12).
2. template-python: the opentelemetry-api cap becomes `!=1.46.0`, with its test (`fix:`, patch).
3. template-python: `check-caps.py` (with `--list`), its drop-in line, tests for every rule above
   (`feat:`, minor).
4. template-python: `exclude-paths` for the python and container names, after the support check
   (`feat:`, minor; may ride with 3).
5. After follow-up A ships: the base-owned names in `exclude-paths` (`feat:`), and the two `schedule`
   lines come out of `renovate.json` (`ci:`).

### Follow-ups outside this record

- **A, template-base (an issue there, filed by the planner):** the preset's `schedule` becomes
  `["at any time"]` (or is removed), with a test that the called workflow's cron is the only schedule.
  This fixes base's own pins (base-ci.yml and template-update.yml are also on setup-uv v10.3.3) and the
  four other overlays. Its 0002 gains a note pointing here for open question 4.
- **B, the projects:** qbt-rules and trackie delete their hand-added
  `opentelemetry-api<1.46` lines (trackie has two) and take the template's line by update; until then,
  their template-update PRs fail step 3's check, which is the point.

## Alternatives considered

- **Fix only base's preset.** The right place (follow-up A), but outside what is cleared now, and every
  week waiting is another round of project drift. The overlay lines are two, and come out after A.
- **Move the cron earlier or later.** GitHub's delay was 6½ to 9½ hours here and is not promised;
  any window narrower than the day stays a race. *Rejected.*
- **Hand-bump setup-uv in the templates now.** AGENTS.md: Renovate bumps pins. A manual run after step 1
  does it within the hour, through the same review. *Rejected.*
- **Dependabot `ignore` by dependency name in projects.** Stops bumps in project-owned workflows too.
  *Rejected* for `exclude-paths`.
- **Keep projects' Dependabot on template-owned workflows (0002's stance).** Every project merging its
  Dependabot PR on a different day from the template's release conflicts; the two projects checked both
  would. *Rejected*, provided the support check in Decision 2 shows security updates are unaffected.
- **Drop the opentelemetry-api cap entirely.** A lock made on 2026-12-03 or 2026-12-04 may hold 1.46.0,
  and `uv lock` keeps a locked version unless asked to move it; `!=1.46.0` moves it. *Rejected.*
- **Caps in `[tool.uv] constraint-dependencies`.** Keeps a transitive package out of `dependencies`, but
  only uv's lock sees it: a `cli` installed with `pipx` or `uv tool install` from the package would not.
  *Rejected.*
- **A scheduled job that tries each cap lifted and reports.** Real automation, but a render, a lock and a
  test run per cap per week for, today, one cap. *Rejected for now*; revisit if caps reach five.

## Consequences

- Template pins move weekly as 0002 intended, starting with the backlog (setup-uv v10.4.2, uv 0.13.13 and
  the rest Renovate already computes).
- Projects stop drifting on template-owned workflows; one last conflict per file where a project is
  already ahead, resolved in that update's PR.
- A cap without a reason and an exit, or a duplicate, fails `checks` in the project. Existing projects
  meet it on the update that brings step 3: qbt-rules and trackie are known (follow-up B); others are
  found by their red update PR, which names the line and the form.
- Releases: step 2 a patch, steps 3 and 4 a minor, step 1 none.
- Context budget: unchanged; `stack.md` is not touched.
- Rollback: revert the step's PR. Step 1 restores the old window (and the fault); step 4 restores
  Dependabot on template-owned workflows; step 3's check can be reverted alone.
- `TODO.md` gets "Decided against" lines for the cron move, Dependabot `ignore`,
  `constraint-dependencies` and the scheduled cap job, when this is approved.

## Open questions

1. **Exclude template-owned workflows from projects' Dependabot now (Decision 2), rather than after 0002's
   month of weekly bumps?** Recommendation: yes. The month never ran because of the schedule fault, the
   conflicts are here now, and `exclude-paths` is documented as version-updates-only, which was 0002's
   reason to wait, once the support check in Decision 2 confirms it on a trial project. The base-owned
   names still wait for follow-up A.
2. **Should a cap without its comment fail `checks`, or warn first?** Recommendation: fail. There is one
   known cap in the template and two known copies in projects, all fixed by this work; a warning is read by
   no one. Base's 0009 warned first because it touched every job in every project; this touches one list.
3. **Override the schedule in the two overlays while base is untouched, or wait for follow-up A?**
   Recommendation: override now. Two lines, revertible, and they stop the drift this week in the two
   repositories that matter most for Python services.
