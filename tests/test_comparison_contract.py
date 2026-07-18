from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
ENGLISH_DIMENSIONS = (
    "Project principles",
    "Product specification",
    "Clarification",
    "Technical planning",
    "Task decomposition",
    "Requirements traceability",
    "Automatic validation",
    "TDD",
    "Subagents and review",
    "Privacy and external writes",
    "Rollback and publishing",
    "Small-task cost",
    "Cross-agent portability",
    "Local maturity",
)
CHINESE_DIMENSIONS = (
    "项目原则",
    "产品规格",
    "独立澄清",
    "技术计划",
    "任务拆解",
    "需求追踪",
    "自动验证",
    "TDD",
    "子代理与审查",
    "隐私与外部写入",
    "回滚与发布",
    "小任务成本",
    "跨 Agent 可移植性",
    "本机成熟度",
)
ENGLISH_ADDITIONAL_DIMENSIONS = (
    "Task type and scale routing",
    "Legacy compatibility",
    "Error recovery",
    "Learning cost",
    "Upstream upgrade cost",
    "Misrouting risk",
)
CHINESE_ADDITIONAL_DIMENSIONS = (
    "任务类型与规模路由",
    "legacy 兼容",
    "错误恢复",
    "学习成本",
    "上游升级成本",
    "误路由风险",
)


class ComparisonContractTests(unittest.TestCase):
    def read(self, relative: str) -> str:
        path = ROOT / relative
        self.assertTrue(path.is_file(), relative)
        return path.read_text(encoding="utf-8")

    def test_bilingual_reports_cover_all_dimensions_and_evidence_types(self) -> None:
        english = self.read("docs/COMPARISON.md")
        chinese = self.read("docs/COMPARISON.zh.md")
        for dimension in ENGLISH_DIMENSIONS:
            self.assertIn(dimension, english)
        for dimension in CHINESE_DIMENSIONS:
            self.assertIn(dimension, chinese)
        for label in ("Observed", "Assessment", "Policy", "Unverified"):
            self.assertIn(label, english)
            self.assertIn(label, chinese)

    def test_reports_cover_additional_dimensions_and_both_sides_tradeoffs(self) -> None:
        english = self.read("docs/COMPARISON.md")
        chinese = self.read("docs/COMPARISON.zh.md")
        for token in ENGLISH_ADDITIONAL_DIMENSIONS + (
            "requirements IDs",
            "clarify / checklist / analyze",
            "research / data model / contracts",
            "checklist is not implementation verification",
            "converge is not completion proof",
            "not a safety sandbox",
            "compact path",
            "honest status",
            "fresh verification",
            "manual traceability",
            "structure validator",
        ):
            self.assertIn(token, english)
        for token in CHINESE_ADDITIONAL_DIMENSIONS + (
            "需求编号",
            "checklist 不是实现验证",
            "converge 不是完成证明",
            "不是安全沙箱",
            "紧凑路径",
            "诚实状态",
            "新鲜验证",
            "人工追踪",
            "结构 validator",
        ):
            self.assertIn(token, chinese)

    def test_reports_distinguish_bundled_and_compatible_capabilities(self) -> None:
        combined = self.read("docs/COMPARISON.md") + self.read(
            "docs/COMPARISON.zh.md"
        )
        self.assertIn("Superpowers", combined)
        self.assertIn("not bundled", combined)
        self.assertIn("不随仓库分发", combined)
        self.assertIn("v0.12.16", combined)
        self.assertIn("historical baseline", combined)
        self.assertIn("历史基线", combined)
        self.assertIn("https://github.com/github/spec-kit", combined)
        self.assertIn("Verified on: 2026-07-17", combined)

    def test_adr_records_decision_alternatives_and_consequences(self) -> None:
        adr = self.read("docs/decisions/0001-adopt-hybrid-workflow.md")
        for heading in (
            "## Context",
            "## Decision",
            "## Alternatives rejected",
            "## Positive consequences",
            "## Negative consequences",
            "## Safety invariants",
        ):
            self.assertIn(heading, adr)
        self.assertIn("control plane", adr)
        self.assertIn("execution engine", adr)
        self.assertIn("not replace", adr)
        self.assertIn("native", adr)
        self.assertIn("legacy", adr)


if __name__ == "__main__":
    unittest.main()
