from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
REQUIRED_ROOT_FILES = (
    ".gitignore",
    "LICENSE",
    "NOTICE",
    "THIRD_PARTY_NOTICES.md",
)


class RepositoryContractTests(unittest.TestCase):
    def test_required_legal_and_provenance_files_exist(self) -> None:
        for relative in REQUIRED_ROOT_FILES:
            with self.subTest(path=relative):
                self.assertTrue((ROOT / relative).is_file(), relative)

    def test_project_and_upstream_licenses_are_distinguished(self) -> None:
        own_license = (ROOT / "LICENSE").read_text(encoding="utf-8")
        notice = (ROOT / "NOTICE").read_text(encoding="utf-8")
        third_party = (ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")

        self.assertIn("MIT License", own_license)
        self.assertIn("2026 Spec Kit PM Workflow for Codex contributors", own_license)
        self.assertIn("independent community project", notice.lower())
        self.assertIn("github/spec-kit", third_party)
        self.assertIn("v0.13.0", third_party)
        self.assertIn("9a30db484b0876cb7e5a391cf735d59bd968e985", third_party)
        self.assertIn(
            "sha256:f7dbd5e2fe5f16781d2fd9a8cb4d9dbd64fec19af9c02e939f6240020c0e61c1",
            third_party,
        )
        self.assertIn(
            "skills/spec-kit-router/assets/spec-kit-0.13.0/LICENSE",
            third_party,
        )


if __name__ == "__main__":
    unittest.main()
