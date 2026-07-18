import json
import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = SKILL_ROOT / "scripts" / "validate_mode_b_spec.py"
FEATURE = "provider-refresh-diagnostics"


class ValidateModeBSpecTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.project_root = Path(self.temporary_directory.name) / "project"
        self.feature_root = self.project_root / "specs" / FEATURE
        self.feature_root.mkdir(parents=True)
        self.write_valid_package()

    def write_valid_package(self, work_type: str = "software") -> None:
        (self.project_root / "specs" / "constitution.md").write_text(
            "# Constitution\n\n- P-001 Preserve safety and verification.\n",
            encoding="utf-8",
        )
        (self.feature_root / "spec.md").write_text(
            "\n".join(
                (
                    f"# Feature Specification: {FEATURE}",
                    "",
                    f"- Change type: {work_type}",
                    "",
                    "### US-001 Provider diagnostics",
                    "",
                    "- FR-001 [US-001] Show provider refresh state.",
                    "- SC-001 [US-001] Fixture test proves all states render.",
                    "",
                )
            ),
            encoding="utf-8",
        )
        (self.feature_root / "clarifications.md").write_text(
            "# Clarifications\n\n- Q-001 [RESOLVED] Show state, never raw errors.\n",
            encoding="utf-8",
        )
        (self.feature_root / "plan.md").write_text(
            "# Plan\n\n## Constitution Check\n\n- [x] P-001 Safety preserved.\n",
            encoding="utf-8",
        )
        (self.feature_root / "tasks.md").write_text(
            "\n".join(
                (
                    "# Tasks",
                    "",
                    "- [ ] T001 [US-001] [FR-001] [IMPLEMENT] `runtime/server.js`",
                    "- [ ] T002 [US-001] [FR-001] [SC-001] [TEST] `tests/server.test.js::provider-state`",
                    "",
                )
            ),
            encoding="utf-8",
        )
        (self.feature_root / "analysis.md").write_text(
            "seed analysis\n", encoding="utf-8"
        )

    def run_validator(
        self, gate: str = "implement", *, write_analysis: bool = False
    ) -> tuple[subprocess.CompletedProcess[str], dict[str, object]]:
        command = [
            sys.executable,
            str(SCRIPT_PATH),
            "--project-root",
            str(self.project_root),
            "--feature",
            FEATURE,
            "--gate",
            gate,
        ]
        if write_analysis:
            command.append("--write-analysis")
        completed = subprocess.run(
            command,
            cwd=SKILL_ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertTrue(
            completed.stdout.strip(),
            f"validator emitted no JSON: stderr={completed.stderr!r}",
        )
        payload = json.loads(completed.stdout)
        self.assertEqual(completed.stderr, "")
        self.assertTrue(
            {"outcome", "gate", "feature", "work_type", "checks", "errors", "warnings"}
            .issubset(payload)
        )
        return completed, payload

    def assert_blocked(self, payload: dict[str, object], text: str) -> None:
        self.assertEqual(payload["outcome"], "blocked")
        self.assertTrue(
            any(text in str(error) for error in payload["errors"]),
            f"missing error containing {text!r}: {payload['errors']!r}",
        )

    def test_valid_software_package_passes_implement_gate(self) -> None:
        completed, payload = self.run_validator()

        self.assertEqual(completed.returncode, 0)
        self.assertEqual(payload["outcome"], "done")
        self.assertEqual(payload["work_type"], "software")
        self.assertEqual(payload["errors"], [])

    def test_missing_constitution_blocks(self) -> None:
        (self.project_root / "specs" / "constitution.md").unlink()

        completed, payload = self.run_validator("draft")

        self.assertEqual(completed.returncode, 2)
        self.assert_blocked(payload, "missing required file: specs/constitution.md")

    def test_duplicate_requirement_and_task_ids_block(self) -> None:
        spec_path = self.feature_root / "spec.md"
        spec_path.write_text(
            spec_path.read_text(encoding="utf-8")
            + "- FR-001 [US-001] Duplicate requirement.\n",
            encoding="utf-8",
        )
        tasks_path = self.feature_root / "tasks.md"
        tasks_path.write_text(
            tasks_path.read_text(encoding="utf-8")
            + "- [ ] T002 [US-001] [FR-001] [TEST] `tests/duplicate.js`\n",
            encoding="utf-8",
        )

        _, payload = self.run_validator("plan")

        self.assert_blocked(payload, "duplicate FR ID: FR-001")
        self.assert_blocked(payload, "duplicate task ID: T002")

    def test_dangling_user_story_and_requirement_references_block(self) -> None:
        spec_path = self.feature_root / "spec.md"
        spec_path.write_text(
            spec_path.read_text(encoding="utf-8").replace("[US-001] Show", "[US-999] Show"),
            encoding="utf-8",
        )
        tasks_path = self.feature_root / "tasks.md"
        tasks_path.write_text(
            tasks_path.read_text(encoding="utf-8").replace("[FR-001] [IMPLEMENT]", "[FR-999] [IMPLEMENT]"),
            encoding="utf-8",
        )

        _, payload = self.run_validator("plan")

        self.assert_blocked(payload, "FR-001 references unknown US-999")
        self.assert_blocked(payload, "T001 references unknown FR-999")

    def test_requirement_without_any_task_blocks_plan_gate(self) -> None:
        (self.feature_root / "tasks.md").write_text("# Tasks\n", encoding="utf-8")

        _, payload = self.run_validator("plan")

        self.assert_blocked(payload, "FR-001 has no task mapping")

    def test_software_requirement_without_test_blocks_implement_gate(self) -> None:
        (self.feature_root / "tasks.md").write_text(
            "# Tasks\n\n- [ ] T001 [US-001] [FR-001] [SC-001] [VERIFY] `evidence/manual.md`\n",
            encoding="utf-8",
        )

        _, payload = self.run_validator()

        self.assert_blocked(payload, "FR-001 requires a TEST task for software")

    def test_success_criterion_without_evidence_mapping_blocks(self) -> None:
        tasks_path = self.feature_root / "tasks.md"
        tasks_path.write_text(
            tasks_path.read_text(encoding="utf-8").replace("[SC-001] ", ""),
            encoding="utf-8",
        )

        _, payload = self.run_validator()

        self.assert_blocked(payload, "SC-001 has no TEST or VERIFY evidence mapping")

    def test_open_clarification_blocks_implement_gate(self) -> None:
        clarification_path = self.feature_root / "clarifications.md"
        clarification_path.write_text(
            clarification_path.read_text(encoding="utf-8").replace("[RESOLVED]", "[OPEN]"),
            encoding="utf-8",
        )

        _, payload = self.run_validator()

        self.assert_blocked(payload, "open clarification: Q-001")

    def test_unchecked_constitution_check_blocks_implement_gate(self) -> None:
        plan_path = self.feature_root / "plan.md"
        plan_path.write_text(
            plan_path.read_text(encoding="utf-8").replace("- [x] P-001", "- [ ] P-001"),
            encoding="utf-8",
        )

        _, payload = self.run_validator()

        self.assert_blocked(payload, "unchecked Constitution Check: P-001")

    def test_process_work_accepts_verify_for_requirement_and_criterion(self) -> None:
        self.write_valid_package("process")
        (self.feature_root / "tasks.md").write_text(
            "# Tasks\n\n- [ ] T001 [US-001] [FR-001] [SC-001] [VERIFY] `evidence/process.md`\n",
            encoding="utf-8",
        )

        completed, payload = self.run_validator()

        self.assertEqual(completed.returncode, 0)
        self.assertEqual(payload["outcome"], "done")

    def test_empty_test_evidence_reference_blocks(self) -> None:
        tasks_path = self.feature_root / "tasks.md"
        tasks_path.write_text(
            tasks_path.read_text(encoding="utf-8").replace(
                "`tests/server.test.js::provider-state`", "``"
            ),
            encoding="utf-8",
        )

        _, payload = self.run_validator()

        self.assert_blocked(payload, "T002 has empty TEST evidence reference")

    def test_analysis_is_written_only_with_explicit_flag(self) -> None:
        analysis_path = self.feature_root / "analysis.md"

        completed, payload = self.run_validator()

        self.assertEqual(completed.returncode, 0)
        self.assertEqual(payload["outcome"], "done")
        self.assertEqual(analysis_path.read_text(encoding="utf-8"), "seed analysis\n")

        completed, payload = self.run_validator(write_analysis=True)

        self.assertEqual(completed.returncode, 0)
        written = analysis_path.read_text(encoding="utf-8")
        self.assertIn("# Structural Coverage Analysis", written)
        self.assertIn("Outcome: done", written)
        self.assertNotEqual(written, "seed analysis\n")

    def test_empty_core_spec_declarations_block(self) -> None:
        (self.feature_root / "spec.md").write_text(
            "# Feature Specification\n\n- Change type: software\n",
            encoding="utf-8",
        )
        (self.feature_root / "tasks.md").write_text("# Tasks\n", encoding="utf-8")

        _, payload = self.run_validator()

        self.assert_blocked(payload, "spec.md declares no user stories")
        self.assert_blocked(payload, "spec.md declares no functional requirements")
        self.assert_blocked(payload, "spec.md declares no success criteria")

    def test_malformed_declaration_and_duplicate_change_type_block(self) -> None:
        spec_path = self.feature_root / "spec.md"
        spec_path.write_text(
            spec_path.read_text(encoding="utf-8")
            + "- Change type: process\n"
            + "- FR-002 [US-001]\n",
            encoding="utf-8",
        )

        _, payload = self.run_validator("draft")

        self.assert_blocked(payload, "duplicate Change type declaration")
        self.assert_blocked(payload, "malformed FR row at spec.md")

    def test_duplicate_and_malformed_clarifications_block(self) -> None:
        clarification_path = self.feature_root / "clarifications.md"
        clarification_path.write_text(
            clarification_path.read_text(encoding="utf-8")
            + "- Q-001 [RESOLVED] Duplicate.\n"
            + "- Q-002 [OPEN]\n",
            encoding="utf-8",
        )

        _, payload = self.run_validator("draft")

        self.assert_blocked(payload, "duplicate Q ID: Q-001")
        self.assert_blocked(payload, "malformed Q row at clarifications.md")

    def test_missing_or_empty_constitution_check_blocks_plan_gate(self) -> None:
        plan_path = self.feature_root / "plan.md"
        plan_path.write_text("# Plan\n", encoding="utf-8")

        _, payload = self.run_validator("plan")
        self.assert_blocked(payload, "plan.md is missing Constitution Check section")

        plan_path.write_text(
            "# Plan\n\n## Constitution Check\n\nNo checklist yet.\n",
            encoding="utf-8",
        )
        _, payload = self.run_validator("plan")
        self.assert_blocked(payload, "Constitution Check has no checklist items")

    def test_unchecked_list_outside_constitution_section_does_not_block(self) -> None:
        plan_path = self.feature_root / "plan.md"
        plan_path.write_text(
            plan_path.read_text(encoding="utf-8")
            + "\n## Delivery Notes\n\n- [ ] Follow-up outside the gate.\n",
            encoding="utf-8",
        )

        completed, payload = self.run_validator()

        self.assertEqual(completed.returncode, 0)
        self.assertEqual(payload["outcome"], "done")

    def test_task_story_must_match_requirement_and_criterion_owner(self) -> None:
        spec_path = self.feature_root / "spec.md"
        spec_path.write_text(
            spec_path.read_text(encoding="utf-8")
            + "\n### US-002 Admin diagnostics\n",
            encoding="utf-8",
        )
        tasks_path = self.feature_root / "tasks.md"
        tasks_path.write_text(
            tasks_path.read_text(encoding="utf-8").replace(
                "[US-001] [FR-001] [IMPLEMENT]",
                "[US-002] [FR-001] [IMPLEMENT]",
            ),
            encoding="utf-8",
        )

        _, payload = self.run_validator("plan")

        self.assert_blocked(payload, "T001 maps FR-001 to US-002 but FR-001 belongs to US-001")

    def test_every_task_kind_requires_nonempty_evidence_reference(self) -> None:
        tasks_path = self.feature_root / "tasks.md"
        tasks_path.write_text(
            tasks_path.read_text(encoding="utf-8").replace(
                "`runtime/server.js`", "``"
            ),
            encoding="utf-8",
        )

        _, payload = self.run_validator("plan")

        self.assert_blocked(payload, "T001 has empty IMPLEMENT evidence reference")

    def test_outside_symlink_and_raw_argument_are_not_exposed(self) -> None:
        outside_path = Path(self.temporary_directory.name) / "outside-secret-spec.md"
        outside_path.write_text("sensitive marker\n", encoding="utf-8")
        spec_path = self.feature_root / "spec.md"
        spec_path.unlink()
        spec_path.symlink_to(outside_path)

        _, payload = self.run_validator("draft")

        self.assert_blocked(payload, "required file escapes project root: specs/")
        self.assertNotIn(str(outside_path), json.dumps(payload))
        self.assertNotIn("sensitive marker", json.dumps(payload))

        secret_argument = "--unknown=/private/secret-token"
        completed = subprocess.run(
            [
                sys.executable,
                str(SCRIPT_PATH),
                "--project-root",
                str(self.project_root),
                "--feature",
                FEATURE,
                secret_argument,
            ],
            cwd=SKILL_ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 2)
        self.assertNotIn(secret_argument, completed.stdout)
        self.assertIn("invalid command-line arguments", completed.stdout)

    def test_os_errors_are_normalized_without_filename(self) -> None:
        specification = importlib.util.spec_from_file_location(
            "validate_mode_b_spec", SCRIPT_PATH
        )
        self.assertIsNotNone(specification)
        self.assertIsNotNone(specification.loader)
        module = importlib.util.module_from_spec(specification)
        sys.modules[specification.name] = module
        self.addCleanup(sys.modules.pop, specification.name, None)
        specification.loader.exec_module(module)

        message = module._public_error_message(
            PermissionError(13, "Permission denied", "/private/secret-file")
        )

        self.assertIn("EACCES", message)
        self.assertNotIn("/private/secret-file", message)


if __name__ == "__main__":
    unittest.main()
