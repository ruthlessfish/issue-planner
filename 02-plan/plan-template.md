---
issue: 0
title: "Issue title, quoted"
domains: [main-domain, other-domain]
files: [path/to/existing/file.ext, path/to/new/file.ext (new)]
depends_on: []
kind: code
size: M
---

# #0: Issue title

## Goal

One or two sentences: what is true when this is done, in the issue's own terms.

## What I found

How the relevant code works today, with paths (and the function or class). What the issue gets right, and anything it gets wrong or leaves out. Cite the domain map cards you opened.

## Steps

- [ ] 1. `path/to/file.ext`: the change, naming the function or class and the exact behavior.
- [ ] 2. `path/to/test_file.ext`: the failing test to write first, and what it asserts.
- [ ] 3. ...

## Tests

The tests that prove it, by file and name, and the command that runs them.

## Done when

- Observable checks a reviewer can run or see.

## Risks and open questions

- What could break elsewhere (from the domain map's "if you change this").
- Questions only the issue's author can answer. If there are none, say "None."
