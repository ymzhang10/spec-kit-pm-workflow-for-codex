from pathlib import Path
import unittest


SKILL_ROOT = Path(__file__).resolve().parents[1]


class SkillContractTests(unittest.TestCase):
    def test_frontmatter_and_interface_are_complete(self):
        skill = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
        interface = (SKILL_ROOT / "agents" / "openai.yaml").read_text(encoding="utf-8")

        self.assertIn("name: spec-kit-router", skill)
        self.assertNotIn("TODO", skill)
        self.assertIn("重大", skill)
        self.assertIn("Spec Kit", skill)
        self.assertIn("$spec-kit-router", interface)
        self.assertNotIn("TODO", interface)

    def test_router_declares_automatic_triggers_and_explicit_skips(self):
        content = self._combined_contract()

        for trigger in (
            "多个用户故事",
            "角色",
            "权限",
            "状态机",
            "数据模型",
            "外部契约",
            "高回滚成本",
        ):
            self.assertIn(trigger, content)

        for skip in ("小修复", "Mode A", "Mode C", "不初始化"):
            self.assertIn(skip, content)

        self.assertIn("不要询问", content)
        self.assertIn("是否使用 Spec Kit", content)

    def test_project_state_precedence_prevents_mixed_governance(self):
        content = self._combined_contract()

        self.assertIn(".specify", content)
        self.assertIn("specs/constitution.md", content)
        self.assertIn("legacy", content)
        self.assertIn("mixed", content)
        self.assertIn("partial", content)
        self.assertIn("clean-skip", content)
        self.assertIn("blocked", content)
        self.assertIn("不得混用", content)

    def test_native_flow_is_complete_and_ordered(self):
        content = self._combined_contract()
        steps = (
            "speckit-constitution",
            "speckit-specify",
            "speckit-clarify",
            "speckit-plan",
            "speckit-checklist",
            "speckit-tasks",
            "speckit-analyze",
            "speckit-implement",
        )

        positions = [content.index(step) for step in steps]
        self.assertEqual(positions, sorted(positions))
        self.assertIn("同一任务", content)
        self.assertIn("无需重启", content)

    def test_authority_boundaries_are_explicit(self):
        content = self._combined_contract()

        for boundary in ("敏感", "认证", "付费", "外部写入", "不扩大"):
            self.assertIn(boundary, content)
        self.assertIn("重大歧义", content)
        self.assertIn("暂停", content)

    def test_bootstrap_command_and_structured_outcomes_are_documented(self):
        content = self._combined_contract()

        self.assertIn("scripts/bootstrap_spec_kit.py", content)
        self.assertIn('CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"', content)
        self.assertIn("--dry-run", content)
        self.assertIn("done", content)
        self.assertIn("clean-skip", content)
        self.assertIn("blocked", content)
        self.assertIn("0.12.16", content)
        self.assertIn("离线", content)
        self.assertIn("不访问网络", content)

    def _combined_contract(self) -> str:
        skill = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
        routing = (SKILL_ROOT / "references" / "routing.md").read_text(encoding="utf-8")
        return f"{skill}\n{routing}"


if __name__ == "__main__":
    unittest.main()
