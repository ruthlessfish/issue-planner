import tempfile
import unittest
from pathlib import Path

from _load import load

config = load("lib/config.py")
lint_plan = load("02-plan/lint_plan.py")

VALID = """---
issue: 12
title: "Fix: the thing"
domains: [checkout]
files: [src/cart.php, src/new_thing.php (new)]
depends_on: []
kind: code
size: M
---
## Goal
"""


class LintPlanTest(unittest.TestCase):
    def setUp(self):
        # resolve(): on macOS the temp dir is under /var, a symlink to /private/var
        self.root = Path(tempfile.mkdtemp()).resolve()
        (self.root / "src").mkdir()
        (self.root / "src/cart.php").write_text("<?php")
        self.plans = self.root / "plans"
        self.plans.mkdir()

    def plan(self, text, name="12.md"):
        p = self.plans / name
        p.write_text(text)
        return p

    def errors(self, text, name="12.md"):
        return lint_plan.lint(self.plan(text, name), self.root)

    def test_valid_plan_passes(self):
        self.assertEqual(self.errors(VALID), [])

    def test_missing_key_reported(self):
        for key in ("issue", "title", "domains", "files", "depends_on", "kind", "size"):
            text = "\n".join(l for l in VALID.splitlines() if not l.startswith(key + ":")) + "\n"
            with self.subTest(key=key):
                self.assertIn(f"missing key: {key}", self.errors(text))

    def test_kind_must_be_code_or_manual(self):
        self.assertIn("kind must be code or manual, got 'chore'",
                      self.errors(VALID.replace("kind: code", "kind: chore")))

    def test_size_must_be_S_M_L(self):
        self.assertIn("size must be S, M or L, got 'XL'",
                      self.errors(VALID.replace("size: M", "size: XL")))

    def test_domains_must_be_non_empty(self):
        self.assertIn("domains must list at least one domain",
                      self.errors(VALID.replace("domains: [checkout]", "domains: []")))

    def test_code_plan_needs_files(self):
        text = VALID.replace("files: [src/cart.php, src/new_thing.php (new)]", "files: []")
        self.assertIn("a code plan must list files", self.errors(text))

    def test_file_must_exist_or_be_marked_new(self):
        text = VALID.replace("src/cart.php,", "src/gone.php,")
        self.assertIn("file not found (mark new files ' (new)'): src/gone.php", self.errors(text))

    def test_manual_plan_may_have_no_files(self):
        text = VALID.replace("kind: code", "kind: manual").replace(
            "files: [src/cart.php, src/new_thing.php (new)]", "files: []")
        self.assertEqual(self.errors(text), [])

    def test_depends_on_must_be_issue_numbers(self):
        self.assertIn("depends_on must list issue numbers, got 'soon'",
                      self.errors(VALID.replace("depends_on: []", "depends_on: [soon]")))

    def test_issue_matches_filename(self):
        self.assertIn("issue 12 does not match file name 13.md", self.errors(VALID, name="13.md"))

    def test_no_front_matter(self):
        self.assertEqual(self.errors("## Goal\n"), ["no front matter"])

    def test_unplanned_lists_issue_files_without_plans(self):
        cfg_path = self.root / "config.md"
        cfg_path.write_text("---\nrepo: a/b\nlabels: [x]\noutput_dir: runs\n---\n")
        cfg = config.load_config(cfg_path, repo_root=self.root)
        cfg.issues_dir.mkdir(parents=True)
        cfg.plans_dir.mkdir(parents=True)
        for n in (3, 10, 2):
            (cfg.issues_dir / f"{n}.md").write_text("x")
        (cfg.plans_dir / "10.md").write_text("x")
        self.assertEqual(lint_plan.unplanned(cfg), [2, 3])

    def test_files_must_be_a_list(self):
        self.assertIn("files must be a list like [path/a, path/b]",
                      self.errors(VALID.replace("files: [src/cart.php, src/new_thing.php (new)]", "files: src/cart.php")))

    def test_depends_on_must_be_a_list(self):
        self.assertIn("depends_on must be a list like [3, 4]",
                      self.errors(VALID.replace("depends_on: []", "depends_on: 3")))

    def test_check_paths_resolve_from_the_repo_root(self):
        p = self.plan(VALID)
        rel = p.relative_to(self.root)
        self.assertEqual(lint_plan.resolve(str(rel), self.root, cwd=self.root / "src"), p)
        self.assertEqual(lint_plan.resolve(str(p), self.root, cwd=self.root / "src"), p)

if __name__ == "__main__":
    unittest.main()
