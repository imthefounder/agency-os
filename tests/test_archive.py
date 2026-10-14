"""Archiving: how something leaves the lists without leaving the disk.

The workplace has no delete, deliberately - the rule everywhere else is that a
save is an append with a tidy name. Archiving is what takes its place: the item
leaves the lists, and leaves the workspace that ships, but it stays on disk and
stays readable. These tests hold that line, including for the paths that try to
leave the workspace entirely.
"""
from __future__ import annotations

import json
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from tests.support import AgencyTestCase
from kernel.config import Config
from kernel.server import Runner, make_handler


class TestArchive(AgencyTestCase):
    def setUp(self):
        super().setUp()
        web = self.root / "web"
        if not web.exists():
            web = self.root
        self.runner = Runner(Config(self.root))
        handler = make_handler(Config(self.root), self.runner, web)
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self._stop)

    def _stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()

    def post(self, path, payload):
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request("http://127.0.0.1:%d%s" % (self.port, path),
                                     data=data,
                                     headers={"content-type": "application/json"},
                                     method="POST")
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read().decode("utf-8"))

    def page(self, rel, text="# note\n"):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    # --- the behaviour -------------------------------------------------

    def test_a_page_leaves_the_list_and_stays_on_disk(self):
        src = self.page("vault/notes/throwaway.md", "# keep me\n")
        status, out = self.post("/api/archive",
                                {"kind": "page", "path": "vault/notes/throwaway.md"})
        self.assertEqual(status, 200)
        self.assertTrue(out["ok"])
        self.assertEqual(out["moved_to"], "archive/pages/throwaway.md")
        self.assertFalse(src.exists(), "it should have left the vault")
        landed = self.root / "archive/pages/throwaway.md"
        self.assertTrue(landed.exists(), "and it must still exist")
        self.assertIn("keep me", landed.read_text(encoding="utf-8"),
                      "the writing is preserved, not just the filename")

    def test_it_says_so_rather_than_pretending_to_delete(self):
        self.page("vault/notes/x.md")
        _, out = self.post("/api/archive", {"kind": "page", "path": "vault/notes/x.md"})
        self.assertIn("Nothing was deleted", out["note"])

    def test_a_run_leaves_the_history_and_keeps_its_transcript(self):
        run = self.root / "journal" / "runs" / "20260101-000000-a-goal"
        run.mkdir(parents=True)
        (run / "run.json").write_text('{"ok": true}', encoding="utf-8")
        status, out = self.post("/api/archive",
                                {"kind": "run", "id": "20260101-000000-a-goal"})
        self.assertEqual(status, 200)
        self.assertEqual(out["moved_to"], "archive/runs/20260101-000000-a-goal")
        self.assertFalse(run.exists(), "it should have left the history")
        self.assertTrue((self.root / out["moved_to"] / "run.json").exists())

    def test_a_name_clash_keeps_both_rather_than_choosing(self):
        self.page("vault/notes/dup.md", "# first\n")
        self.post("/api/archive", {"kind": "page", "path": "vault/notes/dup.md"})
        self.page("vault/notes/dup.md", "# second\n")
        status, out = self.post("/api/archive",
                                {"kind": "page", "path": "vault/notes/dup.md"})
        self.assertEqual(status, 200)
        self.assertNotEqual(out["moved_to"], "archive/pages/dup.md",
                            "the second one must not overwrite the first")
        self.assertIn("first", (self.root / "archive/pages/dup.md").read_text(encoding="utf-8"))
        self.assertIn("second", (self.root / out["moved_to"]).read_text(encoding="utf-8"))

    # --- the guards ----------------------------------------------------

    def test_a_page_outside_the_writing_folders_is_refused(self):
        outside = self.page("journal/sneaky.md")
        status, out = self.post("/api/archive", {"kind": "page", "path": "journal/sneaky.md"})
        self.assertEqual(status, 400)
        self.assertTrue(out["error"])
        self.assertTrue(outside.exists(), "a refused archive must not move anything")

    def test_a_path_that_escapes_the_workspace_is_refused(self):
        status, out = self.post("/api/archive",
                                {"kind": "page", "path": "../../etc/passwd.md"})
        self.assertEqual(status, 400)
        self.assertTrue(out["error"])

    def test_a_run_id_cannot_be_a_path(self):
        status, out = self.post("/api/archive", {"kind": "run", "id": "../../vault"})
        self.assertEqual(status, 400)
        self.assertTrue(out["error"])

    def test_an_unknown_kind_is_refused(self):
        self.page("vault/notes/x.md")
        status, out = self.post("/api/archive",
                                {"kind": "everything", "path": "vault/notes/x.md"})
        self.assertEqual(status, 400)

    def test_archiving_something_that_is_not_there_is_a_404(self):
        status, out = self.post("/api/archive",
                                {"kind": "page", "path": "vault/notes/never.md"})
        self.assertEqual(status, 404)
        self.assertTrue(out["error"])


if __name__ == "__main__":
    unittest.main()
