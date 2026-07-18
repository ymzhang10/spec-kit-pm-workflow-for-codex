import re
import unittest
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
REQUIRED_SKILL_REFERENCES = (
    "references/spec-governance.md",
    "scripts/init_mode_b_spec.py",
    "scripts/validate_mode_b_spec.py",
)
REQUIRED_TEMPLATES = (
    "constitution.md",
    "spec.md",
    "clarifications.md",
    "plan.md",
    "tasks.md",
    "analysis.md",
)
AUTHORITY_ORDER = (
    "AGENTS.md > Constitution > spec.md > clarifications.md > plan.md > tasks.md"
)
REQUIRED_TEMPLATE_LINES = {
    "constitution.md": ("# Constitution",),
    "spec.md": (
        "### US-001 User story title",
        "- FR-001 [US-001] Functional requirement",
        "- SC-001 [US-001] Measurable success criterion",
    ),
    "clarifications.md": ("- Q-001 [OPEN] Clarification question",),
    "plan.md": ("## Constitution Check",),
    "tasks.md": (
        "- [ ] T001 [US-001] [FR-001] [IMPLEMENT] `src/example.py`",
        "- [ ] T002 [US-001] [FR-001] [SC-001] [TEST] "
        "`tests/test_example.py::test_case`",
    ),
    "analysis.md": ("structural coverage", "never completion"),
}


class SkillContractTests(unittest.TestCase):
    def read_required_file(self, relative_path: str) -> str:
        path = SKILL_ROOT / relative_path
        self.assertTrue(path.is_file(), f"missing required file: {relative_path}")
        return path.read_text(encoding="utf-8")

    def test_skill_declares_governance_and_script_interfaces(self) -> None:
        skill_text = self.read_required_file("SKILL.md")
        for required_reference in REQUIRED_SKILL_REFERENCES:
            with self.subTest(reference=required_reference):
                self.assertIn(required_reference, skill_text)

    def test_governance_defines_authority_and_analysis_limit(self) -> None:
        governance_text = self.read_required_file("references/spec-governance.md")
        self.assertIn(AUTHORITY_ORDER, governance_text)
        self.assertIn(
            "analysis.md proves only structural coverage and never completion",
            governance_text,
        )

    def test_mode_b_routing_defines_substantial_and_compact_paths(self) -> None:
        routing_text = self.read_required_file("references/mode-routing.md").lower()
        substantial_signals = (
            r"multiple modules(?: or|/) user stories",
            r"roles(?: or|/) permissions",
            r"state transitions",
            r"data models?(?: or|/) contracts",
            r"external writeback",
            r"high rollback cost",
        )
        for signal in substantial_signals:
            with self.subTest(signal=signal):
                self.assertRegex(routing_text, signal)
        self.assertIn("single explicit local fix", routing_text)
        self.assertIn("compact path", routing_text)
        self.assertIn("do not classify from any one signal alone", routing_text)
        self.assertIn("single local bug", routing_text)

    def test_substantial_mode_b_delegates_native_and_preserves_legacy(self) -> None:
        documents = (
            self.read_required_file("SKILL.md")
            + self.read_required_file("references/mode-routing.md")
            + self.read_required_file("references/product-prototype.md")
            + self.read_required_file("references/spec-governance.md")
        )

        self.assertIn("$spec-kit-router", documents)
        self.assertIn(".specify", documents)
        self.assertIn("fresh", documents)
        self.assertIn("native", documents)
        self.assertIn("legacy", documents)
        self.assertIn("specs/constitution.md", documents)
        self.assertIn("不得混用", documents)
        self.assertIn("mixed", documents)

    def test_mode_b_templates_exist_with_stable_line_forms(self) -> None:
        template_root = SKILL_ROOT / "assets" / "mode-b-spec"
        for template_name in REQUIRED_TEMPLATES:
            with self.subTest(template=template_name):
                template_path = template_root / template_name
                self.assertTrue(
                    template_path.is_file(),
                    f"missing required template: {template_name}",
                )
                template_text = template_path.read_text(encoding="utf-8")
                self.assertTrue(template_text.strip(), f"empty template: {template_name}")
                for required_line in REQUIRED_TEMPLATE_LINES[template_name]:
                    self.assertIn(required_line, template_text)

    def test_skill_and_reference_documents_have_no_open_placeholders(self) -> None:
        documents = [SKILL_ROOT / "SKILL.md"]
        documents.extend(sorted((SKILL_ROOT / "references").glob("*.md")))
        forbidden = re.compile(r"\b(?:TBD|TODO)\b", re.IGNORECASE)
        for document in documents:
            with self.subTest(document=document.name):
                match = forbidden.search(document.read_text(encoding="utf-8"))
                self.assertIsNone(match, f"open placeholder in {document}")


if __name__ == "__main__":
    unittest.main()
