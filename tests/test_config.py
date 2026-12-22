import tempfile
import unittest
from pathlib import Path

from _load import load

config = load("lib/config.py")

BASE = """---
repo: acme/widgets
milestone: v0.9-alpha
labels: []
state: open
run_name:
output_dir: docs/plans/issue-runs
domain_source: labels
project_rules: [AGENTS.md]
---
"""


class ConfigTest(unittest.TestCase):
    def write(self, text):
        d = Path(tempfile.mkdtemp())
        p = d / "config.md"
        p.write_text(text)
        return p

    def test_requires_milestone_or_labels(self):
        p = self.write(BASE.replace("milestone: v0.9-alpha", "milestone:"))
        with self.assertRaises(config.ConfigError) as cm:
            config.load_config(p, repo_root=p.parent)
        self.assertIn("milestone or labels", str(cm.exception))

    def test_labels_alone_is_enough(self):
        p = self.write(BASE.replace("milestone: v0.9-alpha", "milestone:").replace("labels: []", "labels: [shipping]"))
        cfg = config.load_config(p, repo_root=p.parent)
        self.assertEqual(cfg.labels, ["shipping"])
        self.assertEqual(cfg.run_name, "shipping")

    def test_state_must_be_open_closed_all(self):
        p = self.write(BASE.replace("state: open", "state: maybe"))
        with self.assertRaises(config.ConfigError):
            config.load_config(p, repo_root=p.parent)

    def test_repo_must_be_owner_slash_name(self):
        p = self.write(BASE.replace("acme/widgets", "widgets"))
        with self.assertRaises(config.ConfigError):
            config.load_config(p, repo_root=p.parent)

    def test_run_name_defaults_to_slug_of_milestone(self):
        p = self.write(BASE)
        self.assertEqual(config.load_config(p, repo_root=p.parent).run_name, "v0-9-alpha")

    def test_run_dir_is_output_dir_slash_run_name(self):
        p = self.write(BASE)
        cfg = config.load_config(p, repo_root=p.parent)
        self.assertEqual(cfg.run_dir, p.parent / "docs/plans/issue-runs/v0-9-alpha")
        self.assertEqual(cfg.issues_dir, cfg.run_dir / "issues")
        self.assertEqual(cfg.plans_dir, cfg.run_dir / "plans")
        self.assertEqual(cfg.combined_path, cfg.run_dir / "implementation-plan.md")

    def test_cli_exits_1_with_message_on_bad_config(self):
        import subprocess, sys
        from _load import ROOT
        p = self.write(BASE.replace("state: open", "state: maybe"))
        out = subprocess.run([sys.executable, str(ROOT / "lib/config.py"), str(p)],
                             capture_output=True, text=True, cwd=p.parent)
        self.assertEqual(out.returncode, 1)
        self.assertIn("state must be one of", out.stderr)

    def test_blank_labels_do_not_count_as_a_scope(self):
        p = self.write(BASE.replace("milestone: v0.9-alpha", "milestone:").replace("labels: []", 'labels: ["", " "]'))
        with self.assertRaises(config.ConfigError) as cm:
            config.load_config(p, repo_root=p.parent)
        self.assertIn("milestone or labels", str(cm.exception))

    def test_run_name_that_slugs_to_nothing_is_an_error(self):
        p = self.write(BASE.replace("run_name:", "run_name: ***"))
        with self.assertRaises(config.ConfigError) as cm:
            config.load_config(p, repo_root=p.parent)
        self.assertIn("run_name", str(cm.exception))

if __name__ == "__main__":
    unittest.main()
