# Stage 02: plan each issue

The reader of each plan is a Claude Code agent that will execute it in this repo with no other context. Write for that reader: exact paths, exact functions, the test to write first.

## Inputs

- `<run>/issues/<n>.md`: one issue (stage 01).
- The `project_rules` files from `config.md` (repo-relative): their rules bind every step.
- `domain_source` from `config.md`: a map file that says what a change touches, or `labels`.
- `02-plan/plan-template.md`: the shape of every plan.

## Process

Read the `project_rules` files and the `domain_source` once. Then get the queue: `python3 02-plan/lint_plan.py todo`. Paths written `<run>/...` are relative to the repo root; `lint_plan.py check` accepts them as written. With `--force <n>`, put `<n>` in the queue even though its plan exists. Take the issues one at a time, in that order:

1. **Read the issue file**, comments included. Comments often change the scope.
2. **Find the code.** Use the domain source to pick the cards or docs to open, open them, then open the code they point at. Read until you can say how it works today. Never plan from the issue text alone.
3. **Choose `domains`.** With a map file, use the names it gives areas (the card or flow names), main one first. Reuse names earlier plans in this run already chose: `grep -h '^domains:' <run>/plans/*.md`. With `domain_source: labels`, use the issue's labels.
4. **Decide `kind`.** `manual` if the work is done outside the code (an account, a key, a vendor setting, a decision). Write its steps for a person, and say which code plans wait on it in their `depends_on`.
5. **Write `<run>/plans/<n>.md`** from the template. Steps:
   - follow the project rules (where code lives, how migrations are made, and so on);
   - put a failing test before each behavior change;
   - list every file you'll touch in `files`, marking new ones ` (new)`;
   - put another issue's number in `depends_on` only when this plan can't be done before that one.
   - `size`: S under an hour of agent work, M a few hours, L a day or more (consider splitting).
6. **Validate**: `python3 02-plan/lint_plan.py check <run>/plans/<n>.md`. Fix and re-run until it exits 0.
7. Report one line: issue, title, kind, size, domains.

If an issue is unclear, still write the plan: make the most reasonable reading, say which in **What I found**, and put the question in **Risks and open questions**.

Don't edit code, run migrations or touch GitHub in this stage. Plans only.

## Outputs

- `<run>/plans/<n>.md` per issue, all passing `lint_plan.py check`.
- At the end: `python3 02-plan/lint_plan.py check` over the whole run, and a summary table of the plans written.
