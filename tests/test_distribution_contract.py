from pathlib import Path
import unittest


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


def relative_files(root: Path) -> set[str]:
    return {
        path.relative_to(root).as_posix()
        for path in root.rglob("*")
        if path.is_file() or path.is_symlink()
    }


class DistributionContractTests(unittest.TestCase):
    def test_pm_distribution_matches_public_whitelist(self) -> None:
        self.assertEqual(relative_files(PM_ROOT), PM_REQUIRED_FILES)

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
            for path in ROUTER_ROOT.rglob("*")
            if path.is_file() and "assets/spec-kit-0.12.16" not in path.as_posix()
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
