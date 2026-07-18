from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class DistributionInstallTests(unittest.TestCase):
    def install_skills(self, home: Path) -> Path:
        skills = home / ".codex" / "skills"
        skills.mkdir(parents=True)
        shutil.copytree(
            ROOT / "skills" / "pm-workflow-modes",
            skills / "pm-workflow-modes",
        )
        shutil.copytree(
            ROOT / "skills" / "spec-kit-router",
            skills / "spec-kit-router",
            copy_function=shutil.copy2,
        )
        return skills

    def run_router(self, script: Path, project: Path, *extra: str):
        completed = subprocess.run(
            [sys.executable, str(script), str(project), *extra],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(completed.stderr, "")
        return completed, json.loads(completed.stdout)

    def test_copied_distribution_dry_run_bootstrap_and_resume(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            skills = self.install_skills(root)
            script = skills / "spec-kit-router" / "scripts" / "bootstrap_spec_kit.py"
            project = root / "project"
            project.mkdir()

            dry, dry_payload = self.run_router(script, project, "--dry-run")
            self.assertEqual(dry.returncode, 0)
            self.assertEqual(dry_payload["status"], "done")
            self.assertEqual(dry_payload["action"], "bootstrap")
            self.assertFalse(dry_payload["changed"])
            self.assertEqual(len(dry_payload["planned_paths"]), 28)
            self.assertFalse((project / ".specify").exists())

            first, first_payload = self.run_router(script, project)
            self.assertEqual(first.returncode, 0)
            self.assertEqual(first_payload["status"], "done")
            self.assertEqual(first_payload["route"], "native")
            self.assertEqual(first_payload["action"], "bootstrap")
            self.assertTrue(first_payload["changed"])

            second, second_payload = self.run_router(script, project)
            self.assertEqual(second.returncode, 0)
            self.assertEqual(second_payload["status"], "clean-skip")
            self.assertEqual(second_payload["action"], "resume")

            scripts = sorted((project / ".specify" / "scripts" / "bash").glob("*.sh"))
            self.assertEqual(len(scripts), 5)
            self.assertTrue(all(os.access(path, os.X_OK) for path in scripts))

    def test_copied_distribution_preserves_legacy_and_blocks_invalid_states(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            skills = self.install_skills(root)
            script = skills / "spec-kit-router" / "scripts" / "bootstrap_spec_kit.py"

            legacy = root / "legacy"
            (legacy / "specs").mkdir(parents=True)
            (legacy / "specs" / "constitution.md").write_text(
                "# Constitution\n", encoding="utf-8"
            )
            completed, payload = self.run_router(script, legacy)
            self.assertEqual(completed.returncode, 0)
            self.assertEqual(payload["route"], "legacy")
            self.assertEqual(payload["action"], "use-legacy")

            partial = root / "partial"
            partial_marker = partial / ".specify" / "init-options.json"
            partial_marker.parent.mkdir(parents=True)
            partial_marker.write_text(
                '{"speckit_version":"0.12.16"}\n', encoding="utf-8"
            )
            partial_run, partial_payload = self.run_router(script, partial)
            self.assertEqual(partial_run.returncode, 2)
            self.assertEqual(partial_payload["status"], "blocked")
            self.assertEqual(partial_payload["project_state"], "partial")
            self.assertEqual(partial_payload["reason"], "partial_native")
            self.assertFalse((partial / ".agents").exists())

            native = root / "native"
            native.mkdir()
            first, _ = self.run_router(script, native)
            self.assertEqual(first.returncode, 0)
            (native / "specs").mkdir()
            (native / "specs" / "constitution.md").write_text(
                "# Legacy Constitution\n", encoding="utf-8"
            )
            mixed, mixed_payload = self.run_router(script, native)
            self.assertEqual(mixed.returncode, 2)
            self.assertEqual(mixed_payload["status"], "blocked")
            self.assertEqual(mixed_payload["project_state"], "mixed")

            unsupported = root / "unsupported"
            unsupported.mkdir()
            first, _ = self.run_router(script, unsupported)
            self.assertEqual(first.returncode, 0)
            options = unsupported / ".specify" / "init-options.json"
            options_data = json.loads(options.read_text(encoding="utf-8"))
            options_data["ai"] = "claude"
            options.write_text(json.dumps(options_data), encoding="utf-8")
            invalid, invalid_payload = self.run_router(script, unsupported)
            self.assertEqual(invalid.returncode, 2)
            self.assertEqual(invalid_payload["status"], "blocked")
            self.assertEqual(invalid_payload["project_state"], "unsupported")
            self.assertEqual(
                invalid_payload["reason"], "unsupported_native_integration"
            )

    def test_upgrade_disable_and_restore_preserve_existing_installation(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            codex_home = root / ".codex"
            skills = codex_home / "skills"
            skills.mkdir(parents=True)
            for name in ("pm-workflow-modes", "spec-kit-router"):
                previous = skills / name
                previous.mkdir()
                (previous / "previous-user-install.txt").write_text(
                    f"previous {name}\n", encoding="utf-8"
                )

            agents = codex_home / "AGENTS.md"
            agents.write_text("# Existing user rules\n", encoding="utf-8")
            backup = codex_home / "AGENTS.md.backup-test"
            shutil.copy2(agents, backup)
            agents.write_text(
                "# Existing user rules\n# Merged hybrid activation\n", encoding="utf-8"
            )

            backup_root = codex_home / "backups" / "spec-kit-pm-workflow-test"
            backup_root.mkdir(parents=True)
            for name in ("pm-workflow-modes", "spec-kit-router"):
                shutil.move(str(skills / name), str(backup_root / name))
                shutil.copytree(ROOT / "skills" / name, skills / name)

            project_marker = root / "project" / ".specify" / "user-owned.txt"
            project_marker.parent.mkdir(parents=True)
            project_marker.write_text("preserve\n", encoding="utf-8")

            disabled = codex_home / "disabled-skills"
            disabled.mkdir()
            for name in ("pm-workflow-modes", "spec-kit-router"):
                shutil.move(str(skills / name), str(disabled / name))
                shutil.move(str(backup_root / name), str(skills / name))
            shutil.copy2(backup, agents)

            self.assertEqual(agents.read_text(encoding="utf-8"), "# Existing user rules\n")
            self.assertEqual(backup.read_text(encoding="utf-8"), "# Existing user rules\n")
            self.assertEqual(project_marker.read_text(encoding="utf-8"), "preserve\n")
            for name in ("pm-workflow-modes", "spec-kit-router"):
                self.assertEqual(
                    (skills / name / "previous-user-install.txt").read_text(
                        encoding="utf-8"
                    ),
                    f"previous {name}\n",
                )
                self.assertTrue((disabled / name / "SKILL.md").is_file())


if __name__ == "__main__":
    unittest.main()
