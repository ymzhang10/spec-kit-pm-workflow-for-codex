from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class DocumentationContractTests(unittest.TestCase):
    def read(self, relative: str) -> str:
        path = ROOT / relative
        self.assertTrue(path.is_file(), relative)
        return path.read_text(encoding="utf-8")

    def test_readmes_explain_hybrid_scope_and_link_core_docs(self) -> None:
        english = self.read("README.md")
        chinese = self.read("README.zh.md")
        for text in (english, chinese):
            self.assertIn("Spec Kit × PM Workflow for Codex", text)
            self.assertIn("pm-workflow-modes", text)
            self.assertIn("spec-kit-router", text)
            self.assertIn("macOS", text)
            self.assertIn("Unverified", text)
            self.assertIn("docs/ARCHITECTURE.md", text)
            self.assertIn("docs/ROUTING.md", text)
        self.assertIn("docs/COMPARISON.md", english)
        self.assertIn("independent community", english.lower())
        self.assertIn("## Why you might need it", english)
        self.assertIn("## What it can do", english)
        self.assertIn("**In one sentence:", english)
        self.assertGreaterEqual(english.count("?"), 4)
        for label in (
            "Core scope",
            "Best fit",
            "Main strengths",
            "Main costs",
            "Automation boundary",
        ):
            self.assertIn(label, english)
        self.assertIn("docs/COMPARISON.zh.md", chinese)
        self.assertIn("独立社区", chinese)
        self.assertIn("面向 Codex 的 Spec Kit × PM 混合工作流", chinese)
        self.assertIn("需要深度规格时自动进入 Spec Kit，不需要时保持轻量", chinese)
        self.assertIn("## 为什么需要它", chinese)
        self.assertIn("## 它能做什么", chinese)
        self.assertIn("**一句话：", chinese)
        self.assertGreaterEqual(chinese.count("？"), 4)
        for label in ("核心范围", "最适场景", "主要优势", "主要代价", "自动化边界"):
            self.assertIn(label, chinese)

    def test_architecture_and_routing_preserve_single_authority(self) -> None:
        architecture = self.read("docs/ARCHITECTURE.md")
        routing = self.read("docs/ROUTING.md")
        combined = architecture + routing
        self.assertIn("Two-Layer Conditional Workflow", combined)
        self.assertIn("task control plane", combined)
        self.assertIn("Spec Kit execution engine", combined)
        self.assertIn(".specify", combined)
        self.assertIn("specs/constitution.md", combined)
        self.assertIn("partial", combined)
        self.assertIn("mixed", combined)
        self.assertIn("blocked", combined)

    def test_public_copy_avoids_unverified_marketing_claims(self) -> None:
        text = "\n".join(
            self.read(path)
            for path in ("README.md", "README.zh.md", "docs/ARCHITECTURE.md", "docs/ROUTING.md")
        )
        for forbidden in (
            "zero human intervention",
            "guarantees quality",
            "works for every project",
            "零人工干预",
            "保证项目质量",
            "适用于所有项目",
        ):
            self.assertNotIn(forbidden, text)


if __name__ == "__main__":
    unittest.main()
