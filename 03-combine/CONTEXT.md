# Stage 03: combine into one implementation plan

The reader is a Claude Code agent (or a person directing one) who will work through the whole batch. They should be able to start at phase 1 and go, opening each issue's plan for the detail.

## Inputs

- `<run>/plans/*.md` (stage 02), all passing `python3 02-plan/lint_plan.py check`.
- `python3 03-combine/index.py`: JSON with
  - `groups`: domain → issues whose main domain it is; `cross`: domain → issues that also touch it;
  - `collisions`: file → issues that all change it;
  - `order`: phases, each a list of issues that can be done together (dependencies respected, no two issues in a phase share a file);
  - `cycles`, `external` (dependencies outside this batch), `manual`, `stale`, `unplanned`;
  - `plans`: issue → title, domains, kind, size, phase.

## Process

1. Run `lint_plan.py check`. If it fails, stop and send the user back to stage 02.
2. Run `index.py`. If `unplanned` is not empty, stop: those issues need stage 02 first. If `stale` is not empty, mention them; they're left out.
3. Read every plan in full.
4. Write `<run>/implementation-plan.md`:
   - **Title and scope**: the repo, milestone or labels, date, issue count.
   - **Summary table**: issue (linked to its plan file), title, main domain, kind, size, phase.
   - **Phases**, in `order`. For each phase: the issues, and why they're grouped (no blocking dependencies left, no shared files).
   - **One section per domain group**, largest first. Merge the group's steps into one ordered list: where plans change the same file or function, write the change once and cite every issue it serves (`#88, #93`); where they conflict, say how to reconcile them. List `cross` issues at the end of the section as "also touches this domain".
   - **Collisions**: each shared file, the issues, and the order the merged steps change it in.
   - **Manual tasks**: what a person must do, and which issues wait on each.
   - **Open questions**: every `cycles` entry (how to break it), every `external` dependency, and the questions from the plans' risks sections, de-duplicated.
5. Link plans by relative path (`plans/88.md`); never paste a whole plan.
6. Report the phase count, the largest domain group, and the number of open questions.

Don't change the per-issue plans here. If merging shows a plan is wrong, say so under Open questions and suggest `run 02 --force <n>`.

## Outputs

- `<run>/implementation-plan.md`
