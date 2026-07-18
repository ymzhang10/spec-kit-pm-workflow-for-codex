import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = SKILL_ROOT / "scripts" / "init_mode_b_spec.py"
VALID_FEATURE = "provider-refresh-diagnostics"
INVALID_FEATURES = ("../escape", "/absolute", "UPPER", "two words")
EXPECTED_FEATURE_FILES = (
    "spec.md",
    "clarifications.md",
    "plan.md",
    "tasks.md",
    "analysis.md",
)
REQUIRED_RESULT_KEYS = {
    "outcome",
    "feature",
    "dry_run",
    "written",
    "preserved",
}


class InitModeBSpecTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.sandbox_root = Path(self.temporary_directory.name)
        self.project_root = self.sandbox_root / "project"
        self.project_root.mkdir()

    @property
    def expected_paths(self) -> list[str]:
        return ["specs/constitution.md", *self.expected_feature_paths]

    @property
    def expected_feature_paths(self) -> list[str]:
        return [
            f"specs/{VALID_FEATURE}/{file_name}"
            for file_name in EXPECTED_FEATURE_FILES
        ]

    def run_scaffold(
        self,
        feature: str = VALID_FEATURE,
        *,
        work_type: str = "diagnostics",
        dry_run: bool = False,
    ) -> tuple[subprocess.CompletedProcess[str], dict[str, object]]:
        command = [
            sys.executable,
            str(SCRIPT_PATH),
            "--project-root",
            str(self.project_root),
            "--feature",
            feature,
            "--work-type",
            work_type,
        ]
        if dry_run:
            command.append("--dry-run")

        completed = subprocess.run(
            command,
            cwd=SKILL_ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertTrue(
            completed.stdout.strip(),
            "scaffold emitted no JSON output; "
            f"returncode={completed.returncode}, stderr={completed.stderr.strip()!r}",
        )
        try:
            payload = json.loads(completed.stdout)
        except json.JSONDecodeError as error:
            self.fail(
                f"scaffold output is not JSON: {error}; stdout={completed.stdout!r}"
            )
        self.assertTrue(REQUIRED_RESULT_KEYS.issubset(payload))
        self.assertEqual(completed.stderr, "")
        return completed, payload

    def test_valid_creation_writes_constitution_and_rendered_feature_files(self) -> None:
        completed, payload = self.run_scaffold()

        self.assertEqual(completed.returncode, 0)
        self.assertEqual(payload["outcome"], "done")
        self.assertEqual(payload["feature"], VALID_FEATURE)
        self.assertFalse(payload["dry_run"])
        self.assertEqual(payload["written"], self.expected_paths)
        self.assertEqual(payload["preserved"], [])
        for relative_path in self.expected_paths:
            with self.subTest(relative_path=relative_path):
                self.assertTrue((self.project_root / relative_path).is_file())

        for relative_path in self.expected_feature_paths:
            with self.subTest(rendered_path=relative_path):
                rendered_text = (self.project_root / relative_path).read_text(
                    encoding="utf-8"
                )
                self.assertIn(VALID_FEATURE, rendered_text)
                self.assertNotIn("{{FEATURE}}", rendered_text)
                self.assertNotIn("{{WORK_TYPE}}", rendered_text)

        spec_text = (
            self.project_root / f"specs/{VALID_FEATURE}/spec.md"
        ).read_text(encoding="utf-8")
        self.assertIn(f"# Feature Specification: {VALID_FEATURE}", spec_text)
        self.assertIn(f"- Feature slug: {VALID_FEATURE}", spec_text)
        self.assertIn("- Change type: diagnostics", spec_text)

    def test_dry_run_creates_nothing(self) -> None:
        completed, payload = self.run_scaffold(dry_run=True)

        self.assertEqual(completed.returncode, 0)
        self.assertEqual(payload["outcome"], "done")
        self.assertTrue(payload["dry_run"])
        self.assertEqual(payload["written"], [])
        self.assertEqual(payload["preserved"], [])
        self.assertEqual(list(self.project_root.iterdir()), [])

    def test_existing_constitution_is_preserved(self) -> None:
        constitution_path = self.project_root / "specs" / "constitution.md"
        constitution_path.parent.mkdir()
        constitution_path.write_text("# Project Constitution\n", encoding="utf-8")

        completed, payload = self.run_scaffold()

        self.assertEqual(completed.returncode, 0)
        self.assertEqual(payload["outcome"], "done")
        self.assertEqual(payload["written"], self.expected_feature_paths)
        self.assertEqual(payload["preserved"], ["specs/constitution.md"])
        self.assertEqual(
            constitution_path.read_text(encoding="utf-8"),
            "# Project Constitution\n",
        )

    def test_complete_second_run_returns_clean_skip(self) -> None:
        first_completed, _ = self.run_scaffold()
        self.assertEqual(first_completed.returncode, 0)

        completed, payload = self.run_scaffold()

        self.assertEqual(completed.returncode, 0)
        self.assertEqual(payload["outcome"], "clean-skip")
        self.assertEqual(payload["written"], [])
        self.assertEqual(payload["preserved"], self.expected_paths)

    def test_partial_preexisting_feature_blocks_without_adding_files(self) -> None:
        existing_spec = (
            self.project_root / "specs" / VALID_FEATURE / EXPECTED_FEATURE_FILES[0]
        )
        existing_spec.parent.mkdir(parents=True)
        existing_spec.write_text("user-authored\n", encoding="utf-8")

        completed, payload = self.run_scaffold()

        self.assertEqual(completed.returncode, 2)
        self.assertEqual(payload["outcome"], "blocked")
        self.assertEqual(payload["written"], [])
        self.assertEqual(payload["preserved"], [self.expected_feature_paths[0]])
        self.assertEqual(existing_spec.read_text(encoding="utf-8"), "user-authored\n")
        self.assertFalse((self.project_root / "specs/constitution.md").exists())
        for relative_path in self.expected_feature_paths[1:]:
            with self.subTest(relative_path=relative_path):
                self.assertFalse((self.project_root / relative_path).exists())

    def test_invalid_slugs_are_blocked_without_escaping_project_root(self) -> None:
        absolute_escape = Path("/absolute")
        absolute_existed_before = absolute_escape.exists()

        for invalid_feature in INVALID_FEATURES:
            with self.subTest(feature=invalid_feature):
                completed, payload = self.run_scaffold(feature=invalid_feature)
                self.assertEqual(completed.returncode, 2)
                self.assertEqual(payload["outcome"], "blocked")
                self.assertEqual(payload["feature"], invalid_feature)
                self.assertEqual(payload["written"], [])
                self.assertEqual(payload["preserved"], [])
                self.assertEqual(list(self.project_root.iterdir()), [])

        self.assertFalse((self.sandbox_root / "escape").exists())
        self.assertEqual(absolute_escape.exists(), absolute_existed_before)

    def test_equals_style_feature_is_preserved_in_blocked_json(self) -> None:
        completed = subprocess.run(
            [
                sys.executable,
                str(SCRIPT_PATH),
                "--project-root",
                str(self.project_root),
                "--feature=../escape",
            ],
            cwd=SKILL_ROOT,
            text=True,
            capture_output=True,
            check=False,
        )

        self.assertEqual(completed.returncode, 2)
        self.assertEqual(completed.stderr, "")
        payload = json.loads(completed.stdout)
        self.assertEqual(payload["outcome"], "blocked")
        self.assertEqual(payload["feature"], "../escape")
        self.assertEqual(list(self.project_root.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
