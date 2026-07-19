import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import unittest


SKILL_ROOT = Path(__file__).resolve().parents[1]
BUNDLE_ROOT = SKILL_ROOT / "assets" / "spec-kit-0.13.0"
PROJECT_ASSETS = BUNDLE_ROOT / "project"
MANIFEST_PATH = BUNDLE_ROOT / "manifest.json"


class VendoredAssetTests(unittest.TestCase):
    def test_manifest_pins_official_source(self):
        manifest = self._manifest()

        self.assertEqual(manifest["schema_version"], 2)
        self.assertEqual(manifest["name"], "github/spec-kit")
        self.assertEqual(
            manifest["source_repository"], "https://github.com/github/spec-kit"
        )
        self.assertEqual(manifest["version"], "0.13.0")
        self.assertEqual(manifest["source_tag"], "v0.13.0")
        self.assertEqual(
            manifest["source_tag_object"],
            "7c95192e6b1a164f5294cc9f2e3851b28d3ba171",
        )
        self.assertEqual(
            manifest["source_commit"],
            "9a30db484b0876cb7e5a391cf735d59bd968e985",
        )
        self.assertEqual(
            manifest["generated_pilot_commit"],
            "46b0234b0b62950fd898341021719babbfff01f1",
        )
        self.assertEqual(
            manifest["generation_command"],
            [
                "uvx",
                "--from",
                ".",
                "specify",
                "init",
                "--here",
                "--integration",
                "codex",
                "--integration-options=--skills",
                "--script",
                "sh",
                "--ignore-agent-tools",
            ],
        )
        self.assertEqual(
            manifest["license_sha256"],
            hashlib.sha256((BUNDLE_ROOT / "LICENSE").read_bytes()).hexdigest(),
        )
        self.assertEqual(
            manifest["mode_contract"], "git-storage-and-runtime-install-v1"
        )
        self.assertTrue((BUNDLE_ROOT / "LICENSE").is_file())

    def test_recorded_git_trees_match_vendored_storage_bytes(self):
        manifest = self._manifest()
        with tempfile.TemporaryDirectory() as temporary:
            checkout = Path(temporary) / "pilot"
            shutil.copytree(PROJECT_ASSETS, checkout)
            self._git(checkout, "init", "-q")
            self._git(checkout, "-c", "core.autocrlf=false", "add", "-A")
            root_tree = self._git(checkout, "write-tree").strip()
            agents_tree = self._subtree(checkout, root_tree, ".agents")
            specify_tree = self._subtree(checkout, root_tree, ".specify")

        self.assertEqual(agents_tree, manifest["agents_tree"])
        self.assertEqual(specify_tree, manifest["specify_tree"])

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
            self.assertIn(entry["install_mode"], {"0600", "0644", "0755"})
            self.assertEqual(len(data), entry["size"], entry["path"])
            self.assertEqual(hashlib.sha256(data).hexdigest(), entry["sha256"], entry["path"])
            digest_lines.append(
                f'{entry["mode"]} {entry["install_mode"]} '
                f'{entry["sha256"]} {entry["path"]}\n'
            )

        bundle_digest = hashlib.sha256("".join(sorted(digest_lines)).encode()).hexdigest()
        self.assertEqual(manifest["bundle_digest"], f"sha256:{bundle_digest}")

    def test_private_workflow_registry_keeps_secure_install_mode(self):
        entries = {entry["path"]: entry for entry in self._manifest()["files"]}
        registry = entries[".specify/workflows/workflow-registry.json"]

        self.assertEqual(registry["mode"], "0644")
        self.assertEqual(registry["install_mode"], "0600")
        for path, entry in entries.items():
            if path != ".specify/workflows/workflow-registry.json":
                self.assertEqual(entry["install_mode"], entry["mode"], path)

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

    def _git(self, cwd: Path, *arguments: str) -> str:
        result = subprocess.run(
            ["git", *arguments],
            cwd=cwd,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def _subtree(self, cwd: Path, root_tree: str, path: str) -> str:
        line = self._git(cwd, "ls-tree", root_tree, path).strip()
        fields = line.split(maxsplit=3)
        self.assertEqual(fields[:2], ["040000", "tree"])
        self.assertEqual(fields[3], path)
        return fields[2]


if __name__ == "__main__":
    unittest.main()
