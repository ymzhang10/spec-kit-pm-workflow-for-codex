import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = SKILL_ROOT / "scripts" / "bootstrap_spec_kit.py"


class BootstrapSpecKitTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.base = Path(self.tempdir.name)

    def tearDown(self):
        self.tempdir.cleanup()

    def test_fresh_non_git_project_bootstraps_complete_native_tree(self):
        project = self._project("fresh")

        result, process = self._run(project)

        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(result["status"], "done")
        self.assertEqual(result["route"], "native")
        self.assertEqual(result["action"], "bootstrap")
        self.assertEqual(result["project_state"], "fresh")
        self.assertTrue(result["changed"])
        self.assertFalse(result["dry_run"])
        self.assertEqual(result["speckit_version"], "0.13.0")
        self.assertEqual(result["git_kind"], "none")
        self.assertEqual(result["created_paths"], sorted(result["created_paths"]))
        self.assertEqual(len(result["created_paths"]), 28)
        self.assertTrue((project / ".specify" / "init-options.json").is_file())
        self.assertTrue(
            (project / ".agents" / "skills" / "speckit-specify" / "SKILL.md").is_file()
        )
        for script in (project / ".specify" / "scripts" / "bash").glob("*.sh"):
            self.assertTrue(script.stat().st_mode & stat.S_IXUSR, script.name)
        registry = project / ".specify" / "workflows" / "workflow-registry.json"
        self.assertEqual(stat.S_IMODE(registry.stat().st_mode), 0o600)
        self._assert_no_temporary_artifacts(project)

    def test_dry_run_plans_without_creating_any_path(self):
        project = self._project("dry")
        before = self._snapshot(project)

        result, process = self._run(project, "--dry-run")

        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(result["status"], "done")
        self.assertEqual(result["action"], "bootstrap")
        self.assertTrue(result["dry_run"])
        self.assertFalse(result["changed"])
        self.assertEqual(result["created_paths"], [])
        self.assertEqual(len(result["planned_paths"]), 28)
        self.assertEqual(self._snapshot(project), before)

    def test_second_run_is_clean_skip_and_does_not_touch_files(self):
        project = self._project("twice")
        first, _ = self._run(project)
        self.assertEqual(first["status"], "done")
        before = self._snapshot(project)

        second, process = self._run(project)

        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(second["status"], "clean-skip")
        self.assertEqual(second["action"], "resume")
        self.assertEqual(second["project_state"], "native")
        self.assertFalse(second["changed"])
        self.assertEqual(self._snapshot(project), before)

    def test_existing_native_preserves_runtime_and_user_modified_files(self):
        project = self._project("native")
        self._run(project)
        constitution = project / ".specify" / "memory" / "constitution.md"
        feature = project / ".specify" / "feature.json"
        constitution.write_text("# User constitution\n", encoding="utf-8")
        feature.write_text('{"feature_directory":"specs/001-live"}\n', encoding="utf-8")
        before = self._snapshot(project)

        result, process = self._run(project)

        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(result["status"], "clean-skip")
        self.assertEqual(result["project_state"], "native")
        self.assertEqual(self._snapshot(project), before)

    def test_existing_older_native_version_resumes_without_in_place_upgrade(self):
        project = self._project("older-native")
        self._run(project)
        options_path = project / ".specify" / "init-options.json"
        integration_path = project / ".specify" / "integration.json"
        options = json.loads(options_path.read_text(encoding="utf-8"))
        integration = json.loads(integration_path.read_text(encoding="utf-8"))
        options["speckit_version"] = "0.12.16"
        integration["version"] = "0.12.16"
        options_path.write_text(json.dumps(options, indent=2) + "\n", encoding="utf-8")
        integration_path.write_text(
            json.dumps(integration, indent=2) + "\n", encoding="utf-8"
        )
        before = self._snapshot(project)

        result, process = self._run(project)

        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(result["status"], "clean-skip")
        self.assertEqual(result["project_state"], "native")
        self.assertEqual(result["action"], "resume")
        self.assertEqual(self._snapshot(project), before)

    def test_missing_any_bundled_native_file_is_partial(self):
        source = self._project("complete-source")
        self._run(source)
        manifest_path = (
            SKILL_ROOT / "assets" / "spec-kit-0.13.0" / "manifest.json"
        )
        entries = json.loads(manifest_path.read_text(encoding="utf-8"))["files"]

        for index, entry in enumerate(entries):
            with self.subTest(path=entry["path"]):
                project = self.base / f"missing-{index:02d}"
                shutil.copytree(source, project)
                (project / entry["path"]).unlink()

                result, process = self._run(project)

                self.assertEqual(process.returncode, 2)
                self.assertEqual(result["status"], "blocked")
                self.assertEqual(result["project_state"], "partial")
                self.assertEqual(result["reason"], "partial_native")

    def test_partial_native_reports_existing_and_missing_relative_paths(self):
        project = self._project("partial-path-details")
        self._run(project)
        manifest_path = (
            SKILL_ROOT / "assets" / "spec-kit-0.13.0" / "manifest.json"
        )
        entries = json.loads(manifest_path.read_text(encoding="utf-8"))["files"]
        required_paths = sorted(entry["path"] for entry in entries)
        missing = ".specify/templates/spec-template.md"
        (project / missing).unlink()
        before = self._snapshot(project)

        result, process = self._run(project)

        self.assertEqual(process.returncode, 2)
        self.assertEqual(result["reason"], "partial_native")
        self.assertEqual(
            result["conflicts"],
            [path for path in required_paths if path != missing],
        )
        self.assertEqual(result["errors"], [f"missing_native_path:{missing}"])
        self.assertEqual(result["conflicts"], sorted(result["conflicts"]))
        self.assertTrue(
            all(not Path(path).is_absolute() for path in result["conflicts"])
        )
        missing_paths = [
            error.removeprefix("missing_native_path:") for error in result["errors"]
        ]
        self.assertTrue(all(not Path(path).is_absolute() for path in missing_paths))
        self.assertNotIn(
            str(project), json.dumps(result["conflicts"] + result["errors"])
        )
        self.assertEqual(self._snapshot(project), before)

    def test_legacy_project_uses_existing_governance_without_native_files(self):
        project = self._project("legacy")
        constitution = project / "specs" / "constitution.md"
        constitution.parent.mkdir()
        constitution.write_text("# Legacy constitution\n", encoding="utf-8")
        before = self._snapshot(project)

        result, process = self._run(project)

        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(result["status"], "clean-skip")
        self.assertEqual(result["route"], "legacy")
        self.assertEqual(result["action"], "use-legacy")
        self.assertEqual(result["project_state"], "legacy")
        self.assertEqual(self._snapshot(project), before)
        self.assertFalse((project / ".specify").exists())

    def test_mixed_native_and_legacy_governance_blocks_without_writes(self):
        project = self._project("mixed")
        self._run(project)
        legacy = project / "specs" / "constitution.md"
        legacy.parent.mkdir()
        legacy.write_text("# Legacy too\n", encoding="utf-8")
        before = self._snapshot(project)

        result, process = self._run(project)

        self.assertEqual(process.returncode, 2)
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["project_state"], "mixed")
        self.assertEqual(result["reason"], "mixed_governance")
        self.assertEqual(self._snapshot(project), before)

    def test_legacy_plus_skill_only_mixed_reports_real_markers(self):
        project = self._project("mixed-skill-only")
        legacy = project / "specs" / "constitution.md"
        legacy.parent.mkdir()
        legacy.write_text("# Legacy\n", encoding="utf-8")
        skill = project / ".agents" / "skills" / "speckit-plan" / "SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text("partial native\n", encoding="utf-8")
        before = self._snapshot(project)

        result, process = self._run(project)

        self.assertEqual(process.returncode, 2)
        self.assertEqual(result["reason"], "mixed_governance")
        self.assertEqual(
            result["conflicts"],
            [".agents/skills/speckit-plan", "specs/constitution.md"],
        )
        self.assertNotIn(".specify", result["conflicts"])
        self.assertEqual(self._snapshot(project), before)

    def test_partial_specify_tree_blocks_without_filling_missing_files(self):
        project = self._project("partial-specify")
        partial = project / ".specify" / "init-options.json"
        partial.parent.mkdir()
        partial.write_text('{"speckit_version":"0.13.0"}\n', encoding="utf-8")
        before = self._snapshot(project)

        result, process = self._run(project)

        self.assertEqual(process.returncode, 2)
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["project_state"], "partial")
        self.assertEqual(result["reason"], "partial_native")
        self.assertEqual(self._snapshot(project), before)

    def test_partial_speckit_skill_blocks_without_creating_specify(self):
        project = self._project("partial-skill")
        partial = project / ".agents" / "skills" / "speckit-specify" / "SKILL.md"
        partial.parent.mkdir(parents=True)
        partial.write_text("partial\n", encoding="utf-8")
        before = self._snapshot(project)

        result, process = self._run(project)

        self.assertEqual(process.returncode, 2)
        self.assertEqual(result["reason"], "partial_native")
        self.assertEqual(self._snapshot(project), before)

    def test_unrelated_agent_skill_is_preserved_during_bootstrap(self):
        project = self._project("custom-agent")
        custom = project / ".agents" / "skills" / "custom-local" / "SKILL.md"
        custom.parent.mkdir(parents=True)
        custom.write_text("custom\n", encoding="utf-8")

        result, process = self._run(project)

        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(result["status"], "done")
        self.assertEqual(custom.read_text(encoding="utf-8"), "custom\n")
        self.assertTrue(
            (project / ".agents" / "skills" / "speckit-constitution" / "SKILL.md").is_file()
        )

    def test_destination_symlink_blocks_and_never_writes_outside_project(self):
        project = self._project("symlink")
        outside = self._project("outside")
        (project / ".specify").symlink_to(outside, target_is_directory=True)
        before_project = self._snapshot(project)
        before_outside = self._snapshot(outside)

        result, process = self._run(project)

        self.assertEqual(process.returncode, 2)
        self.assertEqual(result["reason"], "unsafe_symlink")
        self.assertEqual(self._snapshot(project), before_project)
        self.assertEqual(self._snapshot(outside), before_outside)

    def test_dangling_destination_symlink_is_also_blocked(self):
        project = self._project("dangling")
        (project / ".agents").symlink_to(self.base / "missing", target_is_directory=True)
        before = self._snapshot(project)

        result, process = self._run(project)

        self.assertEqual(process.returncode, 2)
        self.assertEqual(result["reason"], "unsafe_symlink")
        self.assertEqual(self._snapshot(project), before)

    def test_asset_tampering_blocks_before_project_write(self):
        router = self._router_copy("tampered-router")
        template = (
            router
            / "assets"
            / "spec-kit-0.13.0"
            / "project"
            / ".specify"
            / "templates"
            / "spec-template.md"
        )
        template.write_text(template.read_text(encoding="utf-8") + "tampered\n", encoding="utf-8")
        project = self._project("tampered-project")
        before = self._snapshot(project)

        result, process = self._run(project, script=router / "scripts" / SCRIPT.name)

        self.assertEqual(process.returncode, 2)
        self.assertEqual(result["reason"], "asset_integrity_failed")
        self.assertEqual(self._snapshot(project), before)

    def test_coordinated_asset_and_manifest_tamper_still_blocks(self):
        router = self._router_copy("coordinated-tamper-router")
        bundle = router / "assets" / "spec-kit-0.13.0"
        manifest_path = bundle / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        relative = ".specify/templates/spec-template.md"
        asset = bundle / "project" / relative
        asset.write_text(asset.read_text(encoding="utf-8") + "coordinated tamper\n", encoding="utf-8")
        for entry in manifest["files"]:
            if entry["path"] == relative:
                data = asset.read_bytes()
                entry["size"] = len(data)
                entry["sha256"] = hashlib.sha256(data).hexdigest()
        digest_lines = [
            f'{entry["mode"]} {entry["install_mode"]} '
            f'{entry["sha256"]} {entry["path"]}\n'
            for entry in manifest["files"]
        ]
        manifest["bundle_digest"] = "sha256:" + hashlib.sha256(
            "".join(sorted(digest_lines)).encode()
        ).hexdigest()
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        project = self._project("coordinated-tamper-project")

        result, process = self._run(project, script=router / "scripts" / SCRIPT.name)

        self.assertEqual(process.returncode, 2)
        self.assertEqual(result["reason"], "asset_integrity_failed")
        self.assertEqual(self._snapshot(project), {})

    def test_manifest_path_escape_is_blocked_before_project_write(self):
        router = self._router_copy("escape-router")
        bundle = router / "assets" / "spec-kit-0.13.0"
        manifest_path = bundle / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["files"].append(
            {
                "path": "../escape",
                "mode": "0644",
                "install_mode": "0644",
                "size": 0,
                "sha256": hashlib.sha256(b"").hexdigest(),
            }
        )
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        (bundle / "escape").write_bytes(b"")
        project = self._project("escape-project")

        result, process = self._run(project, script=router / "scripts" / SCRIPT.name)

        self.assertEqual(process.returncode, 2)
        self.assertEqual(result["reason"], "asset_path_escape")
        self.assertFalse((project.parent / "escape").exists())
        self.assertEqual(self._snapshot(project), {})

    def test_unsupported_existing_native_integration_blocks_without_rewrite(self):
        project = self._project("unsupported")
        self._run(project)
        options = project / ".specify" / "init-options.json"
        data = json.loads(options.read_text(encoding="utf-8"))
        data["ai"] = "claude"
        options.write_text(json.dumps(data), encoding="utf-8")
        before = self._snapshot(project)

        result, process = self._run(project)

        self.assertEqual(process.returncode, 2)
        self.assertEqual(result["reason"], "unsupported_native_integration")
        self.assertEqual(self._snapshot(project), before)

    def test_non_codex_metadata_without_codex_skills_is_unsupported(self):
        project = self._project("unsupported-metadata-only")
        specify = project / ".specify"
        specify.mkdir()
        (specify / "init-options.json").write_text(
            json.dumps({"ai": "claude", "ai_skills": False}), encoding="utf-8"
        )
        (specify / "integration.json").write_text(
            json.dumps({"default_integration": "claude"}), encoding="utf-8"
        )
        before = self._snapshot(project)

        result, process = self._run(project)

        self.assertEqual(process.returncode, 2)
        self.assertEqual(result["project_state"], "unsupported")
        self.assertEqual(result["reason"], "unsupported_native_integration")
        self.assertEqual(self._snapshot(project), before)

    def test_existing_native_executable_symlink_is_blocked(self):
        project = self._project("native-script-symlink")
        self._run(project)
        outside = self.base / "outside-script.sh"
        outside.write_text("exit 0\n", encoding="utf-8")
        script = project / ".specify" / "scripts" / "bash" / "check-prerequisites.sh"
        script.unlink()
        script.symlink_to(outside)
        before_outside = outside.read_bytes()

        result, process = self._run(project)

        self.assertEqual(process.returncode, 2)
        self.assertEqual(result["reason"], "unsafe_symlink")
        self.assertIn(
            ".specify/scripts/bash/check-prerequisites.sh", result["conflicts"]
        )
        self.assertEqual(outside.read_bytes(), before_outside)

    def test_existing_native_non_executable_script_is_partial(self):
        project = self._project("native-script-mode")
        self._run(project)
        script = project / ".specify" / "scripts" / "bash" / "setup-plan.sh"
        script.chmod(0o644)
        before = self._snapshot(project)

        result, process = self._run(project)

        self.assertEqual(process.returncode, 2)
        self.assertEqual(result["reason"], "partial_native")
        self.assertEqual(result["project_state"], "partial")
        self.assertEqual(self._snapshot(project), before)

    def test_native_metadata_must_be_json_objects(self):
        project = self._project("native-metadata-type")
        self._run(project)
        options = project / ".specify" / "init-options.json"
        options.write_text("[]\n", encoding="utf-8")
        before = self._snapshot(project)

        result, process = self._run(project)

        self.assertEqual(process.returncode, 2)
        self.assertEqual(result["reason"], "partial_native")
        self.assertEqual(result["errors"], ["native_metadata_not_object"])
        self.assertEqual(self._snapshot(project), before)

    def test_incomplete_codex_metadata_remains_partial(self):
        project = self._project("native-metadata-incomplete")
        self._run(project)
        options = project / ".specify" / "init-options.json"
        data = json.loads(options.read_text(encoding="utf-8"))
        del data["ai_skills"]
        options.write_text(json.dumps(data), encoding="utf-8")
        before = self._snapshot(project)

        result, process = self._run(project)

        self.assertEqual(process.returncode, 2)
        self.assertEqual(result["project_state"], "partial")
        self.assertEqual(result["reason"], "partial_native")
        self.assertEqual(result["errors"], ["native_metadata_incomplete"])
        self.assertEqual(self._snapshot(project), before)

    def test_git_worktree_style_dot_git_file_is_recognized(self):
        project = self._project("worktree")
        (project / ".git").write_text("gitdir: /tmp/fake-worktree-gitdir\n", encoding="utf-8")

        result, process = self._run(project)

        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(result["status"], "done")
        self.assertEqual(result["git_kind"], "worktree")

    def test_concurrent_bootstraps_never_leave_partial_tree(self):
        project = self._project("concurrent")
        command = [sys.executable, str(SCRIPT), str(project)]
        first = subprocess.Popen(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        second = subprocess.Popen(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        first_stdout, first_stderr = first.communicate(timeout=30)
        second_stdout, second_stderr = second.communicate(timeout=30)
        results = [json.loads(first_stdout), json.loads(second_stdout)]

        self.assertIn(first.returncode, (0, 2), first_stderr)
        self.assertIn(second.returncode, (0, 2), second_stderr)
        self.assertIn("done", {item["status"] for item in results})
        self.assertTrue(
            all(
                item["status"] in {"done", "clean-skip", "blocked"}
                for item in results
            )
        )
        self.assertTrue((project / ".specify" / "init-options.json").is_file())
        self.assertTrue(
            (project / ".agents" / "skills" / "speckit-implement" / "SKILL.md").is_file()
        )
        self._assert_no_temporary_artifacts(project)

    def test_post_install_verification_failure_rolls_back_every_new_path(self):
        project = self._project("rollback")
        custom = project / ".agents" / "skills" / "custom-local" / "SKILL.md"
        custom.parent.mkdir(parents=True)
        custom.write_text("preserve me\n", encoding="utf-8")
        before = self._snapshot(project)
        module = self._load_bootstrap_module()

        with mock.patch.object(
            module,
            "verify_tree",
            side_effect=[
                None,
                module.BootstrapBlocked("write_failed", errors=["injected_failure"]),
            ],
        ):
            with self.assertRaises(module.BootstrapBlocked):
                module.bootstrap(project, dry_run=False)

        self.assertEqual(self._snapshot(project), before)
        self._assert_no_temporary_artifacts(project)

    def test_symlink_inserted_after_preflight_cannot_redirect_install(self):
        project = self._project("race-project")
        outside = self._project("race-outside")
        module = self._load_bootstrap_module()
        original_copy = module.copy_bundle_to_stage

        def copy_then_inject_symlink(stage_root, entries):
            original_copy(stage_root, entries)
            (project / ".agents").symlink_to(outside, target_is_directory=True)

        with mock.patch.object(
            module, "copy_bundle_to_stage", side_effect=copy_then_inject_symlink
        ):
            with self.assertRaises(module.BootstrapBlocked) as blocked:
                module.bootstrap(project, dry_run=False)

        self.assertEqual(blocked.exception.reason, "unsafe_symlink")
        self.assertEqual(self._snapshot(outside), {})
        self.assertFalse((project / ".specify").exists())
        self._assert_no_temporary_artifacts(project)

    def test_destination_is_reserved_before_directory_move(self):
        project = self._project("rename-race")
        module = self._load_bootstrap_module()
        original_rename = Path.rename
        injected = []

        def inject_empty_target_before_rename(source, target):
            target_path = Path(target)
            if target_path == project / ".specify" and not target_path.exists():
                target_path.mkdir()
                injected.append(target_path)
            return original_rename(source, target)

        with mock.patch.object(Path, "rename", new=inject_empty_target_before_rename):
            result, exit_code = module.bootstrap(project, dry_run=False)

        self.assertEqual(exit_code, 0)
        self.assertEqual(result["status"], "done")
        self.assertEqual(injected, [], "target was not atomically reserved before rename")
        self.assertTrue((project / ".specify" / "init-options.json").is_file())

    def test_success_survives_lock_cleanup_failure_with_warning(self):
        project = self._project("lock-cleanup")
        module = self._load_bootstrap_module()
        original_unlink = Path.unlink

        def fail_lock_unlink(path, *args, **kwargs):
            if path.name == module.LOCK_NAME:
                raise PermissionError("injected lock cleanup failure")
            return original_unlink(path, *args, **kwargs)

        try:
            with mock.patch.object(Path, "unlink", new=fail_lock_unlink):
                result, exit_code = module.bootstrap(project, dry_run=False)
        finally:
            (project / module.LOCK_NAME).unlink(missing_ok=True)

        self.assertEqual(exit_code, 0)
        self.assertEqual(result["status"], "done")
        self.assertTrue(result["changed"])
        self.assertTrue(any("lock_cleanup_failed" in item for item in result["warnings"]))
        self.assertTrue((project / ".specify" / "init-options.json").is_file())

    def test_dead_pid_lock_is_recovered_without_manual_cleanup(self):
        project = self._project("stale-lock")
        lock = project / ".spec-kit-router-bootstrap.lock"
        lock.write_text("999999999\n", encoding="utf-8")

        result, process = self._run(project)

        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(result["status"], "done")
        self.assertTrue(any("recovered_stale_lock" in item for item in result["warnings"]))
        self.assertFalse(lock.exists())

    def test_live_pid_lock_remains_blocked(self):
        project = self._project("live-lock")
        lock = project / ".spec-kit-router-bootstrap.lock"
        lock.write_text(f"{os.getpid()}\n", encoding="utf-8")
        before = self._snapshot(project)

        result, process = self._run(project)

        self.assertEqual(process.returncode, 2)
        self.assertEqual(result["reason"], "bootstrap_locked")
        self.assertEqual(self._snapshot(project), before)

    def test_success_reports_staging_cleanup_failure_without_losing_commit(self):
        project = self._project("stage-cleanup")
        module = self._load_bootstrap_module()
        original_rmtree = shutil.rmtree

        def fail_stage_cleanup(path, *args, **kwargs):
            if Path(path).name.startswith(module.STAGE_PREFIX):
                raise PermissionError("injected staging cleanup failure")
            return original_rmtree(path, *args, **kwargs)

        stage_paths = []
        try:
            with mock.patch.object(shutil, "rmtree", side_effect=fail_stage_cleanup):
                result, exit_code = module.bootstrap(project, dry_run=False)
            stage_paths = [
                path for path in project.iterdir() if path.name.startswith(module.STAGE_PREFIX)
            ]
        finally:
            for path in stage_paths:
                original_rmtree(path)

        self.assertEqual(exit_code, 0)
        self.assertEqual(result["status"], "done")
        self.assertTrue(result["changed"])
        self.assertTrue(any("stage_cleanup_failed" in item for item in result["warnings"]))
        self.assertFalse((project / module.LOCK_NAME).exists())

    def test_failed_rollback_is_reported_as_partial_and_changed(self):
        project = self._project("rollback-failure")
        module = self._load_bootstrap_module()
        original_rmtree = shutil.rmtree

        def fail_specify_rollback(path, *args, **kwargs):
            if Path(path) == project / ".specify":
                raise PermissionError("injected rollback failure")
            return original_rmtree(path, *args, **kwargs)

        with mock.patch.object(
            module,
            "verify_tree",
            side_effect=[
                None,
                module.BootstrapBlocked("write_failed", errors=["injected_verify"]),
            ],
        ), mock.patch.object(shutil, "rmtree", side_effect=fail_specify_rollback):
            with self.assertRaises(module.BootstrapBlocked) as blocked:
                module.bootstrap(project, dry_run=False)

        self.assertEqual(blocked.exception.reason, "rollback_failed")
        self.assertTrue(blocked.exception.changed)
        self.assertEqual(blocked.exception.project_state, "partial")
        self.assertIn(".specify", blocked.exception.conflicts)
        self.assertTrue((project / ".specify").exists())
        self.assertFalse((project / module.LOCK_NAME).exists())

    def test_failed_write_and_failed_cleanup_are_truthful_in_cli_json(self):
        project = self._project("failure-plus-cleanup")
        module = self._load_bootstrap_module()
        original_rmtree = shutil.rmtree

        def fail_stage_cleanup(path, *args, **kwargs):
            if Path(path).name.startswith(module.STAGE_PREFIX):
                raise PermissionError("injected staging cleanup failure")
            return original_rmtree(path, *args, **kwargs)

        output = io.StringIO()
        stage_paths = []
        try:
            with mock.patch.object(
                module,
                "verify_tree",
                side_effect=[
                    None,
                    module.BootstrapBlocked(
                        "write_failed", errors=["injected_verify_failure"]
                    ),
                ],
            ), mock.patch.object(
                shutil, "rmtree", side_effect=fail_stage_cleanup
            ), contextlib.redirect_stdout(output):
                exit_code = module.main([str(project)])
            stage_paths = [
                path for path in project.iterdir() if path.name.startswith(module.STAGE_PREFIX)
            ]
        finally:
            for path in stage_paths:
                original_rmtree(path)

        result = json.loads(output.getvalue())
        self.assertEqual(exit_code, 2)
        self.assertEqual(result["reason"], "write_failed")
        self.assertTrue(result["changed"])
        self.assertEqual(result["project_state"], "partial")
        self.assertTrue(any("stage_cleanup_failed" in item for item in result["warnings"]))
        self.assertTrue(
            any(path.startswith(module.STAGE_PREFIX) for path in result["conflicts"])
        )

    def test_stdout_is_one_json_frame_and_blocked_exit_is_two(self):
        project = self._project("json")
        (project / ".specify").mkdir()

        result, process = self._run(project)

        self.assertEqual(process.returncode, 2)
        self.assertEqual(process.stderr, "")
        self.assertEqual(json.loads(process.stdout), result)
        self.assertNotIn("\n", process.stdout.strip())
        required = {
            "schema_version",
            "status",
            "route",
            "action",
            "reason",
            "project_state",
            "project_root",
            "dry_run",
            "changed",
            "speckit_version",
            "source_commit",
            "bundle_digest",
            "git_kind",
            "created_paths",
            "planned_paths",
            "preserved_paths",
            "conflicts",
            "warnings",
            "errors",
            "next_step",
        }
        self.assertTrue(required.issubset(result))

    def _project(self, name):
        path = self.base / name
        path.mkdir()
        return path

    def _router_copy(self, name):
        target = self.base / name
        shutil.copytree(SKILL_ROOT, target, symlinks=True)
        return target

    def _load_bootstrap_module(self):
        spec = importlib.util.spec_from_file_location("bootstrap_spec_kit_under_test", SCRIPT)
        self.assertIsNotNone(spec)
        self.assertIsNotNone(spec.loader)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def _run(self, project, *extra, script=SCRIPT):
        self.assertTrue(script.is_file(), f"missing bootstrap script: {script}")
        process = subprocess.run(
            [sys.executable, str(script), str(project), *extra],
            text=True,
            capture_output=True,
            timeout=30,
            check=False,
        )
        try:
            result = json.loads(process.stdout)
        except json.JSONDecodeError as exc:
            self.fail(
                f"stdout was not JSON: {process.stdout!r}; stderr={process.stderr!r}; {exc}"
            )
        return result, process

    def _snapshot(self, root):
        snapshot = {}
        for path in sorted(root.rglob("*")):
            relative = path.relative_to(root).as_posix()
            info = path.lstat()
            if stat.S_ISLNK(info.st_mode):
                snapshot[relative] = ("symlink", os.readlink(path), info.st_mtime_ns)
            elif path.is_dir():
                snapshot[relative] = ("dir", stat.S_IMODE(info.st_mode), info.st_mtime_ns)
            else:
                snapshot[relative] = (
                    "file",
                    stat.S_IMODE(info.st_mode),
                    hashlib.sha256(path.read_bytes()).hexdigest(),
                    info.st_mtime_ns,
                )
        return snapshot

    def _assert_no_temporary_artifacts(self, project):
        names = {path.name for path in project.iterdir()}
        self.assertNotIn(".spec-kit-router-bootstrap.lock", names)
        self.assertFalse(any(name.startswith(".spec-kit-router-stage-") for name in names))


if __name__ == "__main__":
    unittest.main()
