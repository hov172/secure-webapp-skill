"""Committed release artifacts agree with the source tree.

CI proves two fresh builds are identical; nothing proved the committed
`secure-webapp.skill` and `SHA256SUMS` match the committed sources. A stale
package would ship old guidance under a new version number.

Run: python3 -B tests/test_release_artifacts.py
"""
import hashlib
import json
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "secure-webapp.skill"
PREFIX = "secure-webapp/"


class ReleaseArtifacts(unittest.TestCase):
    def test_checksum_file_matches_the_committed_package(self):
        listed = {}
        for line in (ROOT / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
            digest, _, name = line.partition("  ")
            listed[name.strip()] = digest
        actual = hashlib.sha256(SKILL.read_bytes()).hexdigest()
        self.assertEqual(listed.get("secure-webapp.skill"), actual)

    def test_package_version_matches_version_file_and_package_json(self):
        version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        npm = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))["version"]
        with zipfile.ZipFile(SKILL) as z:
            packed = z.read(PREFIX + "VERSION").decode("utf-8").strip()
        self.assertEqual({version, npm, packed}, {version})

    def test_package_contains_the_committed_skill_and_references(self):
        refs = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "references").glob("*.md"))
        stale = []
        with zipfile.ZipFile(SKILL) as z:
            names = set(z.namelist())
            for path in ["SKILL.md", *refs]:
                member = PREFIX + path
                if member not in names or z.read(member) != (ROOT / path).read_bytes():
                    stale.append(path)
        self.assertEqual(stale, [], "package is stale: rebuild with scripts/package_skill.py")


if __name__ == "__main__":
    unittest.main()
