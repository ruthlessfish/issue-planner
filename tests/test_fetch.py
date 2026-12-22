import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from _load import ROOT, load

config = load("lib/config.py")
fm = load("lib/frontmatter.py")
fetch = load("01-fetch/fetch.py")

FAKE_GH = str(ROOT / "tests/fake_gh/gh")
FIXTURES = ROOT / "tests/fixtures/gh"


class FetchTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.log = self.root / "gh.log"
        os.environ["FAKE_GH_LOG"] = str(self.log)
        os.environ["FAKE_GH_FIXTURES"] = str(FIXTURES)

    def cfg(self, milestone="v0.9-alpha", labels="[]"):
        p = self.root / "config.md"
        p.write_text(f"---\nrepo: acme/widgets\nmilestone: {milestone}\nlabels: {labels}\n"
                     "state: open\noutput_dir: runs\n---\n")
        return config.load_config(p, repo_root=self.root)

    def calls(self):
        return [json.loads(line) for line in self.log.read_text().splitlines()]

    def test_resolves_milestone_title_to_number(self):
        fetch.fetch(self.cfg(), gh=FAKE_GH)
        paths = [c[-1] for c in self.calls()]
        self.assertTrue(any("milestone=2" in p for p in paths), paths)

    def test_unknown_milestone_lists_titles(self):
        with self.assertRaises(SystemExit) as cm:
            fetch.fetch(self.cfg(milestone="v9"), gh=FAKE_GH)
        self.assertIn("v1.0-beta", str(cm.exception.code))
        self.assertIn("v0.9-alpha", str(cm.exception.code))

    def test_skips_pull_requests(self):
        cfg = self.cfg()
        self.assertEqual(fetch.fetch(cfg, gh=FAKE_GH), [88, 89])
        self.assertFalse((cfg.issues_dir / "95.md").exists())

    def test_labels_joined_with_commas_in_query(self):
        cfg = self.cfg(milestone="", labels='["good first issue", shipping]')
        self.assertEqual(fetch.fetch(cfg, gh=FAKE_GH), [88, 89])
        paths = [c[-1] for c in self.calls()]
        self.assertTrue(any("labels=good%20first%20issue,shipping" in p for p in paths), paths)
        self.assertFalse(any("milestones" in p for p in paths))

    def test_writes_issue_file_with_frontmatter_and_comments(self):
        cfg = self.cfg()
        fetch.fetch(cfg, gh=FAKE_GH)
        meta, body = fm.parse((cfg.issues_dir / "88.md").read_text())
        self.assertEqual(meta, {"number": 88, "title": "Fix: label prices", "state": "open",
                                "labels": ["shipping"], "milestone": "v0.9-alpha",
                                "url": "https://github.com/acme/widgets/issues/88"})
        self.assertTrue(body.startswith("# Fix: label prices\n"))
        self.assertIn("Label prices look wrong.", body)
        self.assertIn("## Comments", body)
        self.assertIn("### shane · 2026-12-01T10:00:00Z\n\nFirst comment", body)

    def test_all_paginated_comments_written(self):
        cfg = self.cfg()
        fetch.fetch(cfg, gh=FAKE_GH)
        self.assertIn("Second page comment", (cfg.issues_dir / "88.md").read_text())

    def test_issue_without_body_or_comments(self):
        cfg = self.cfg()
        fetch.fetch(cfg, gh=FAKE_GH)
        body = fm.parse((cfg.issues_dir / "89.md").read_text())[1]
        self.assertIn("_No description._", body)
        self.assertIn("_No comments._", body)

    def test_never_calls_graphql_or_issue_list(self):
        fetch.fetch(self.cfg(), gh=FAKE_GH)
        for call in self.calls():
            self.assertEqual(call[0], "api")
            self.assertNotIn("graphql", " ".join(call))

    def test_main_reports_stale_plans(self):
        cfg = self.cfg()
        cfg.plans_dir.mkdir(parents=True)
        (cfg.plans_dir / "70.md").write_text("old plan")
        buf = io.StringIO()
        with redirect_stdout(buf):
            fetch.main(["fetch.py", "--config", str(self.root / "config.md")],
                       gh=FAKE_GH, repo_root=self.root)
        out = buf.getvalue()
        self.assertIn("2 issues", out)
        self.assertIn("stale plans (no matching issue): 70", out)

    def test_issue_files_no_longer_in_the_batch_are_moved_aside(self):
        cfg = self.cfg()
        cfg.issues_dir.mkdir(parents=True)
        (cfg.issues_dir / "70.md").write_text("closed since")
        fetch.fetch(cfg, gh=FAKE_GH)
        self.assertFalse((cfg.issues_dir / "70.md").exists())
        self.assertEqual((cfg.issues_dir / "removed" / "70.md").read_text(), "closed since")
        self.assertEqual(sorted(p.name for p in cfg.issues_dir.glob("*.md")), ["88.md", "89.md"])

if __name__ == "__main__":
    unittest.main()
