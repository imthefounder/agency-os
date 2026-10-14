"""The vault measures itself honestly, and analytics never edit a page."""
import os
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from kernel import vault  # noqa: E402


def write(root, rel, text):
    p = pathlib.Path(root) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8", newline="\n")
    return p


def md_files(root):
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        out.extend(os.path.join(dirpath, f) for f in filenames if f.endswith(".md"))
    return out


LONG = "word " * 60


class VaultTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    # --- measuring -------------------------------------------------------
    def test_empty_vault_reads_empty_not_healthy(self):
        (pathlib.Path(self.root) / "notes").mkdir()
        h = vault.analyse(self.root)
        self.assertEqual(h["pages"], 0)
        self.assertEqual(vault.verdict(h)[0], "empty")

    def test_counts_pages_and_types(self):
        write(self.root, "index.md", "---\ntype: map\n---\n[[alpha]]\n")
        write(self.root, "notes/alpha.md", "---\ntype: concept\n---\n" + LONG + "[[beta]]\n")
        write(self.root, "notes/beta.md", "---\ntype: concept\n---\n" + LONG + "[[alpha]]\n")
        h = vault.analyse(self.root)
        self.assertEqual(h["pages"], 3)
        self.assertEqual(h["types"], {"concept": 2, "map": 1})

    def test_broken_link_is_named(self):
        write(self.root, "index.md", "---\ntype: map\n---\n[[ghost]]\n")
        h = vault.analyse(self.root)
        self.assertEqual(h["broken"], [("index.md", "ghost")])
        self.assertEqual(vault.verdict(h)[0], "broken links")

    def test_orphan_and_rate(self):
        write(self.root, "index.md", "---\ntype: map\n---\n[[linked]]\n")
        write(self.root, "linked.md", "---\ntype: concept\n---\n" + LONG + "\n")
        write(self.root, "lonely.md", "---\ntype: concept\n---\n" + LONG + "\n")
        h = vault.analyse(self.root)
        self.assertEqual(h["orphans"], ["lonely.md"])
        self.assertEqual(h["orphan_rate"], round(100 / 3, 1))

    def test_index_and_log_are_never_orphans_or_stubs(self):
        write(self.root, "index.md", "---\ntype: map\n---\nhello\n")
        write(self.root, "log.md", "# log\n\nentries\n")
        h = vault.analyse(self.root)
        self.assertEqual(h["orphans"], [])
        self.assertEqual(h["stubs"], [])

    def test_stub_is_flagged(self):
        write(self.root, "index.md", "---\ntype: map\n---\n[[thin]]\n")
        write(self.root, "thin.md", "---\ntype: concept\n---\ntoo short\n")
        self.assertEqual(vault.analyse(self.root)["stubs"], ["thin.md"])

    def test_alias_resolves_as_link_target(self):
        write(self.root, "index.md", "---\ntype: map\n---\n[[alt name]]\n")
        write(self.root, "real.md", "---\ntype: concept\naliases: [alt name]\n---\n" + LONG + "\n")
        h = vault.analyse(self.root)
        self.assertEqual(h["broken"], [])
        self.assertEqual(h["orphans"], [])

    def test_heading_and_pipe_wikilinks_still_resolve(self):
        write(self.root, "index.md", "---\ntype: map\n---\n[[real#Section|the label]]\n")
        write(self.root, "real.md", "---\ntype: concept\n---\n" + LONG + "\n")
        self.assertEqual(vault.analyse(self.root)["broken"], [])

    def test_healthy_vault_reads_healthy(self):
        write(self.root, "index.md", "---\ntype: map\n---\n[[alpha]]\n[[beta]]\n")
        write(self.root, "alpha.md", "---\ntype: concept\n---\n" + LONG + "[[beta]]\n")
        write(self.root, "beta.md", "---\ntype: concept\n---\n" + LONG + "[[alpha]]\n")
        h = vault.analyse(self.root)
        self.assertEqual(vault.verdict(h)[0], "healthy")
        self.assertEqual(h["orphan_rate"], 0.0)

    def test_rising_orphan_rate_is_called_out(self):
        write(self.root, "index.md", "---\ntype: map\n---\n[[a]]\n")
        for name in ("a", "b", "c", "d"):
            write(self.root, name + ".md", "---\ntype: concept\n---\n" + LONG + "\n")
        h = vault.analyse(self.root)
        self.assertGreater(h["orphan_rate"], 40)
        self.assertEqual(vault.verdict(h)[0], "needs linking")

    # --- the safety property --------------------------------------------
    def test_analyse_and_report_never_write(self):
        write(self.root, "index.md", "---\ntype: map\n---\n[[real]]\n")
        write(self.root, "real.md", "---\ntype: concept\n---\n" + LONG + "\n")
        before = {p: pathlib.Path(p).read_bytes() for p in md_files(self.root)}
        vault.analyse(self.root)
        vault.report(self.root)
        after = {p: pathlib.Path(p).read_bytes() for p in md_files(self.root)}
        self.assertEqual(before, after)

    def test_append_log_touches_only_the_log(self):
        write(self.root, "index.md", "---\ntype: map\n---\nhello\n")
        vault.append_log(self.root, "did a thing")
        log = (pathlib.Path(self.root) / "log.md").read_text(encoding="utf-8")
        self.assertIn("did a thing", log)
        self.assertEqual(sorted(os.path.basename(p) for p in md_files(self.root)),
                         ["index.md", "log.md"])

    # --- the shipped vault ----------------------------------------------
    def test_the_workspace_vault_is_healthy(self):
        """The vault that ships must start at zero orphans, or the first thing it
        teaches the user is that orphans are normal."""
        real = ROOT / "vault"
        if not real.is_dir():
            self.skipTest("no shipped vault")
        h = vault.analyse(str(real))
        self.assertGreater(h["pages"], 0)
        self.assertEqual(h["broken"], [])
        self.assertEqual(h["orphan_rate"], 0.0)


if __name__ == "__main__":
    unittest.main()
