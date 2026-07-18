from pathlib import Path
import os
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class OperationalDocsContractTests(unittest.TestCase):
    def read(self, relative: str) -> str:
        path = ROOT / relative
        self.assertTrue(path.is_file(), relative)
        return path.read_text(encoding="utf-8")

    def test_installation_is_backup_first_and_merge_only(self) -> None:
        text = self.read("docs/INSTALLATION.md")
        installer = self.read("scripts/install.sh")
        self.assertIn('CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"', text)
        self.assertIn("AGENTS.md.backup", text)
        self.assertIn("BACKUP_ROOT=", text)
        self.assertIn('bash scripts/install.sh --codex-home "$CODEX_HOME"', text)
        self.assertIn("merge", text.lower())
        self.assertIn("do not overwrite", text.lower())
        self.assertIn("bash scripts/validate.sh", text)
        for token in (
            "set -euo pipefail",
            "mktemp -d",
            "trap 'rollback $?" ,
            "rsync -a",
            '[[ ! -e "$target" ]]',
            '[[ ! -e "$target" && -e "$backup" ]]',
        ):
            self.assertIn(token, installer)
        self.assertTrue(os.access(ROOT / "scripts" / "install.sh", os.X_OK))

    def test_install_script_rolls_back_a_partial_copy(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            codex_home = root / "codex-home"
            skills = codex_home / "skills"
            skills.mkdir(parents=True)
            for name in ("pm-workflow-modes", "spec-kit-router"):
                old = skills / name
                old.mkdir()
                (old / "previous-user-install.txt").write_text(
                    f"previous {name}\n", encoding="utf-8"
                )

            fake_bin = root / "bin"
            fake_bin.mkdir()
            fake_rsync = fake_bin / "rsync"
            fake_rsync.write_text(
                "#!/usr/bin/env bash\nmkdir -p \"$3\"\n"
                "printf partial > \"$3/partial.txt\"\nexit 23\n",
                encoding="utf-8",
            )
            fake_rsync.chmod(0o755)
            env = os.environ.copy()
            env["PATH"] = f"{fake_bin}{os.pathsep}{env['PATH']}"
            completed = subprocess.run(
                [
                    "bash",
                    str(ROOT / "scripts" / "install.sh"),
                    "--codex-home",
                    str(codex_home),
                ],
                cwd=ROOT,
                env=env,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(completed.returncode, 23)
            self.assertNotIn("INSTALL_STATUS=done", completed.stdout)
            for name in ("pm-workflow-modes", "spec-kit-router"):
                restored = skills / name
                self.assertEqual(
                    (restored / "previous-user-install.txt").read_text(
                        encoding="utf-8"
                    ),
                    f"previous {name}\n",
                )
                self.assertFalse((restored / "partial.txt").exists())

    def test_backup_mv_partial_failure_blocks_with_original_preserved(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            codex_home = root / "codex-home"
            skills = codex_home / "skills"
            self.write_existing_skills(skills)
            env = self.partial_backup_mv_env(root, codex_home)

            completed = self.run_installer(codex_home, env=env)

            self.assertEqual(completed.returncode, 70)
            self.assertNotIn("INSTALL_STATUS=done", completed.stdout)
            self.assertIn("INSTALL_STATUS=blocked", completed.stderr)
            self.assertNotIn("INSTALL_STATUS=rolled-back", completed.stderr)
            self.assert_existing_skills_unchanged(skills)
            self.assertFalse(
                (skills / "pm-workflow-modes" / "partial.txt").exists()
            )
            backup_root = self.backup_root_from_stderr(completed)
            partial_paths = list(backup_root.rglob("partial.txt"))
            self.assertEqual(
                partial_paths,
                [
                    backup_root
                    / "failed-backup-pm-workflow-modes"
                    / "partial.txt"
                ],
            )

    def test_failed_backup_move_with_stale_target_stays_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            codex_home = root / "codex-home"
            skills = codex_home / "skills"
            self.write_existing_skills(skills)
            env = self.stale_target_backup_mv_env(root, codex_home)

            completed = self.run_installer(codex_home, env=env)

            self.assertEqual(completed.returncode, 70)
            self.assertNotIn("INSTALL_STATUS=done", completed.stdout)
            self.assertIn("INSTALL_STATUS=blocked", completed.stderr)
            self.assertNotIn("INSTALL_STATUS=rolled-back", completed.stderr)
            pm_target = skills / "pm-workflow-modes"
            self.assertTrue((pm_target / "stale.txt").is_file())
            self.assertFalse(
                (pm_target / "previous-user-install.txt").exists()
            )
            router = skills / "spec-kit-router"
            self.assertEqual(
                (router / "previous-user-install.txt").read_text(
                    encoding="utf-8"
                ),
                "previous spec-kit-router\n",
            )
            backup_root = self.backup_root_from_stderr(completed)
            isolated = backup_root / "failed-backup-pm-workflow-modes"
            self.assertTrue(
                (isolated / "previous-user-install.txt").is_file()
            )
            self.assertTrue((isolated / "partial.txt").is_file())

    def test_interrupted_backup_moves_stay_blocked(self) -> None:
        for signal_name in ("INT", "TERM"):
            with self.subTest(signal=signal_name):
                with tempfile.TemporaryDirectory() as temp_dir:
                    root = Path(temp_dir)
                    codex_home = root / "codex-home"
                    skills = codex_home / "skills"
                    self.write_existing_skills(skills)
                    env = self.interrupted_backup_mv_env(
                        root, codex_home, signal_name
                    )

                    completed = self.run_installer(codex_home, env=env)

                    self.assertEqual(completed.returncode, 70)
                    self.assertNotIn("INSTALL_STATUS=done", completed.stdout)
                    self.assertIn("INSTALL_STATUS=blocked", completed.stderr)
                    self.assertNotIn(
                        "INSTALL_STATUS=rolled-back", completed.stderr
                    )
                    pm_target = skills / "pm-workflow-modes"
                    self.assertTrue((pm_target / "stale.txt").is_file())
                    self.assertFalse(
                        (pm_target / "previous-user-install.txt").exists()
                    )
                    router = skills / "spec-kit-router"
                    self.assertEqual(
                        (router / "previous-user-install.txt").read_text(
                            encoding="utf-8"
                        ),
                        "previous spec-kit-router\n",
                    )
                    backup_root = self.backup_root_from_stderr(completed)
                    isolated = backup_root / "failed-backup-pm-workflow-modes"
                    self.assertTrue(
                        (isolated / "previous-user-install.txt").is_file()
                    )
                    self.assertTrue((isolated / "partial.txt").is_file())

    def test_backup_mv_partial_isolation_failure_exits_seventy(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            codex_home = root / "codex-home"
            skills = codex_home / "skills"
            self.write_existing_skills(skills)
            env = self.partial_backup_mv_env(
                root, codex_home, fail_isolation=True
            )

            completed = self.run_installer(codex_home, env=env)

            self.assertEqual(completed.returncode, 70)
            self.assertNotIn("INSTALL_STATUS=done", completed.stdout)
            self.assertIn("rollback_failed", completed.stderr)
            self.assert_existing_skills_unchanged(skills)
            self.assertFalse(
                (skills / "pm-workflow-modes" / "partial.txt").exists()
            )
            backup_root = self.backup_root_from_stderr(completed)
            self.assertTrue(
                (backup_root / "pm-workflow-modes" / "partial.txt").is_file()
            )

    def test_destructive_backup_failure_without_marker_stays_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            codex_home = root / "codex-home"
            skills = codex_home / "skills"
            self.write_existing_skills(skills)
            env = self.destructive_backup_mv_env(root, codex_home)

            completed = self.run_installer(codex_home, env=env)

            self.assertEqual(completed.returncode, 70)
            self.assertNotIn("INSTALL_STATUS=done", completed.stdout)
            self.assertIn("INSTALL_STATUS=blocked", completed.stderr)
            self.assertNotIn("INSTALL_STATUS=rolled-back", completed.stderr)
            self.assertFalse((skills / "pm-workflow-modes").exists())
            self.assertFalse((skills / "pm-workflow-modes").is_symlink())
            router = skills / "spec-kit-router"
            self.assertEqual(
                (router / "previous-user-install.txt").read_text(
                    encoding="utf-8"
                ),
                "previous spec-kit-router\n",
            )
            self.assertFalse((router / "SKILL.md").exists())
            backup_root = self.backup_root_from_stderr(completed)
            ambiguous_backup = backup_root / "pm-workflow-modes"
            self.assertTrue((ambiguous_backup / "partial.txt").is_file())
            self.assertFalse(
                (ambiguous_backup / "previous-user-install.txt").exists()
            )

    def test_complete_marker_failure_uses_current_success_state(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            codex_home = root / "codex-home"
            skills = codex_home / "skills"
            self.write_existing_skills(skills)
            env = self.complete_marker_touch_failure_env(root)

            completed = self.run_installer(codex_home, env=env)

            self.assertEqual(completed.returncode, 55)
            self.assertNotIn("INSTALL_STATUS=done", completed.stdout)
            self.assertIn("INSTALL_STATUS=rolled-back", completed.stderr)
            self.assert_existing_skills_unchanged(skills)

    def test_install_script_backs_up_then_installs_clean_copies(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            codex_home = Path(temp_dir) / "codex-home"
            skills = codex_home / "skills"
            skills.mkdir(parents=True)
            for name in ("pm-workflow-modes", "spec-kit-router"):
                old = skills / name
                old.mkdir()
                (old / "previous-user-install.txt").write_text(
                    "previous\n", encoding="utf-8"
                )
            completed = subprocess.run(
                [
                    "bash",
                    str(ROOT / "scripts" / "install.sh"),
                    "--codex-home",
                    str(codex_home),
                ],
                cwd=ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            backup_line = next(
                line for line in completed.stdout.splitlines()
                if line.startswith("BACKUP_ROOT=")
            )
            backup_root = Path(backup_line.split("=", 1)[1])
            for name in ("pm-workflow-modes", "spec-kit-router"):
                self.assertTrue((skills / name / "SKILL.md").is_file())
                self.assertFalse(
                    (skills / name / "previous-user-install.txt").exists()
                )
                self.assertTrue(
                    (backup_root / name / "previous-user-install.txt").is_file()
                )

    def test_install_script_rejects_symlinked_codex_home_before_writing(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            real_home = root / "real-home"
            skills = real_home / "skills"
            self.write_existing_skills(skills)
            linked_home = root / "codex-home"
            linked_home.symlink_to(real_home, target_is_directory=True)

            completed = self.run_installer(linked_home)

            self.assert_rejected_without_success(completed)
            self.assert_existing_skills_unchanged(skills)
            self.assertFalse((real_home / "backups").exists())

    def test_install_script_rejects_symlinked_skills_before_writing(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            codex_home = root / "codex-home"
            codex_home.mkdir()
            external_skills = root / "external-skills"
            self.write_existing_skills(external_skills)
            (codex_home / "skills").symlink_to(
                external_skills, target_is_directory=True
            )

            completed = self.run_installer(codex_home)

            self.assert_rejected_without_success(completed)
            self.assert_existing_skills_unchanged(external_skills)
            self.assertFalse((codex_home / "backups").exists())

    def test_install_script_rejects_symlinked_backups_before_writing(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            codex_home = root / "codex-home"
            skills = codex_home / "skills"
            self.write_existing_skills(skills)
            external_backups = root / "external-backups"
            external_backups.mkdir()
            (codex_home / "backups").symlink_to(
                external_backups, target_is_directory=True
            )

            completed = self.run_installer(codex_home)

            self.assert_rejected_without_success(completed)
            self.assert_existing_skills_unchanged(skills)
            self.assertEqual(list(external_backups.iterdir()), [])

    def test_install_script_rejects_symlinked_skill_target_without_changes(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            codex_home = root / "codex-home"
            skills = codex_home / "skills"
            skills.mkdir(parents=True)
            external_pm = root / "external-pm"
            external_pm.mkdir()
            (external_pm / "previous-user-install.txt").write_text(
                "previous pm-workflow-modes\n", encoding="utf-8"
            )
            pm_target = skills / "pm-workflow-modes"
            pm_target.symlink_to(external_pm, target_is_directory=True)
            router = skills / "spec-kit-router"
            router.mkdir()
            (router / "previous-user-install.txt").write_text(
                "previous spec-kit-router\n", encoding="utf-8"
            )

            completed = self.run_installer(codex_home)

            self.assert_rejected_without_success(completed)
            self.assertTrue(pm_target.is_symlink())
            self.assertEqual(pm_target.resolve(), external_pm.resolve())
            self.assertEqual(
                (external_pm / "previous-user-install.txt").read_text(
                    encoding="utf-8"
                ),
                "previous pm-workflow-modes\n",
            )
            self.assertEqual(
                (router / "previous-user-install.txt").read_text(
                    encoding="utf-8"
                ),
                "previous spec-kit-router\n",
            )
            self.assertFalse((router / "SKILL.md").exists())

    def test_install_script_rolls_back_when_target_reappears_after_backup(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            codex_home = root / "codex-home"
            skills = codex_home / "skills"
            self.write_existing_skills(skills)
            fake_bin = root / "bin"
            fake_bin.mkdir()
            fake_mv = fake_bin / "mv"
            fake_mv.write_text(
                "#!/usr/bin/env bash\n"
                "/bin/mv \"$@\"\n"
                "status=$?\n"
                "[[ $status -eq 0 ]] || exit \"$status\"\n"
                "if [[ \"$1\" == \"$TEST_CODEX_HOME/skills/pm-workflow-modes\" "
                "&& ! -e \"$TEST_RECREATED\" ]]; then\n"
                "  touch \"$TEST_RECREATED\"\n"
                "  mkdir \"$TEST_CODEX_HOME/skills/pm-workflow-modes\"\n"
                "  printf concurrent > "
                "\"$TEST_CODEX_HOME/skills/pm-workflow-modes/concurrent.txt\"\n"
                "fi\n"
                "exit 0\n",
                encoding="utf-8",
            )
            fake_mv.chmod(0o755)
            env = os.environ.copy()
            env["PATH"] = f"{fake_bin}{os.pathsep}{env['PATH']}"
            env["TEST_CODEX_HOME"] = str(codex_home)
            env["TEST_RECREATED"] = str(root / "recreated-once")

            completed = self.run_installer(codex_home, env=env)

            self.assert_rejected_without_success(completed)
            self.assert_existing_skills_unchanged(skills)
            self.assertFalse(
                (skills / "pm-workflow-modes" / "concurrent.txt").exists()
            )

    def test_migration_preserves_native_and_legacy_authority(self) -> None:
        text = self.read("docs/MIGRATION.md")
        for token in ("fresh", "native", "legacy", "partial", "mixed", "unsupported"):
            self.assertIn(token, text)
        self.assertIn("do not silently", text.lower())
        self.assertIn("specs/constitution.md", text)
        self.assertIn(".specify", text)
        for token in (
            "Upgrading the pinned Spec Kit bundle",
            "source_tag",
            "source_commit",
            "bundle_digest",
            "license_sha256",
            "git ls-remote --tags",
            "bash scripts/validate.sh",
        ):
            self.assertIn(token, text)

    def test_repository_governance_documents_exist(self) -> None:
        for path in (
            "CHANGELOG.md",
            "CONTRIBUTING.md",
            "SECURITY.md",
            "docs/PUBLISHING.zh.md",
        ):
            self.assertTrue((ROOT / path).is_file(), path)
        self.assertIn("Unreleased", self.read("CHANGELOG.md"))
        self.assertIn("responsible disclosure", self.read("SECURITY.md").lower())
        self.assertIn("首次", self.read("docs/PUBLISHING.zh.md"))
        self.assertIn("明确确认", self.read("docs/PUBLISHING.zh.md"))
        self.assertIn("时效性来源复核", self.read("docs/PUBLISHING.zh.md"))
        self.assertIn("核查日期", self.read("docs/PUBLISHING.zh.md"))

    def run_installer(
        self, codex_home: Path, env: dict[str, str] | None = None
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                "/bin/bash",
                str(ROOT / "scripts" / "install.sh"),
                "--codex-home",
                str(codex_home),
            ],
            cwd=ROOT,
            env=env,
            check=False,
            capture_output=True,
            text=True,
        )

    def partial_backup_mv_env(
        self, root: Path, codex_home: Path, fail_isolation: bool = False
    ) -> dict[str, str]:
        fake_bin = root / "partial-backup-bin"
        fake_bin.mkdir()
        fake_mv = fake_bin / "mv"
        fake_mv.write_text(
            "#!/usr/bin/env bash\n"
            "if [[ \"$1\" == "
            "\"$TEST_CODEX_HOME/skills/pm-workflow-modes\" "
            "&& ! -e \"$TEST_PARTIAL_ONCE\" ]]; then\n"
            "  touch \"$TEST_PARTIAL_ONCE\"\n"
            "  mkdir \"$2\"\n"
            "  printf partial > \"$2/partial.txt\"\n"
            "  exit 42\n"
            "fi\n"
            "if [[ \"${TEST_FAIL_ISOLATION:-0}\" == 1 "
            "&& \"$1\" == */pm-workflow-modes "
            "&& \"$2\" == */failed-backup-pm-workflow-modes ]]; then\n"
            "  exit 43\n"
            "fi\n"
            "exec /bin/mv \"$@\"\n",
            encoding="utf-8",
        )
        fake_mv.chmod(0o755)
        env = os.environ.copy()
        env["PATH"] = f"{fake_bin}{os.pathsep}{env['PATH']}"
        env["TEST_CODEX_HOME"] = str(codex_home)
        env["TEST_PARTIAL_ONCE"] = str(root / "partial-once")
        if fail_isolation:
            env["TEST_FAIL_ISOLATION"] = "1"
        return env

    def destructive_backup_mv_env(
        self, root: Path, codex_home: Path
    ) -> dict[str, str]:
        fake_bin = root / "destructive-backup-bin"
        fake_bin.mkdir()
        fake_mv = fake_bin / "mv"
        fake_mv.write_text(
            "#!/usr/bin/env bash\n"
            "if [[ \"$1\" == "
            "\"$TEST_CODEX_HOME/skills/pm-workflow-modes\" "
            "&& ! -e \"$TEST_DESTRUCTIVE_ONCE\" ]]; then\n"
            "  touch \"$TEST_DESTRUCTIVE_ONCE\"\n"
            "  /bin/mv \"$1\" \"$2\" || exit $?\n"
            "  /bin/rm \"$2/previous-user-install.txt\" || exit $?\n"
            "  printf partial > \"$2/partial.txt\"\n"
            "  exit 42\n"
            "fi\n"
            "exec /bin/mv \"$@\"\n",
            encoding="utf-8",
        )
        fake_mv.chmod(0o755)
        env = os.environ.copy()
        env["PATH"] = f"{fake_bin}{os.pathsep}{env['PATH']}"
        env["TEST_CODEX_HOME"] = str(codex_home)
        env["TEST_DESTRUCTIVE_ONCE"] = str(root / "destructive-once")
        return env

    def stale_target_backup_mv_env(
        self, root: Path, codex_home: Path
    ) -> dict[str, str]:
        fake_bin = root / "stale-target-bin"
        fake_bin.mkdir()
        fake_mv = fake_bin / "mv"
        fake_mv.write_text(
            "#!/usr/bin/env bash\n"
            "if [[ \"$1\" == "
            "\"$TEST_CODEX_HOME/skills/pm-workflow-modes\" "
            "&& ! -e \"$TEST_STALE_ONCE\" ]]; then\n"
            "  touch \"$TEST_STALE_ONCE\"\n"
            "  mkdir \"$2\"\n"
            "  /bin/mv \"$1/previous-user-install.txt\" \"$2/\" || exit $?\n"
            "  printf partial > \"$2/partial.txt\"\n"
            "  printf stale > \"$1/stale.txt\"\n"
            "  exit 42\n"
            "fi\n"
            "exec /bin/mv \"$@\"\n",
            encoding="utf-8",
        )
        fake_mv.chmod(0o755)
        env = os.environ.copy()
        env["PATH"] = f"{fake_bin}{os.pathsep}{env['PATH']}"
        env["TEST_CODEX_HOME"] = str(codex_home)
        env["TEST_STALE_ONCE"] = str(root / "stale-once")
        return env

    def interrupted_backup_mv_env(
        self, root: Path, codex_home: Path, signal_name: str
    ) -> dict[str, str]:
        fake_bin = root / f"interrupted-{signal_name.lower()}-bin"
        fake_bin.mkdir()
        fake_mv = fake_bin / "mv"
        fake_mv.write_text(
            "#!/usr/bin/env bash\n"
            "if [[ \"$1\" == "
            "\"$TEST_CODEX_HOME/skills/pm-workflow-modes\" "
            "&& ! -e \"$TEST_SIGNAL_ONCE\" ]]; then\n"
            "  touch \"$TEST_SIGNAL_ONCE\"\n"
            "  mkdir \"$2\"\n"
            "  /bin/mv \"$1/previous-user-install.txt\" \"$2/\" || exit $?\n"
            "  printf partial > \"$2/partial.txt\"\n"
            "  printf stale > \"$1/stale.txt\"\n"
            "  kill -\"$TEST_SIGNAL_NAME\" \"$PPID\"\n"
            "  exit 42\n"
            "fi\n"
            "exec /bin/mv \"$@\"\n",
            encoding="utf-8",
        )
        fake_mv.chmod(0o755)
        env = os.environ.copy()
        env["PATH"] = f"{fake_bin}{os.pathsep}{env['PATH']}"
        env["TEST_CODEX_HOME"] = str(codex_home)
        env["TEST_SIGNAL_ONCE"] = str(root / "signal-once")
        env["TEST_SIGNAL_NAME"] = signal_name
        return env

    def complete_marker_touch_failure_env(self, root: Path) -> dict[str, str]:
        fake_bin = root / "complete-marker-bin"
        fake_bin.mkdir()
        fake_touch = fake_bin / "touch"
        fake_touch.write_text(
            "#!/usr/bin/env bash\n"
            "if [[ \"$1\" == */.backup-complete-pm-workflow-modes ]]; then\n"
            "  exit 55\n"
            "fi\n"
            "exec /usr/bin/touch \"$@\"\n",
            encoding="utf-8",
        )
        fake_touch.chmod(0o755)
        env = os.environ.copy()
        env["PATH"] = f"{fake_bin}{os.pathsep}{env['PATH']}"
        return env

    def backup_root_from_stderr(
        self, completed: subprocess.CompletedProcess[str]
    ) -> Path:
        line = next(
            line
            for line in completed.stderr.splitlines()
            if "BACKUP_ROOT=" in line
        )
        return Path(line.split("BACKUP_ROOT=", 1)[1])

    def write_existing_skills(self, skills: Path) -> None:
        skills.mkdir(parents=True)
        for name in ("pm-workflow-modes", "spec-kit-router"):
            target = skills / name
            target.mkdir()
            (target / "previous-user-install.txt").write_text(
                f"previous {name}\n", encoding="utf-8"
            )

    def assert_existing_skills_unchanged(self, skills: Path) -> None:
        for name in ("pm-workflow-modes", "spec-kit-router"):
            target = skills / name
            self.assertTrue((target / "previous-user-install.txt").is_file())
            self.assertEqual(
                (target / "previous-user-install.txt").read_text(
                    encoding="utf-8"
                ),
                f"previous {name}\n",
            )
            self.assertFalse((target / "SKILL.md").exists())

    def assert_rejected_without_success(
        self, completed: subprocess.CompletedProcess[str]
    ) -> None:
        self.assertNotEqual(completed.returncode, 0, completed.stdout)
        self.assertNotIn("INSTALL_STATUS=done", completed.stdout)


if __name__ == "__main__":
    unittest.main()
