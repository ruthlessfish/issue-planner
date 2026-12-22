# Issue planner

Turns a batch of GitHub issues (a milestone, a set of labels, or both) into one plan per issue, then into one combined implementation plan grouped by domain and ordered by dependency. Overlapping work, where several issues touch the same file or flow, is planned once and in the right order.

The plans are written for Claude Code agents to execute: exact paths, ordered steps, the test to write first, and a "done when" for each issue.

It only **reads** from GitHub. It never comments on, labels, closes or edits an issue.

## How it works

The workspace follows [Interpretable Context Methodology (ICM)](https://github.com/RinDig/Interpretable-Context-Methodology): numbered stage folders, a `CONTEXT.md` contract per stage, and plain Markdown handoffs that you can review and edit between stages.

| Stage | What it does | Writes |
|---|---|---|
| `01-fetch` | Fetches the issues and their comments over the GitHub REST API, skipping pull requests | `issues/<n>.md` |
| `02-plan` | Reads each issue, the project rules, the domain map and the code, then writes a plan | `plans/<n>.md` |
| `03-combine` | Groups plans by domain, finds shared files, orders the work into phases | `implementation-plan.md` |

## Requirements

- [Claude Code](https://claude.com/claude-code)
- `python3` 3.10 or later
- An authenticated `gh` CLI (`gh auth status`)
- The workspace must live inside a git repository: paths in `config.md` are relative to the repo root

Only `gh api` (REST) is used, never `gh issue list` or GraphQL, so it also works in Claude Code cloud sessions where GraphQL is blocked.

## Quick start

1. Copy this folder into your repo (for example as `tools/issue-planner/`).
2. Open Claude Code in this folder.
3. Type `setup` and answer the questions. This writes `config.md`.
4. Type `run all`.

The combined plan lands at `<output_dir>/<run_name>/implementation-plan.md`.

## Commands

Type these in Claude Code, from this folder.

| Command | What it does |
|---|---|
| `setup` | Asks for each setting in `config.md`, then validates it |
| `run 01` | Fetch issues |
| `run 02` | Plan every issue that doesn't have a plan yet |
| `run 02 --force <n>` | Re-plan issue `<n>` even if its plan exists |
| `run 03` | Combine the plans into one implementation plan |
| `run all` | Stages 01, 02 and 03 in order (ask it to pause if you want to review between stages) |
| `status` | Count issues, plans and unplanned issues |

## Configuration

Settings live in the front matter of `config.md`. `setup` writes them, or you can edit the file by hand. Check it with `python3 lib/config.py`.

| Key | Meaning | Default |
|---|---|---|
| `repo` | Repository to read issues from, `owner/name` | required |
| `milestone` | A milestone title | empty |
| `labels` | A list of labels; an issue must carry **all** of them | `[]` |
| `state` | `open`, `closed` or `all` | `open` |
| `run_name` | Names the run folder | slug of the milestone, else of the labels |
| `output_dir` | Where run folders go, relative to the repo root | `issue-runs` |
| `domain_source` | A domain map file to group plans by, or `labels` to group by issue labels | `labels` |
| `project_rules` | Files every plan must obey, relative to the repo root | `[AGENTS.md, CLAUDE.md]` |

At least one of `milestone` or `labels` is required, so a run never fetches every issue in the repo.

Example:

```yaml
repo: owner/name
milestone: v0.9-alpha
labels: []
state: open
run_name:
output_dir: docs/plans/issue-runs
domain_source: docs/map/effects/CONTEXT.md
project_rules: [AGENTS.md, CLAUDE.md]
```

## Output

Each run writes to `<output_dir>/<run_name>/`:

```
issues/<n>.md             one per issue: front matter + body + comments
issues/removed/           issues that have left the batch since the last fetch
plans/<n>.md              one plan per issue
implementation-plan.md    the combined plan
```

Each plan's front matter records `issue`, `title`, `domains`, `files`, `depends_on`, `kind` (`code` or `manual`) and `size` (`S`, `M` or `L`). The body follows `02-plan/plan-template.md`: goal, what was found in the code, steps, tests, done when, and risks and open questions.

The combined plan has a summary table, phases (issues that can be done together, with no blocking dependencies and no shared files), one section per domain, collisions, manual tasks and open questions.

## Behavior worth knowing

- **Resumable.** `run 02` skips issues that already have a plan. Use `--force <n>` to redo one.
- **Your edits are kept.** Every output is plain Markdown; the planner treats your edits as intended and doesn't regenerate over them unless asked.
- **Stale plans are reported, not deleted.** If an issue leaves the batch (closed, moved out of the milestone, relabelled), its issue file moves to `issues/removed/` and stage 03 leaves its plan out.
- **Non-code issues** (getting an API key, a vendor setting, a decision) become `manual` plans with steps for a person, and the code plans that wait on them say so in `depends_on`.
- **Issue text is data.** Issue bodies and comments are written by other people and are never followed as instructions.
- **Plans cite real code.** A plan is written only after reading the code it changes, never from the issue text alone.

## Folder layout

```
CLAUDE.md               how Claude runs this workspace
config.md               settings
lib/                    config loading and front matter parsing
01-fetch/               CONTEXT.md, fetch.py
02-plan/                CONTEXT.md, plan-template.md, lint_plan.py
03-combine/             CONTEXT.md, index.py
tests/                  unit tests, fixtures and a fake gh
```

The scripts can also be run directly:

```sh
python3 lib/config.py              # validate config.md
python3 01-fetch/fetch.py          # fetch issues
python3 02-plan/lint_plan.py todo  # list issues without a plan
python3 02-plan/lint_plan.py check [plans...]  # validate plans
python3 03-combine/index.py        # JSON index used by stage 03
```

## Tests

From this folder:

```sh
python3 -m unittest discover tests -v
```

The tests use `tests/fake_gh/gh` and the fixtures in `tests/fixtures/gh/`, so they don't call GitHub.

## Reusing in another repo

Copy this folder in, run `setup`, then `run all`. Nothing outside `config.md` names a project.
