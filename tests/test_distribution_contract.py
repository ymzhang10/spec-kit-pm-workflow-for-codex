from pathlib import Path
import subprocess
import sys
import unittest
import uuid


ROOT = Path(__file__).resolve().parents[1]
PM_ROOT = ROOT / "skills" / "pm-workflow-modes"
PM_REQUIRED_FILES = {
    "SKILL.md",
    "agents/openai.yaml",
    "assets/mode-b-spec/analysis.md",
    "assets/mode-b-spec/clarifications.md",
    "assets/mode-b-spec/constitution.md",
    "assets/mode-b-spec/plan.md",
    "assets/mode-b-spec/spec.md",
    "assets/mode-b-spec/tasks.md",
    "references/mode-routing.md",
    "references/product-prototype.md",
    "references/research-report.md",
    "references/spec-governance.md",
    "scripts/init_mode_b_spec.py",
    "scripts/validate_mode_b_spec.py",
    "tests/__init__.py",
    "tests/test_init_mode_b_spec.py",
    "tests/test_skill_contract.py",
    "tests/test_validate_mode_b_spec.py",
}
ROUTER_ROOT = ROOT / "skills" / "spec-kit-router"
ROUTER_REQUIRED_TOP_FILES = {
    "SKILL.md",
    "agents/openai.yaml",
    "assets/spec-kit-0.12.16/LICENSE",
    "assets/spec-kit-0.12.16/manifest.json",
    "references/routing.md",
    "scripts/bootstrap_spec_kit.py",
    "tests/test_bootstrap_spec_kit.py",
    "tests/test_skill_contract.py",
    "tests/test_vendored_assets.py",
}
PYTHON_RUNTIME_CACHE_SUFFIXES = {".pyc", ".pyo"}


def distribution_files(root: Path) -> tuple[Path, ...]:
    files = []
    for path in root.rglob("*"):
        relative = path.relative_to(root)
        if (
            "__pycache__" in relative.parts
            or path.suffix in PYTHON_RUNTIME_CACHE_SUFFIXES
        ):
            continue
        if path.is_file() or path.is_symlink():
            files.append(path)
    return tuple(files)


def relative_files(root: Path) -> set[str]:
    return {
        path.relative_to(root).as_posix()
        for path in distribution_files(root)
    }


class DistributionContractTests(unittest.TestCase):
    def test_python_runtime_caches_do_not_break_distribution_contracts(self) -> None:
        created_directories = []
        sentinels = []
        try:
            for skill_root in (PM_ROOT, ROUTER_ROOT):
                cache_directory = skill_root / "__pycache__"
                try:
                    cache_directory.mkdir()
                except FileExistsError:
                    self.assertTrue(cache_directory.is_dir())
                    self.assertFalse(cache_directory.is_symlink())
                else:
                    created_directories.append(cache_directory)

                sentinel = (
                    cache_directory
                    / f"distribution-contract-{uuid.uuid4().hex}.pyc"
                )
                with sentinel.open("xb") as handle:
                    handle.write(b"\x00\xffpython-runtime-cache\x80")
                sentinels.append(sentinel)

            subprocess_targets = {
                "pm": (
                    "tests.test_distribution_contract.DistributionContractTests."
                    "test_pm_distribution_matches_public_whitelist",
                ),
                "router": (
                    "tests.test_distribution_contract.DistributionContractTests."
                    "test_router_distribution_preserves_all_source_files",
                    "tests.test_distribution_contract.DistributionContractTests."
                    "test_router_documented_command_supports_codex_home",
                ),
            }
            for distribution, targets in subprocess_targets.items():
                with self.subTest(distribution=distribution):
                    result = subprocess.run(
                        [sys.executable, "-B", "-m", "unittest", "-v", *targets],
                        cwd=ROOT,
                        check=False,
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(
                        result.returncode,
                        0,
                        result.stdout + result.stderr,
                    )
        finally:
            for sentinel in sentinels:
                sentinel.unlink(missing_ok=True)
            for directory in reversed(created_directories):
                try:
                    directory.rmdir()
                except OSError:
                    pass

    def test_pm_distribution_matches_public_whitelist(self) -> None:
        self.assertEqual(relative_files(PM_ROOT), PM_REQUIRED_FILES)

    def test_regular_untracked_file_remains_a_distribution_error(self) -> None:
        sentinel = PM_ROOT / f"distribution-contract-{uuid.uuid4().hex}.txt"
        try:
            with sentinel.open("x", encoding="utf-8") as handle:
                handle.write("ordinary untracked distribution file\n")
            result = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    "-m",
                    "unittest",
                    "-v",
                    "tests.test_distribution_contract.DistributionContractTests."
                    "test_pm_distribution_matches_public_whitelist",
                ],
                cwd=ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            output = result.stdout + result.stderr
            self.assertNotEqual(result.returncode, 0, output)
            self.assertIn(sentinel.name, output)
        finally:
            sentinel.unlink(missing_ok=True)

    def test_pm_distribution_is_generalized(self) -> None:
        documents = [PM_ROOT / "SKILL.md"]
        documents.extend(sorted((PM_ROOT / "references").glob("*.md")))
        text = "\n".join(path.read_text(encoding="utf-8") for path in documents)
        for forbidden in (
            "/" + "Users" + "/",
            "Hermes" + "Quant" + " close/premarket automation",
            "global AGENTS rules",
        ):
            with self.subTest(token=forbidden):
                self.assertNotIn(forbidden, text)
        self.assertIn("task control plane", text)
        self.assertIn("applicable AGENTS.md rules", text)

    def test_router_distribution_preserves_all_source_files(self) -> None:
        files = relative_files(ROUTER_ROOT)
        self.assertEqual(len(files), 37)
        self.assertTrue(ROUTER_REQUIRED_TOP_FILES.issubset(files))
        asset_files = {
            item
            for item in files
            if item.startswith("assets/spec-kit-0.12.16/project/")
        }
        self.assertEqual(len(asset_files), 28)

    def test_router_documented_command_supports_codex_home(self) -> None:
        skill = (ROUTER_ROOT / "SKILL.md").read_text(encoding="utf-8")
        routing = (ROUTER_ROOT / "references" / "routing.md").read_text(
            encoding="utf-8"
        )
        for document in (skill, routing):
            self.assertIn('CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"', document)
            self.assertIn(
                '"$CODEX_HOME/skills/spec-kit-router/scripts/bootstrap_spec_kit.py"',
                document,
            )
            self.assertNotIn(
                '"$HOME/.codex/skills/spec-kit-router/scripts/bootstrap_spec_kit.py"',
                document,
            )
        public_source = "\n".join(
            path.read_text(encoding="utf-8")
            for path in distribution_files(ROUTER_ROOT)
            if "assets/spec-kit-0.12.16" not in path.as_posix()
        )
        for forbidden in (
            "/" + "Users" + "/",
            "/" + "home" + "/",
            "ym" + "zhang",
            "codex" + "-usage-overlay",
        ):
            self.assertNotIn(forbidden, public_source)


if __name__ == "__main__":
    unittest.main()
