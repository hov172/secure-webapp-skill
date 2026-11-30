"""Self-heal of upstream renames in scripts/refresh.py. Run: python3 tests/test_refresh_heal.py"""
import json, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import refresh  # noqa: E402

BASE = "https://raw.githubusercontent.com/OWASP/wstg/master/"
OLD, NEW = "document/4-Old/12-API/00-Overview.md", "document/16-API/00-Overview.md"


class FindMoved(unittest.TestCase):
    def test_unique_basename_match(self):
        self.assertEqual(refresh.find_moved_path([NEW, "README.md"], OLD, {OLD}), NEW)

    def test_ambiguous_or_missing_returns_none(self):
        self.assertIsNone(refresh.find_moved_path([NEW, "x/00-Overview.md"], OLD, {OLD}))
        self.assertIsNone(refresh.find_moved_path(["README.md"], OLD, {OLD}))

    def test_already_tracked_path_is_not_a_candidate(self):
        self.assertIsNone(refresh.find_moved_path([NEW], OLD, {OLD, NEW}))


class HealEndToEnd(unittest.TestCase):
    def run_refresh(self, tree, tmp=None):
        if tmp is None:
            tmp = Path(tempfile.mkdtemp())
            (tmp / "scripts").mkdir()
            manifest = {"sources": {"wstg": {"base_url": BASE, "files": ["README.md", OLD]}}}
            (tmp / "scripts/manifest.json").write_text(json.dumps(manifest, indent=2))
            (tmp / "scripts/reference_map.json").write_text(json.dumps({"r.md": [f"wstg/{OLD}"]}, indent=2))

        def fake_fetch(url, **_):
            if url == BASE + OLD:
                raise refresh.NotFoundError("404")
            return "# " + url

        patches = [
            mock.patch.object(refresh, "SOURCES_DIR", tmp / "_sources"),
            mock.patch.object(refresh, "STATE_PATH", tmp / "_sources/_state.json"),
            mock.patch.object(refresh, "CHANGES_PATH", tmp / "_sources/CHANGES.md"),
            mock.patch.object(refresh, "MANIFEST_PATH", tmp / "scripts/manifest.json"),
            mock.patch.object(refresh, "REFERENCE_MAP_PATH", tmp / "scripts/reference_map.json"),
            mock.patch.object(refresh, "REPO_ROOT", tmp),
            mock.patch.object(refresh, "fetch_url", fake_fetch),
            mock.patch.object(refresh, "fetch_tree", lambda _b: tree),
        ]
        for p in patches:
            p.start()
        try:
            code = refresh.refresh(quiet=True, dry_run=False, offline=False, strict=True)
        finally:
            mock.patch.stopall()
        return code, tmp

    def test_renamed_file_is_refetched_and_manifest_rewritten(self):
        code, tmp = self.run_refresh([NEW, "README.md"])
        self.assertEqual(code, 0)  # --strict passes: nothing is left unfetched
        self.assertIn(NEW, (tmp / "scripts/manifest.json").read_text())
        self.assertNotIn(OLD, (tmp / "scripts/manifest.json").read_text())
        self.assertIn(f"wstg/{NEW}", (tmp / "scripts/reference_map.json").read_text())
        self.assertTrue((tmp / "_sources/wstg" / NEW).exists())
        self.assertFalse((tmp / "_sources/wstg" / OLD).exists())

    def test_ambiguous_rename_still_fails_loudly(self):
        code, tmp = self.run_refresh([NEW, "other/00-Overview.md"])
        self.assertEqual(code, 1)  # --strict: unchanged behavior, issue still gets opened
        self.assertIn(OLD, (tmp / "scripts/manifest.json").read_text())


class FindNew(unittest.TestCase):
    TREE = ["a/One.md", "a/Two.md", "a/README.md", "b/Other.md", "a/img.png"]

    def test_first_run_records_baseline_without_reporting(self):
        cands, new = refresh.find_new_files(self.TREE, set(), ["a/"], None)
        self.assertEqual((cands, new), (["a/One.md", "a/Two.md"], []))

    def test_only_unseen_untracked_watched_markdown_is_new(self):
        cands, new = refresh.find_new_files(self.TREE, {"a/One.md"}, ["a/"], ["a/Two.md"])
        self.assertEqual((cands, new), (["a/Two.md"], []))
        _, new = refresh.find_new_files(self.TREE + ["a/Three.md"], {"a/One.md"}, ["a/"], ["a/Two.md"])
        self.assertEqual(new, ["a/Three.md"])


class NewFilesReport(HealEndToEnd):
    def test_baseline_is_silent_then_new_file_is_reported_once(self):
        tree = ["README.md", NEW, "document/16-API/01-Old.md"]
        code, tmp = self.run_refresh(tree)  # first run: baseline only
        self.assertEqual(code, 0)
        self.assertNotIn("New upstream files", (tmp / "_sources/CHANGES.md").read_text())

        code, _ = self.run_refresh(tree + ["document/16-API/02-Added.md"], tmp)
        changes = (tmp / "_sources/CHANGES.md").read_text()
        self.assertIn("New upstream files", changes)
        self.assertIn("02-Added.md", changes)
        self.assertNotIn("01-Old.md", changes)

        state = json.loads((tmp / "_sources/_state.json").read_text())
        self.assertIn("document/16-API/02-Added.md", state["known_upstream"]["wstg"])  # won't re-report
        _, new = refresh.find_new_files(
            tree + ["document/16-API/02-Added.md"], {"README.md", NEW}, [""], state["known_upstream"]["wstg"]
        )
        self.assertEqual(new, [])


if __name__ == "__main__":
    unittest.main()
