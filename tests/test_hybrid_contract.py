from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SNIPPET = ROOT / "examples" / "AGENTS.spec-kit-pm-workflow.md"
EXPECTED_INTERFACES = {
    "pm-workflow-modes": """interface:
  display_name: "PM 工作模式（任务控制层）"
  short_description: "为 Mode A/B/C 选路，并将重大 Mode B 安全交给 Spec Kit"
  default_prompt: "Use $pm-workflow-modes to route the task and delegate substantial Mode B work to $spec-kit-router."
""",
    "spec-kit-router": """interface:
  display_name: "Spec Kit 路由（Spec Kit 执行层）"
  short_description: "将重大 Mode B 安全接入固定版原生 Spec Kit，并阻断冲突状态"
  default_prompt: "Use $spec-kit-router to conditionally bootstrap or resume native Spec Kit after PM workflow framing."
""",
}


class HybridContractTests(unittest.TestCase):
    def test_agents_snippet_routes_once_through_both_layers(self) -> None:
        text = SNIPPET.read_text(encoding="utf-8")
        canonical_mode_b_route = (
            "For substantial Mode B product, process, or software construction"
            "（即“重大 Mode B”任务）, use `$spec-kit-router` after PM impact "
            "and state/acceptance framing; do not wait for the user to mention "
            "Spec Kit."
        )
        canonical_authority_boundary = (
            "Native `.specify` and legacy `specs/constitution.md` are authorities "
            "that **不得混用**. States classified as `partial`, `mixed`, or "
            "`unsupported` block instead of being silently repaired or migrated."
        )
        self.assertIn("Workflow Mode Routing", text)
        self.assertIn("Spec Kit × PM Hybrid Workflow Routing", text)
        self.assertIn("$pm-workflow-modes", text)
        self.assertIn("$spec-kit-router", text)
        self.assertIn("重大 Mode B", text)
        self.assertIn("Mode A", text)
        self.assertIn("Mode C", text)
        self.assertIn("不得混用", text)
        self.assertIn("partial", text)
        self.assertIn("mixed", text)
        self.assertIn("不扩大", text)
        self.assertIn(canonical_mode_b_route, text)
        self.assertIn(canonical_authority_boundary, text)
        self.assertNotIn("substantial（", text)
        self.assertNotIn(". partial,", text)

    def test_ui_metadata_preserves_ids_and_describes_both_layers(self) -> None:
        pm = (
            ROOT / "skills" / "pm-workflow-modes" / "agents" / "openai.yaml"
        ).read_text(encoding="utf-8")
        router = (
            ROOT / "skills" / "spec-kit-router" / "agents" / "openai.yaml"
        ).read_text(encoding="utf-8")
        self.assertIn("$pm-workflow-modes", pm)
        self.assertIn("任务控制层", pm)
        self.assertIn("$spec-kit-router", router)
        self.assertIn("Spec Kit 执行层", router)

    def test_both_skills_have_repository_owned_structure_validation(self) -> None:
        for name in ("pm-workflow-modes", "spec-kit-router"):
            with self.subTest(skill=name):
                root = ROOT / "skills" / name
                skill = (root / "SKILL.md").read_text(encoding="utf-8")
                lines = skill.splitlines()
                self.assertEqual(lines[0], "---")
                self.assertEqual(lines.count("---"), 2)
                closing = lines[1:].index("---") + 1
                self.assertEqual(closing, 3)
                fields = {}
                for line in lines[1:closing]:
                    key, separator, value = line.partition(":")
                    self.assertEqual(separator, ":")
                    self.assertTrue(value.strip())
                    self.assertNotIn(key, fields)
                    fields[key] = value.strip()
                self.assertEqual(set(fields), {"name", "description"})
                self.assertEqual(fields["name"], name)
                self.assertLessEqual(len(fields["description"]), 1024)

                interface = (root / "agents" / "openai.yaml").read_text(
                    encoding="utf-8"
                )
                self.assertEqual(interface.strip(), EXPECTED_INTERFACES[name].strip())


if __name__ == "__main__":
    unittest.main()
