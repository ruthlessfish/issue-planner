import json
import tempfile
import unittest
from pathlib import Path

from _load import load

config = load("lib/config.py")
index = load("03-combine/index.py")


def plan(n, domains=("d",), files=(), deps=(), kind="code"):
    return {"issue": n, "title": f"T{n}", "domains": list(domains), "files": list(files),
            "depends_on": list(deps), "kind": kind, "size": "S"}


def phase_of(idx, n):
    return next(i for i, ph in enumerate(idx["order"]) if n in ph)


class IndexTest(unittest.TestCase):
    def test_groups_by_first_domain_and_cross_lists(self):
        idx = index.build_index([plan(1, ["ship", "orders"]), plan(2, ["orders"])])
        self.assertEqual(idx["groups"], {"ship": [1], "orders": [2]})
        self.assertEqual(idx["cross"], {"orders": [1]})

    def test_collision_when_two_plans_share_file(self):
        idx = index.build_index([plan(1, files=["a.php"]), plan(2, files=["a.php", "b.php"]),
                                 plan(3, files=["b.php (new)"])])
        self.assertEqual(idx["collisions"], {"a.php": [1, 2], "b.php": [2, 3]})

    def test_phases_respect_depends_on(self):
        idx = index.build_index([plan(1, deps=[2]), plan(2), plan(3, deps=[1])])
        self.assertLess(phase_of(idx, 2), phase_of(idx, 1))
        self.assertLess(phase_of(idx, 1), phase_of(idx, 3))

    def test_independent_plans_share_a_phase(self):
        idx = index.build_index([plan(1, files=["a"]), plan(2, files=["b"])])
        self.assertEqual(idx["order"], [[1, 2]])

    def test_colliding_issues_not_in_same_phase(self):
        idx = index.build_index([plan(1, files=["a"]), plan(2, files=["a"]), plan(3, files=["b"])])
        self.assertEqual(idx["order"], [[1, 3], [2]])

    def test_cycle_reported_and_members_still_ordered(self):
        idx = index.build_index([plan(1, deps=[2]), plan(2, deps=[1]), plan(3, deps=[2]), plan(4)])
        self.assertEqual(idx["cycles"], [[1, 2]])
        flat = [n for ph in idx["order"] for n in ph]
        self.assertEqual(sorted(flat), [1, 2, 3, 4])
        self.assertLess(phase_of(idx, 2), phase_of(idx, 3))

    def test_cycle_waiting_on_another_cycle(self):
        idx = index.build_index([plan(1, deps=[2, 3]), plan(2, deps=[1]), plan(3, deps=[4]), plan(4, deps=[3])])
        self.assertEqual(idx["cycles"], [[1, 2], [3, 4]])
        self.assertEqual(sorted(n for ph in idx["order"] for n in ph), [1, 2, 3, 4])
        self.assertLess(phase_of(idx, 4), phase_of(idx, 1))

    def test_self_dependency_is_a_cycle(self):
        idx = index.build_index([plan(1, deps=[1])])
        self.assertEqual(idx["cycles"], [[1]])
        self.assertEqual(idx["order"], [[1]])

    def test_external_dependency_listed(self):
        idx = index.build_index([plan(1, deps=[50, 2]), plan(2)])
        self.assertEqual(idx["external"], {"1": [50]})
        self.assertEqual(idx["order"], [[2], [1]])

    def test_manual_plans_listed(self):
        idx = index.build_index([plan(1, kind="manual"), plan(2)])
        self.assertEqual(idx["manual"], [1])

    def test_main_skips_stale_plans_and_reports_unplanned(self):
        root = Path(tempfile.mkdtemp())
        (root / "config.md").write_text("---\nrepo: a/b\nlabels: [x]\noutput_dir: runs\n---\n")
        cfg = config.load_config(root / "config.md", repo_root=root)
        cfg.issues_dir.mkdir(parents=True)
        cfg.plans_dir.mkdir(parents=True)
        for n in (1, 2):
            (cfg.issues_dir / f"{n}.md").write_text("x")
        (cfg.plans_dir / "1.md").write_text("---\nissue: 1\ntitle: T1\ndomains: [d]\nfiles: []\n"
                                            "depends_on: []\nkind: manual\nsize: S\n---\n")
        (cfg.plans_dir / "9.md").write_text("---\nissue: 9\n---\n")
        out = index.index_run(cfg)
        self.assertEqual(out["stale"], [9])
        self.assertEqual(out["unplanned"], [2])
        self.assertEqual(out["order"], [[1]])
        self.assertEqual(out["plans"]["1"]["phase"], 1)
        json.dumps(out)


if __name__ == "__main__":
    unittest.main()
