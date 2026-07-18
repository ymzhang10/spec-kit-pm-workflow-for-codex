import hashlib
import json
import os
from pathlib import Path
import stat
import unittest


SKILL_ROOT = Path(__file__).resolve().parents[1]
BUNDLE_ROOT = SKILL_ROOT / "assets" / "spec-kit-0.12.16"
PROJECT_ASSETS = BUNDLE_ROOT / "project"
MANIFEST_PATH = BUNDLE_ROOT / "manifest.json"


class VendoredAssetTests(unittest.TestCase):
    def test_manifest_pins_official_source(self):
        manifest = self._manifest()

        self.assertEqual(manifest["schema_version"], 1)
        self.assertEqual(manifest["name"], "github/spec-kit")
        self.assertEqual(manifest["version"], "0.12.16")
        self.assertEqual(manifest["source_tag"], "v0.12.16")
        self.assertEqual(
            manifest["source_commit"],
            "7cd8953696ac0b31cadafda9e0da059192674c60",
        )
        self.assertEqual(
            manifest["generated_pilot_commit"],
            "e25ed1abe69095e850f05a088eb6a5554e80618d",
        )
        self.assertTrue((BUNDLE_ROOT / "LICENSE").is_file())

    def test_every_asset_matches_manifest_and_no_extra_files_exist(self):
        manifest = self._manifest()
        entries = manifest["files"]
        expected = {entry["path"] for entry in entries}
        actual = {
            path.relative_to(PROJECT_ASSETS).as_posix()
            for path in PROJECT_ASSETS.rglob("*")
            if path.is_file() or path.is_symlink()
        }

        self.assertEqual(actual, expected)
        self.assertEqual(len(entries), 28)

        digest_lines = []
        for entry in entries:
            path = PROJECT_ASSETS / entry["path"]
            self.assertFalse(path.is_symlink(), entry["path"])
            self.assertTrue(path.is_file(), entry["path"])
            data = path.read_bytes()
            actual_mode = stat.S_IMODE(path.stat().st_mode)
            expected_mode = int(entry["mode"], 8)
            self.assertEqual(actual_mode, expected_mode, entry["path"])
            self.assertEqual(len(data), entry["size"], entry["path"])
            self.assertEqual(hashlib.sha256(data).hexdigest(), entry["sha256"], entry["path"])
            digest_lines.append(
                f'{entry["mode"]} {entry["sha256"]} {entry["path"]}\n'
            )

        bundle_digest = hashlib.sha256("".join(sorted(digest_lines)).encode()).hexdigest()
        self.assertEqual(manifest["bundle_digest"], f"sha256:{bundle_digest}")

    def test_only_native_project_roots_are_vendored(self):
        roots = {path.name for path in PROJECT_ASSETS.iterdir()}
        self.assertEqual(roots, {".agents", ".specify"})

        text_files = [path for path in PROJECT_ASSETS.rglob("*") if path.is_file()]
        forbidden = (
            "/" + "Users" + "/",
            "/" + "home" + "/",
            ".codex/" + "memories/",
            ".codex/" + "sessions/",
        )
        for path in text_files:
            content = path.read_text(encoding="utf-8")
            for token in forbidden:
                self.assertNotIn(token, content, path.relative_to(PROJECT_ASSETS))

    def test_shell_scripts_keep_executable_mode(self):
        scripts = sorted((PROJECT_ASSETS / ".specify" / "scripts" / "bash").glob("*.sh"))
        self.assertEqual(len(scripts), 5)
        for script in scripts:
            self.assertTrue(os.access(script, os.X_OK), script.name)

    def _manifest(self):
        return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
