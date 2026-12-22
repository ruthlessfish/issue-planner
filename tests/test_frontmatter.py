import unittest

from _load import load

fm = load("lib/frontmatter.py")


class FrontmatterTest(unittest.TestCase):
    def test_roundtrip(self):
        meta = {"issue": 88, "title": "Fix: labels", "domains": ["shipping", "orders"], "files": []}
        body = "# Hello\n\nBody text.\n"
        self.assertEqual(fm.parse(fm.dump(meta, body)), (meta, body))

    def test_inline_list_and_int(self):
        meta, body = fm.parse("---\nissue: 12\ndepends_on: [3, 4]\ndomains: [a, b c]\nfiles: []\n---\nx\n")
        self.assertEqual(meta["issue"], 12)
        self.assertEqual(meta["depends_on"], [3, 4])
        self.assertEqual(meta["domains"], ["a", "b c"])
        self.assertEqual(meta["files"], [])
        self.assertEqual(body, "x\n")

    def test_colon_in_quoted_title(self):
        meta, _ = fm.parse('---\ntitle: "Fix: the thing, now"\n---\n')
        self.assertEqual(meta["title"], "Fix: the thing, now")

    def test_missing_frontmatter_returns_empty_meta(self):
        self.assertEqual(fm.parse("just text\n"), ({}, "just text\n"))

    def test_empty_value_is_empty_string(self):
        meta, _ = fm.parse("---\nrun_name:\n---\n")
        self.assertEqual(meta["run_name"], "")


if __name__ == "__main__":
    unittest.main()
