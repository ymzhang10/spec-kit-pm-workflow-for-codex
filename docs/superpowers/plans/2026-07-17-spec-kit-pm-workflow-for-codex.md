# Spec Kit × PM Workflow for Codex Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a public-safe, bilingual Codex community repository that distributes `pm-workflow-modes` and `spec-kit-router` as a two-layer conditional workflow, preserves pinned GitHub Spec Kit `v0.12.16` assets, and documents the full comparison and hybrid decision.

**Architecture:** `pm-workflow-modes` is the outer task-control plane for Mode A/B/C and product-governance framing. `spec-kit-router` is the inner native Spec Kit bridge and project-state gate; only substantial fresh/native Mode B work reaches the pinned project-local `speckit-*` lifecycle, while legacy remains authoritative and partial/mixed states block. Repository-local tests, a standard-library public-safety validator, and one shell entrypoint prove packaging, provenance, routing, installation, and documentation contracts.

**Tech Stack:** Markdown, YAML, Bash, Python 3.10+ standard library, `unittest`, GitHub Actions, Git.

## Global Constraints

- Public product name: **Spec Kit × PM Workflow for Codex**.
- Repository slug: `spec-kit-pm-workflow-for-codex`.
- Keep skill identifiers exactly `pm-workflow-modes` and `spec-kit-router`.
- Initial vendored upstream version: GitHub Spec Kit `v0.12.16`, source commit `7cd8953696ac0b31cadafda9e0da059192674c60`.
- Copy the vendored `skills/spec-kit-router/assets/spec-kit-0.12.16/` tree byte-for-byte and preserve its upstream LICENSE, 28-file manifest, hashes, and file modes.
- Never publish absolute user-home paths, usernames, memories, sessions, backups, logs, credentials, unrelated skills, or the source PM skill's historical internal implementation plan.
- The repository itself uses only Python 3.10+ standard-library code; no runtime package installation is required for validation.
- `AGENTS.md` installation is merge-only: back up the user's file, never overwrite it automatically.
- Native `.specify` and legacy `specs/constitution.md` are mutually exclusive authorities; partial, mixed, and unsupported states block.
- “Conditional automatic routing” does not authorize installation, authentication, payment, external writes, deployment, sensitive-data processing, or irreversible migration.
- Superpowers is compatible but not bundled; do not present its TDD/review behavior as repository-owned functionality.
- No GitHub remote creation, first push, or Release publication is part of this plan without a separate explicit approval.
- Every task ends with focused tests and a local commit on `codex/public-repo-design` or a later `codex/*` task branch.
- Before Task 1, require `git status --short` to be empty at the committed design/plan baseline; if not, checkpoint or stop before implementing so later task-scoped staging assertions remain meaningful.
- Before every task commit, stage only the task's declared files, run `git diff --cached --check`, and inspect `git diff --cached --stat`; do not rely on `git diff --check` to inspect untracked files.

## Source and Target Map

At execution time define sources without embedding a personal absolute path:

```bash
SOURCE_CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
PM_SOURCE="$SOURCE_CODEX_HOME/skills/pm-workflow-modes"
ROUTER_SOURCE="$SOURCE_CODEX_HOME/skills/spec-kit-router"
PM_TARGET="skills/pm-workflow-modes"
ROUTER_TARGET="skills/spec-kit-router"
```

Copy exactly these source groups:

- PM: `SKILL.md`, `agents/`, `assets/`, `references/`, `scripts/`, `tests/` — 18 files total.
- Router: `SKILL.md`, `agents/`, `assets/`, `references/`, `scripts/`, `tests/` — 37 files total.
- Exclude `pm-workflow-modes/docs/superpowers/plans/2026-07-16-mode-b-spec-governance.md` and all generated caches/logs.
- Preserve `0755` on the five vendored `.specify/scripts/bash/*.sh`; all copied source files otherwise remain `0644`.
- The repository Shell entrypoints `scripts/install.sh`, `scripts/validate.sh`, and `scripts/run_acceptance_case.sh` are also `0755`.

---

### Task 1: Establish the public repository and provenance contract

**Files:**
- Create: `.gitignore`
- Create: `LICENSE`
- Create: `NOTICE`
- Create: `THIRD_PARTY_NOTICES.md`
- Create: `tests/__init__.py`
- Create: `tests/test_repository_contract.py`

**Interfaces:**
- Consumes: approved design at `docs/superpowers/specs/2026-07-17-spec-kit-pm-workflow-for-codex-design.md`.
- Produces: root legal/provenance contract and `ROOT` constant reused conceptually by later repository tests.

- [ ] **Step 1: Write the failing root contract test**

Create `tests/test_repository_contract.py` with:

```python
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
        self.assertIn("v0.12.16", third_party)
        self.assertIn("7cd8953696ac0b31cadafda9e0da059192674c60", third_party)
        self.assertIn(
            "sha256:080ff703ad4e20ae200432a288d94becfc4e037c7d1fb66f99aa8b61c5635a74",
            third_party,
        )
        self.assertIn(
            "skills/spec-kit-router/assets/spec-kit-0.12.16/LICENSE",
            third_party,
        )


if __name__ == "__main__":
    unittest.main()
```

Create `tests/__init__.py` in the same RED step so dotted `unittest` imports resolve this repository's tests package rather than an unrelated installed package:

```python
"""Public repository contract tests."""
```

- [ ] **Step 2: Run the test and verify the missing-file failure**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_repository_contract -v
```

Expected: FAIL in `test_required_legal_and_provenance_files_exist`, naming `.gitignore`, `LICENSE`, `NOTICE`, or `THIRD_PARTY_NOTICES.md` as missing.

- [ ] **Step 3: Add the exact public baseline files**

Create `.gitignore` with:

```gitignore
.DS_Store
__pycache__/
*.py[cod]
.pytest_cache/
.coverage
coverage.xml
*.log
*~
.spec-kit-router-bootstrap.lock
.spec-kit-router-stage-*/
```

Create `LICENSE` with:

```text
MIT License

Copyright (c) 2026 Spec Kit PM Workflow for Codex contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

Create `NOTICE` with:

```text
Spec Kit × PM Workflow for Codex is an independent community project.
It is not affiliated with or endorsed by GitHub or OpenAI.

The repository includes original routing, documentation, and validation work,
plus unmodified vendored assets from github/spec-kit v0.12.16. See
THIRD_PARTY_NOTICES.md and the license stored beside those assets.
```

Create `THIRD_PARTY_NOTICES.md` with:

```markdown
# Third-Party Notices

## github/spec-kit

- Source: https://github.com/github/spec-kit
- Version/tag: `v0.12.16`
- Source commit: `7cd8953696ac0b31cadafda9e0da059192674c60`
- Bundle digest: `sha256:080ff703ad4e20ae200432a288d94becfc4e037c7d1fb66f99aa8b61c5635a74`
- Bundled path: `skills/spec-kit-router/assets/spec-kit-0.12.16/`
- License: MIT; preserved at `skills/spec-kit-router/assets/spec-kit-0.12.16/LICENSE`
- Modification status: the vendored bundle is distributed without byte-level modifications

The repository-level `LICENSE` covers original community-integration code and
documentation. It does not replace the upstream license stored with the
vendored Spec Kit assets.
```

- [ ] **Step 4: Run the root contract test**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_repository_contract -v
```

Expected: 2 tests PASS.

- [ ] **Step 5: Commit the public baseline**

```bash
git add .gitignore LICENSE NOTICE THIRD_PARTY_NOTICES.md \
  tests/__init__.py tests/test_repository_contract.py
git commit -m "chore: establish public repository baseline"
```

### Task 2: Distribute and generalize `pm-workflow-modes`

**Files:**
- Create: `tests/test_distribution_contract.py`
- Create: `skills/pm-workflow-modes/SKILL.md`
- Create: `skills/pm-workflow-modes/agents/openai.yaml`
- Create: `skills/pm-workflow-modes/assets/mode-b-spec/*.md`
- Create: `skills/pm-workflow-modes/references/*.md`
- Create: `skills/pm-workflow-modes/scripts/*.py`
- Create: `skills/pm-workflow-modes/tests/*.py`
- Modify: `skills/pm-workflow-modes/SKILL.md`
- Modify: `skills/pm-workflow-modes/references/mode-routing.md`

**Interfaces:**
- Consumes: local source directory `${CODEX_HOME:-$HOME/.codex}/skills/pm-workflow-modes`.
- Produces: public `skills/pm-workflow-modes/` with exactly 18 whitelisted source files and no historical internal plan.

- [ ] **Step 1: Add a failing PM distribution contract**

Append to `tests/test_distribution_contract.py` as a new file:

```python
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


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the PM contract and verify the missing-tree failure**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_distribution_contract -v
```

Expected: FAIL because `skills/pm-workflow-modes/` is missing or its file set is empty.

- [ ] **Step 3: Copy only the PM whitelist**

Run from the repository root:

```bash
SOURCE_CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
PM_SOURCE="$SOURCE_CODEX_HOME/skills/pm-workflow-modes"
PM_TARGET="skills/pm-workflow-modes"
mkdir -p "$PM_TARGET"
rsync -a "$PM_SOURCE/SKILL.md" "$PM_TARGET/SKILL.md"
for directory in agents assets references scripts tests; do
  rsync -a "$PM_SOURCE/$directory/" "$PM_TARGET/$directory/"
done
find "$PM_TARGET" -type d -name __pycache__ -prune -exec rm -rf {} +
find "$PM_TARGET" -type f \( -name '*.pyc' -o -name '.DS_Store' \) -delete
```

Expected: `find "$PM_TARGET" -type f | wc -l` prints `18`; no `docs/` directory exists below `PM_TARGET`.

- [ ] **Step 4: Generalize the PM control-plane wording**

Apply these exact edits:

```diff
--- a/skills/pm-workflow-modes/SKILL.md
+++ b/skills/pm-workflow-modes/SKILL.md
@@
 # PM Workflow Modes

 Use this skill to choose the right working mode before acting, then produce the right planning, implementation, or report artifacts.
+In Spec Kit × PM Workflow for Codex, this skill is the outer task control plane; it decides when substantial Mode B work should delegate to `$spec-kit-router`.
@@
-- Keep Mode A aligned with the global AGENTS rules: real workflow first when safe, exact errors, no secret leakage, and honest `done / partial / clean-skip / blocked` outcomes.
+- Keep Mode A aligned with applicable AGENTS.md rules: real workflow first when safe, exact errors, no secret leakage, and honest `done / partial / clean-skip / blocked` outcomes.
```

In `skills/pm-workflow-modes/references/mode-routing.md`, replace the first machine-specific Mode A scheduling example with this complete generic line:

```markdown
Examples: scheduled data refresh or daily reporting automation, invoice import/export, local backup/restore, migration checks, draft dry-runs.
```

- [ ] **Step 5: Run the PM source tests and public contract**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover \
  -s skills/pm-workflow-modes/tests -p 'test_*.py' -v
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_distribution_contract -v
```

Expected: PM suite reports `Ran 34 tests ... OK`; distribution contract reports 2 tests PASS.

- [ ] **Step 6: Commit the PM distribution**

```bash
git add skills/pm-workflow-modes tests/test_distribution_contract.py
git commit -m "feat: distribute PM workflow control plane"
```

### Task 3: Distribute and generalize `spec-kit-router`

**Files:**
- Modify: `tests/test_distribution_contract.py`
- Create: `skills/spec-kit-router/SKILL.md`
- Create: `skills/spec-kit-router/agents/openai.yaml`
- Create: `skills/spec-kit-router/assets/spec-kit-0.12.16/**`
- Create: `skills/spec-kit-router/references/routing.md`
- Create: `skills/spec-kit-router/scripts/bootstrap_spec_kit.py`
- Create: `skills/spec-kit-router/tests/*.py`
- Modify: `skills/spec-kit-router/SKILL.md`
- Modify: `skills/spec-kit-router/references/routing.md`
- Modify: `skills/spec-kit-router/tests/test_skill_contract.py`
- Modify: `skills/spec-kit-router/tests/test_vendored_assets.py`

**Interfaces:**
- Consumes: local source directory `${CODEX_HOME:-$HOME/.codex}/skills/spec-kit-router`.
- Produces: public `skills/spec-kit-router/` with exactly 37 files, a byte-identical 28-file upstream bundle, and a `CODEX_HOME`-portable documented command.

- [ ] **Step 1: Extend the distribution test for the Router**

Add below the PM constants and tests in `tests/test_distribution_contract.py`:

```python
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
```

Add these methods to `DistributionContractTests`:

```python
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
```

- [ ] **Step 2: Run the Router contract and verify failure**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_distribution_contract -v
```

Expected: PM tests pass; Router tests FAIL because the Router tree is absent.

- [ ] **Step 3: Copy the complete Router source tree**

Run:

```bash
SOURCE_CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
ROUTER_SOURCE="$SOURCE_CODEX_HOME/skills/spec-kit-router"
ROUTER_TARGET="skills/spec-kit-router"
mkdir -p "$ROUTER_TARGET"
rsync -a "$ROUTER_SOURCE/SKILL.md" "$ROUTER_TARGET/SKILL.md"
for directory in agents assets references scripts tests; do
  rsync -a "$ROUTER_SOURCE/$directory/" "$ROUTER_TARGET/$directory/"
done
find "$ROUTER_TARGET" -type d -name __pycache__ -prune -exec rm -rf {} +
find "$ROUTER_TARGET" -type f \( -name '*.pyc' -o -name '.DS_Store' \) -delete
```

Expected: `find "$ROUTER_TARGET" -type f | wc -l` prints `37`; hidden `.agents` and `.specify` directories are present.

- [ ] **Step 4: Make documented Router commands portable without touching vendored assets**

Apply the same replacement in `skills/spec-kit-router/SKILL.md` and `skills/spec-kit-router/references/routing.md`:

```diff
-python3 "$HOME/.codex/skills/spec-kit-router/scripts/bootstrap_spec_kit.py" \
-  "$PROJECT_ROOT"
+CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
+python3 "$CODEX_HOME/skills/spec-kit-router/scripts/bootstrap_spec_kit.py" \
+  "$PROJECT_ROOT"
```

Add this assertion to `skills/spec-kit-router/tests/test_skill_contract.py` inside `test_bootstrap_command_and_structured_outcomes_are_documented`:

```python
        self.assertIn('CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"', content)
```

Replace the machine-specific forbidden tuple in `skills/spec-kit-router/tests/test_vendored_assets.py` with generic private-state checks that do not publish a username or unrelated skill name:

```python
        forbidden = (
            "/" + "Users" + "/",
            "/" + "home" + "/",
            ".codex/" + "memories/",
            ".codex/" + "sessions/",
        )
```

Do not edit any file below `skills/spec-kit-router/assets/spec-kit-0.12.16/`.

- [ ] **Step 5: Run Router, asset, and distribution tests**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover \
  -s skills/spec-kit-router/tests -p 'test_*.py' -v
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_distribution_contract -v
for script in skills/spec-kit-router/assets/spec-kit-0.12.16/project/.specify/scripts/bash/*.sh; do
  bash -n "$script"
done
```

Expected: Router suite reports `Ran 42 tests ... OK`; distribution contract reports 4 tests PASS; all five individual `bash -n` invocations exit 0 with no output.

- [ ] **Step 6: Verify vendored modes are preserved**

Run:

```bash
git add skills/spec-kit-router tests/test_distribution_contract.py
git ls-files --stage skills/pm-workflow-modes skills/spec-kit-router | awk '
  BEGIN {
    executable_pattern = "^skills/spec-kit-router/assets/spec-kit-0[.]12[.]16/project/[.]specify/scripts/bash/[^/]+[.]sh$"
  }
  {
    total += 1
    if ($1 == "100755" &&
        $4 ~ executable_pattern) {
      executable += 1
    } else if ($1 == "100644") {
      regular += 1
    } else {
      print "unexpected index mode: " $0 > "/dev/stderr"
      invalid += 1
    }
  }
  END {
    if (total != 55 || executable != 5 || regular != 50 || invalid != 0) exit 1
  }
'
git ls-files --stage skills/spec-kit-router/assets/spec-kit-0.12.16/project/.specify/scripts/bash
```

Expected: the AWK assertion exits 0 for exactly 55 skill files—five allowed vendored Shell scripts at `100755` and all other 50 files at `100644`; the final listing visibly shows the five executable entries.

- [ ] **Step 7: Commit the Router distribution**

```bash
git commit -m "feat: distribute conditional Spec Kit bridge"
```

### Task 4: Add the combined activation contract and public skill metadata

**Files:**
- Create: `examples/AGENTS.spec-kit-pm-workflow.md`
- Create: `tests/test_hybrid_contract.py`
- Modify: `skills/pm-workflow-modes/agents/openai.yaml`
- Modify: `skills/spec-kit-router/agents/openai.yaml`

**Interfaces:**
- Consumes: both public skill identifiers and their existing routing contracts.
- Produces: one merge-only global activation snippet and UI metadata that presents both skills as first-class but intentionally asymmetric control-plane and inner-gate layers.

- [ ] **Step 1: Write the failing hybrid contract**

Create `tests/test_hybrid_contract.py`:

```python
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
```

- [ ] **Step 2: Run the hybrid contract and verify failure**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_hybrid_contract -v
```

Expected: FAIL because `examples/AGENTS.spec-kit-pm-workflow.md` is missing and UI metadata lacks the new layer wording.

- [ ] **Step 3: Create the exact merge-only AGENTS snippet**

Create `examples/AGENTS.spec-kit-pm-workflow.md`:

```markdown
## Workflow Mode Routing

- Use `$pm-workflow-modes` once for each new non-simple logical task that needs work-mode selection.
- Mode A runs and verifies existing operations or automations.
- Mode B frames goals, impact, roles, permissions, state, data boundaries, and acceptance.
- Mode C researches or evaluates sources, separates fact from inference, and reports comparison limits.
- Small explicit fixes may use the compact path after inspection.

## Spec Kit × PM Hybrid Workflow Routing

- For substantial Mode B product, process, or software construction（即“重大 Mode B”任务）, use `$spec-kit-router` after PM impact and state/acceptance framing; do not wait for the user to mention Spec Kit.
- Strong signals include multiple modules or user stories, roles or permissions, state transitions, data models or external contracts, external writeback, high rollback cost, or major restructuring.
- Mode A, Mode C, and small explicit Mode B fixes do not initialize `.specify`.
- Complete native projects resume; fresh projects bootstrap pinned native assets; legacy projects with only `specs/constitution.md` remain legacy.
- Native `.specify` and legacy `specs/constitution.md` are authorities that **不得混用**. States classified as `partial`, `mixed`, or `unsupported` block instead of being silently repaired or migrated.
- Conditional routing does not expand authorization（不扩大授权）for installation, authentication, payment, sensitive data, external writes, deployment, or irreversible changes.
```

- [ ] **Step 4: Update both UI metadata files**

Replace `skills/pm-workflow-modes/agents/openai.yaml` with:

```yaml
interface:
  display_name: "PM 工作模式（任务控制层）"
  short_description: "为 Mode A/B/C 选路，并将重大 Mode B 安全交给 Spec Kit"
  default_prompt: "Use $pm-workflow-modes to route the task and delegate substantial Mode B work to $spec-kit-router."
```

Replace `skills/spec-kit-router/agents/openai.yaml` with:

```yaml
interface:
  display_name: "Spec Kit 路由（Spec Kit 执行层）"
  short_description: "将重大 Mode B 安全接入固定版原生 Spec Kit，并阻断冲突状态"
  default_prompt: "Use $spec-kit-router to conditionally bootstrap or resume native Spec Kit after PM workflow framing."
```

- [ ] **Step 5: Run hybrid and source skill tests**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_hybrid_contract -v
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover \
  -s skills/pm-workflow-modes/tests -p 'test_*.py' -q
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover \
  -s skills/spec-kit-router/tests -p 'test_*.py' -q
```

Expected: hybrid contract reports 3 tests PASS; PM reports 34 tests OK; Router reports 42 tests OK. This repository-owned structure contract is mandatory on every platform; the external Codex `quick_validate.py` check added later is supplemental only.

- [ ] **Step 6: Commit the activation contract**

```bash
git add examples/AGENTS.spec-kit-pm-workflow.md tests/test_hybrid_contract.py \
  skills/pm-workflow-modes/agents/openai.yaml \
  skills/spec-kit-router/agents/openai.yaml
git commit -m "feat: add two-layer activation contract"
```

### Task 5: Write the bilingual entry documentation and architecture

**Files:**
- Create: `README.md`
- Create: `README.zh.md`
- Create: `docs/ARCHITECTURE.md`
- Create: `docs/ROUTING.md`
- Create: `tests/test_documentation_contract.py`

**Interfaces:**
- Consumes: the hybrid activation snippet and both skill contracts.
- Produces: public first-contact documentation, stable architecture terminology, and route tables linked by later documents.

- [ ] **Step 1: Write the failing documentation contract**

Create `tests/test_documentation_contract.py`:

```python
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
```

- [ ] **Step 2: Run the documentation contract and verify failure**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_documentation_contract -v
```

Expected: FAIL because the four public documents are missing.

- [ ] **Step 3: Write `README.md` with this exact section order and core copy**

Use these headings and opening text, then write each listed section with the specified concrete content:

```markdown
# Spec Kit × PM Workflow for Codex

> Use native Spec Kit when deep specification governance is valuable; stay lightweight when it is not.

[中文说明](README.zh.md)

An independent community workflow for Codex that combines PM-style task routing and product governance with conditional, safety-gated execution of native GitHub Spec Kit. It is not affiliated with or endorsed by GitHub or OpenAI.

## Why this hybrid exists

Spec Kit is strongest at connecting durable specification artifacts. PM Workflow Modes is strongest at deciding which kind of work is being requested and how much governance it needs. This repository combines those layers instead of forcing every task into one workflow.

## Comparison at a glance

## How the two layers work

## Quick decision table

## What is included

## What is not included

## Installation

See [Installation](docs/INSTALLATION.md).

## Architecture and routing

See [Architecture](docs/ARCHITECTURE.md), [Routing](docs/ROUTING.md), and the full [Comparison](docs/COMPARISON.md).

## Safety and authority boundaries

## Validation

## License and attribution
```

Under `Comparison at a glance`, include the approved five-row table with columns `Dimension`, `GitHub Spec Kit`, `PM Workflow Modes`, and `Hybrid responsibility`; its rows are `Core scope`, `Best fit`, `Main strengths`, `Main costs`, and `Automation boundary`. Under `Quick decision table`, include Mode A, Mode C, small Mode B, substantial fresh/native Mode B, legacy Mode B, and partial/mixed/unsupported rows with their exact routes. Under `What is included`, name both skill directories, the pinned `v0.12.16` bundle, AGENTS snippet, tests, and validation scripts. Under `What is not included`, name Superpowers, user project rules, automatic global-file overwrite, external-write permission, and GitHub/OpenAI endorsement. Under `Validation`, state that the initial observed local platform is macOS and that Linux remains `Unverified` until a real CI run is recorded; a configured matrix is not itself execution evidence.

- [ ] **Step 4: Write `README.zh.md` as the complete Chinese counterpart**

Use the same section order, link the comparison section to `docs/COMPARISON.zh.md`, and use this opening:

```markdown
# Spec Kit × PM Workflow for Codex

> 需要深度规格时自动进入 Spec Kit，不需要时保持轻量。

[English](README.md)

这是一个面向 Codex 的独立社区工作流：PM Workflow Modes 负责按任务类型、影响和风险选路，Spec Kit Router 将重大 fresh/native Mode B 安全交给固定版本的原生 GitHub Spec Kit。本项目不隶属于 GitHub 或 OpenAI，也未获其背书。
```

Immediately identify the Chinese public name as `面向 Codex 的 Spec Kit × PM 混合工作流`. Translate every English section rather than linking English-only prose. The comparison summary must contain the five Chinese row labels `核心范围`, `最适场景`, `主要优势`, `主要代价`, and `自动化边界`, with content equivalent to the approved design table. Preserve the macOS-observed/Linux-`Unverified` distinction. Keep identifiers, commands, paths, statuses, and evidence labels unchanged.

- [ ] **Step 5: Write `docs/ARCHITECTURE.md`**

Use these exact sections:

```markdown
# Architecture

## Two-Layer Conditional Workflow
## Layer 1: PM task control plane
## Layer 2: Spec Kit execution engine and state gate
## Activation through AGENTS.md
## Native and legacy authority model
## Compatible but unbundled execution safeguards
## Data and file flow
## Failure containment
## Version and provenance boundaries
```

The data-flow section must describe `AGENTS.md → $pm-workflow-modes → $spec-kit-router → project-local speckit-*`; the authority section must state that `.specify` and `specs/constitution.md` never coexist as accepted authorities; the compatibility section must state that Superpowers is not bundled.

- [ ] **Step 6: Write `docs/ROUTING.md`**

Use these exact sections and stable result vocabulary:

```markdown
# Routing Reference

## Task-mode decision
## Substantial Mode B signals
## Project-state decision
## Result JSON vocabulary
## Resume-point selection
## Authorization pause points
## Blocked-state recovery
## Scenario examples
```

Include `done / native / bootstrap`, `clean-skip / native / resume`, `clean-skip / legacy / use-legacy`, and `blocked`. Include examples for Mode A, Mode C, small Mode B, fresh, native, legacy, partial, mixed, and unsupported states. State that recovery never silently deletes, fills, or migrates user files.

- [ ] **Step 7: Run documentation and hybrid contracts**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest \
  tests.test_documentation_contract tests.test_hybrid_contract -v
```

Expected: 6 tests PASS.

- [ ] **Step 8: Commit the entry documentation**

```bash
git add README.md README.zh.md docs/ARCHITECTURE.md docs/ROUTING.md \
  tests/test_documentation_contract.py
git commit -m "docs: explain hybrid architecture and routing"
```

### Task 6: Publish the full bilingual comparison and hybrid ADR

**Files:**
- Create: `docs/COMPARISON.md`
- Create: `docs/COMPARISON.zh.md`
- Create: `docs/decisions/0001-adopt-hybrid-workflow.md`
- Create: `tests/test_comparison_contract.py`

**Interfaces:**
- Consumes: the approved 14-dimension comparison baseline and the current architecture/routing contracts.
- Produces: a canonical evidence-tagged explanation of strengths, limitations, before/after differences, and the “integrate, do not replace” decision.

- [ ] **Step 1: Write the failing comparison contract**

Create `tests/test_comparison_contract.py`:

```python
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
```

- [ ] **Step 2: Run the comparison contract and verify failure**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_comparison_contract -v
```

Expected: FAIL because both comparison files and the ADR are missing.

- [ ] **Step 3: Write the canonical English comparison**

Before authoring, perform a fresh read-only check of the official `github/spec-kit` tag/release, README/workflow documentation, current Codex integration evidence, and any time-sensitive public issue claim used in the report. Record the exact official URLs, observed values, and access date in the Sources section. If the live official source cannot be checked, label the affected claim `Unverified` and prevent a verified-release claim; do not reuse the date as if a live check occurred.

Create `docs/COMPARISON.md` with these exact sections:

```markdown
# Native Spec Kit, PM/Codex Baseline, and the Hybrid Workflow

## Scope, versions, and evidence labels
## What each system is designed to solve
## Full capability comparison
## Native Spec Kit strengths
## Native Spec Kit limitations
## PM/Codex baseline strengths
## PM/Codex baseline limitations
## Before and after integration
## Strengths and costs of the hybrid itself
## Scenario routing matrix
## Adoption and replacement conclusion
## Sources and verification date
```

State in the opening that the Spec Kit column is pinned to `v0.12.16`; the historical baseline includes `AGENTS.md`, `pm-workflow-modes`, optional Superpowers, and project rules; the distributed repository includes only the two skills, pinned assets, examples, documentation, and validation. Define the four evidence labels exactly:

```markdown
- **Observed:** directly supported by source, official documentation, tests, or a recorded run.
- **Assessment:** a reasoned trade-off or maintenance-cost judgment.
- **Policy:** a deliberate routing, safety, or compatibility rule of this project.
- **Unverified:** not yet proven across the stated platform, version, or real-project boundary.
```

Use this 14-row matrix as the content baseline:

| Dimension | Native Spec Kit | Historical PM/Codex baseline | Hybrid outcome | Evidence |
|---|---|---|---|---|
| Project principles | Dedicated Constitution | Principles distributed across AGENTS and project documents | Global safety remains above a project Constitution | Observed / Policy |
| Product specification | Fixed templates with user stories, FRs, and success criteria | PM framing plus dated design specifications | Substantial fresh/native Mode B uses native specification artifacts | Observed |
| Clarification | Dedicated clarify phase | Mostly conversation and brainstorming | Native major work gains a durable clarification phase | Observed |
| Technical planning | Research, data model, contracts, and plan artifacts | Exact files, commands, tests, and expected outcomes | Specification planning and execution planning remain distinct | Assessment / Policy |
| Task decomposition | Story ownership, phases, and parallel markers | Small TDD-oriented steps, file paths, commits, and reviewer gates | Native tasks feed the existing execution discipline without becoming completion proof | Assessment / Policy |
| Requirements traceability | Unified artifact chain plus semantic analysis | More manual review and project-specific evidence | Native analysis improves coverage; tests still prove implementation | Observed / Policy |
| Automatic validation | File and semantic consistency checks | Fresh tests, builds, runtime checks, and exact status reporting | Both are required and are not treated as equivalent | Policy |
| TDD | Tests may depend on the project specification | Strong RED/GREEN behavior when compatible execution skills are installed | This repository preserves user rules but does not bundle Superpowers | Observed / Policy |
| Subagents and review | Workflow and fan-out mechanisms | Previously verified task-level review packages in the historical baseline | Compatible review tools remain optional and not bundled | Observed |
| Privacy and external writes | General workflow boundaries | Explicit local-only, confirmation, readback, and sensitive-data rules | Conditional routing never expands authorization | Policy |
| Rollback and publishing | Not a complete release-safety system | Checkpoint, save, ruleset, and publication gates in the historical baseline | Repository docs preserve the boundary but do not bundle personal release rules | Observed / Policy |
| Small-task cost | Full SDD can be heavy for narrow work | Mode routing keeps small fixes lightweight | Mode A, Mode C, and small Mode B bypass Spec Kit | Assessment / Policy |
| Cross-agent portability | Standard project-local artifacts and multiple integrations | More Codex-local and project-specific | Pinned native assets improve portability while PM routing remains Codex-oriented | Assessment |
| Local maturity | Upstream project is mature; this exact community package is separate | Historical local workflow has real execution evidence | Router/bootstrap passed locally; copied public package remains Unverified until its own acceptance suite passes | Observed / Unverified |

After the 14-row matrix, add the six explicit dimensions `Task type and scale routing`, `Legacy compatibility`, `Error recovery`, `Learning cost`, `Upstream upgrade cost`, and `Misrouting risk`. Under strengths and limitations, preserve every finding from the approved design and use the tested phrases for requirements IDs, `clarify / checklist / analyze`, `research / data model / contracts`, checklist/converge limits, safety-sandbox limits, compact path, honest status, fresh verification, manual traceability, and structure-validator limits. Under “Before and after integration,” include the five-row before/gap/after table from the design. Under “Sources,” link official upstream documents, repository-relative skill files/tests, and record `Verified on: 2026-07-17` for initial publication research; never call time-sensitive issue status permanent. Because both comparison files live under `docs/`, repository links must use paths such as `../skills/...` and `../tests/...`; do not use root-relative `/skills/...` or incorrectly resolve `skills/...` from the docs directory.

- [ ] **Step 4: Write the complete Chinese comparison**

Create `docs/COMPARISON.zh.md` with the same sections, evidence labels, 14 rows, all six additional dimensions, both systems' complete strengths/limitations, conclusions, and source links. Use Chinese prose but keep `Observed`, `Assessment`, `Policy`, `Unverified`, identifiers, paths, versions, status frames, and commands unchanged. The core conclusion must be:

```markdown
> Spec Kit 更擅长让规格相互关联；PM Workflow Modes 更擅长判断何时需要深度规格，并让计划之后的执行、验证和交付保持可靠。
```

Explicitly state `Superpowers 可兼容，但不随仓库分发` and distinguish the historical baseline from the package's actual contents.

- [ ] **Step 5: Write the hybrid architecture decision record**

Create `docs/decisions/0001-adopt-hybrid-workflow.md` with:

```markdown
# ADR 0001: Adopt a Hybrid PM Control Plane and Native Spec Kit Engine

- Status: Accepted
- Date: 2026-07-17

## Context

Native Spec Kit provides a durable, portable specification lifecycle. The existing PM/Codex baseline provides task-mode selection, product framing, operational honesty, and compatibility with stronger local execution safeguards. They solve different layers of the problem.

## Decision

Use PM Workflow Modes as the task control plane. Use Spec Kit Router as the state gate that hands only substantial fresh/native Mode B work to the pinned native Spec Kit execution engine. Preserve legacy authority and block partial, mixed, or unsupported states. Integrate the orchestration layers; do not replace either system or mix specification authorities.

## Alternatives rejected

- Replace the PM/Codex baseline with Spec Kit: rejected because Spec Kit does not own every operational, privacy, rollback, or fresh-verification guard.
- Run both systems without routing: rejected because it creates competing specifications, plans, and implementation entrypoints.
- Force Spec Kit for every task: rejected because Mode A, Mode C, and small Mode B work do not justify the full artifact cost.
- Reimplement Spec Kit locally: rejected because it increases maintenance cost and loses upstream compatibility.

## Positive consequences

- Deep specification governance is applied when impact and risk justify it.
- Small and operational work remains lightweight.
- Native project artifacts remain portable and attributable to upstream Spec Kit.
- Existing authorization and completion-proof rules remain enforceable.

## Negative consequences

- Two skills, a pinned upstream bundle, and more documentation/tests must be maintained.
- Semantic task classification can still misroute edge cases.
- Upstream upgrades require provenance, behavior, and compatibility review.
- Legacy projects need an explicit migration decision rather than silent conversion.

## Safety invariants

- Native `.specify` and legacy `specs/constitution.md` never coexist as accepted authorities.
- Conditional automatic routing never expands authorization.
- Semantic or structural analysis never substitutes for implementation verification.
- Superpowers and personal project rules are compatible but not bundled.
```

- [ ] **Step 6: Run comparison and documentation tests**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest \
  tests.test_comparison_contract tests.test_documentation_contract -v
```

Expected: 7 tests PASS.

- [ ] **Step 7: Commit the comparison and decision evidence**

```bash
git add docs/COMPARISON.md docs/COMPARISON.zh.md \
  docs/decisions/0001-adopt-hybrid-workflow.md \
  tests/test_comparison_contract.py
git commit -m "docs: preserve workflow comparison and hybrid decision"
```

### Task 7: Add installation, migration, contribution, security, and publishing guidance

**Files:**
- Create: `docs/INSTALLATION.md`
- Create: `docs/MIGRATION.md`
- Create: `docs/PUBLISHING.zh.md`
- Create: `CHANGELOG.md`
- Create: `CONTRIBUTING.md`
- Create: `SECURITY.md`
- Create: `scripts/install.sh`
- Create: `tests/test_operational_docs_contract.py`

**Interfaces:**
- Consumes: stable skill paths, `CODEX_HOME`-portable Router command, route statuses, and root legal notices.
- Produces: a fail-closed, backup-first two-skill installer plus a manual lifecycle for AGENTS merging, validating, disabling, migrating, contributing, and preparing—but not automatically performing—a public release.

- [ ] **Step 1: Write the failing operational-document contract**

Create `tests/test_operational_docs_contract.py`:

```python
from pathlib import Path
import os
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class OperationalDocsContractTests(unittest.TestCase):
    def read(self, relative: str) -> str:
        path = ROOT / relative
        self.assertTrue(path.is_file(), relative)
        return path.read_text(encoding="utf-8")

    def test_installation_is_backup_first_and_merge_only(self) -> None:
        text = self.read("docs/INSTALLATION.md")
        installer = self.read("scripts/install.sh")
        self.assertIn('CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"', text)
        self.assertIn("AGENTS.md.backup", text)
        self.assertIn("BACKUP_ROOT=", text)
        self.assertIn('bash scripts/install.sh --codex-home "$CODEX_HOME"', text)
        self.assertIn("merge", text.lower())
        self.assertIn("do not overwrite", text.lower())
        self.assertIn("bash scripts/validate.sh", text)
        for token in (
            "set -euo pipefail",
            "mktemp -d",
            "trap 'rollback $?" ,
            "rsync -a",
            '[[ ! -e "$target" ]]',
            '[[ ! -e "$target" && -e "$backup" ]]',
        ):
            self.assertIn(token, installer)
        self.assertTrue(os.access(ROOT / "scripts" / "install.sh", os.X_OK))

    def test_install_script_rolls_back_a_partial_copy(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            codex_home = root / "codex-home"
            skills = codex_home / "skills"
            skills.mkdir(parents=True)
            for name in ("pm-workflow-modes", "spec-kit-router"):
                old = skills / name
                old.mkdir()
                (old / "previous-user-install.txt").write_text(
                    f"previous {name}\n", encoding="utf-8"
                )

            fake_bin = root / "bin"
            fake_bin.mkdir()
            fake_rsync = fake_bin / "rsync"
            fake_rsync.write_text(
                "#!/usr/bin/env bash\nmkdir -p \"$3\"\n"
                "printf partial > \"$3/partial.txt\"\nexit 23\n",
                encoding="utf-8",
            )
            fake_rsync.chmod(0o755)
            env = os.environ.copy()
            env["PATH"] = f"{fake_bin}{os.pathsep}{env['PATH']}"
            completed = subprocess.run(
                [
                    "bash",
                    str(ROOT / "scripts" / "install.sh"),
                    "--codex-home",
                    str(codex_home),
                ],
                cwd=ROOT,
                env=env,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(completed.returncode, 0)
            for name in ("pm-workflow-modes", "spec-kit-router"):
                restored = skills / name
                self.assertEqual(
                    (restored / "previous-user-install.txt").read_text(
                        encoding="utf-8"
                    ),
                    f"previous {name}\n",
                )
                self.assertFalse((restored / "partial.txt").exists())

    def test_install_script_backs_up_then_installs_clean_copies(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            codex_home = Path(temp_dir) / "codex-home"
            skills = codex_home / "skills"
            skills.mkdir(parents=True)
            for name in ("pm-workflow-modes", "spec-kit-router"):
                old = skills / name
                old.mkdir()
                (old / "previous-user-install.txt").write_text(
                    "previous\n", encoding="utf-8"
                )
            completed = subprocess.run(
                [
                    "bash",
                    str(ROOT / "scripts" / "install.sh"),
                    "--codex-home",
                    str(codex_home),
                ],
                cwd=ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            backup_line = next(
                line for line in completed.stdout.splitlines()
                if line.startswith("BACKUP_ROOT=")
            )
            backup_root = Path(backup_line.split("=", 1)[1])
            for name in ("pm-workflow-modes", "spec-kit-router"):
                self.assertTrue((skills / name / "SKILL.md").is_file())
                self.assertFalse(
                    (skills / name / "previous-user-install.txt").exists()
                )
                self.assertTrue(
                    (backup_root / name / "previous-user-install.txt").is_file()
                )

    def test_migration_preserves_native_and_legacy_authority(self) -> None:
        text = self.read("docs/MIGRATION.md")
        for token in ("fresh", "native", "legacy", "partial", "mixed", "unsupported"):
            self.assertIn(token, text)
        self.assertIn("do not silently", text.lower())
        self.assertIn("specs/constitution.md", text)
        self.assertIn(".specify", text)
        for token in (
            "Upgrading the pinned Spec Kit bundle",
            "source_tag",
            "source_commit",
            "bundle_digest",
            "license_sha256",
            "git ls-remote --tags",
            "bash scripts/validate.sh",
        ):
            self.assertIn(token, text)

    def test_repository_governance_documents_exist(self) -> None:
        for path in (
            "CHANGELOG.md",
            "CONTRIBUTING.md",
            "SECURITY.md",
            "docs/PUBLISHING.zh.md",
        ):
            self.assertTrue((ROOT / path).is_file(), path)
        self.assertIn("Unreleased", self.read("CHANGELOG.md"))
        self.assertIn("responsible disclosure", self.read("SECURITY.md").lower())
        self.assertIn("首次", self.read("docs/PUBLISHING.zh.md"))
        self.assertIn("明确确认", self.read("docs/PUBLISHING.zh.md"))
        self.assertIn("时效性来源复核", self.read("docs/PUBLISHING.zh.md"))
        self.assertIn("核查日期", self.read("docs/PUBLISHING.zh.md"))


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the operational-document contract and verify failure**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_operational_docs_contract -v
```

Expected: FAIL because the lifecycle and governance documents are missing.

- [ ] **Step 3: Write `docs/INSTALLATION.md` with exact safe commands**

Create `scripts/install.sh` first. It installs only the two skill directories; it never edits `AGENTS.md`. Use Bash 3-compatible marker files rather than associative arrays so the same rollback path works on macOS and Linux:

```bash
#!/usr/bin/env bash
set -euo pipefail
umask 077

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
if [[ ${1:-} == "--codex-home" && $# -eq 2 ]]; then
  CODEX_HOME=$2
elif [[ $# -ne 0 ]]; then
  echo "usage: install.sh [--codex-home PATH]" >&2
  exit 64
fi

NAMES="pm-workflow-modes spec-kit-router"
for name in $NAMES; do
  [[ -f "$ROOT/skills/$name/SKILL.md" ]]
done
mkdir -p "$CODEX_HOME" "$CODEX_HOME/skills" "$CODEX_HOME/backups"
for path in "$CODEX_HOME" "$CODEX_HOME/skills" "$CODEX_HOME/backups"; do
  [[ ! -L "$path" ]]
done
BACKUP_ROOT="$(mktemp -d "$CODEX_HOME/backups/spec-kit-pm-workflow-XXXXXXXX")"

rollback() {
  status=${1:-1}
  trap - ERR INT TERM
  set +e
  rollback_failed=0
  for name in $NAMES; do
    target="$CODEX_HOME/skills/$name"
    backup="$BACKUP_ROOT/$name"
    if [[ -f "$BACKUP_ROOT/.had-$name" && -e "$backup" ]]; then
      if [[ -e "$target" ]]; then
        mv "$target" "$BACKUP_ROOT/failed-new-$name" || rollback_failed=1
      fi
      if [[ ! -e "$target" && -e "$backup" ]]; then
        mv "$backup" "$target" || rollback_failed=1
      else
        rollback_failed=1
      fi
    elif [[ -f "$BACKUP_ROOT/.absent-$name" && -e "$target" ]]; then
      mv "$target" "$BACKUP_ROOT/failed-new-$name" || rollback_failed=1
    fi
  done
  if [[ $rollback_failed -ne 0 ]]; then
    echo "INSTALL_STATUS=blocked rollback_failed BACKUP_ROOT=$BACKUP_ROOT" >&2
    exit 70
  fi
  echo "INSTALL_STATUS=rolled-back BACKUP_ROOT=$BACKUP_ROOT" >&2
  exit "$status"
}
trap 'rollback $?' ERR
trap 'rollback 130' INT
trap 'rollback 143' TERM

for name in $NAMES; do
  target="$CODEX_HOME/skills/$name"
  [[ ! -L "$target" ]]
  if [[ -e "$target" ]]; then
    touch "$BACKUP_ROOT/.had-$name"
  else
    touch "$BACKUP_ROOT/.absent-$name"
  fi
done

for name in $NAMES; do
  target="$CODEX_HOME/skills/$name"
  backup="$BACKUP_ROOT/$name"
  if [[ -f "$BACKUP_ROOT/.had-$name" ]]; then
    mv "$target" "$backup"
    [[ ! -e "$target" && -e "$backup" ]]
  fi
done

for name in $NAMES; do
  source="$ROOT/skills/$name"
  target="$CODEX_HOME/skills/$name"
  [[ ! -e "$target" ]]
  rsync -a "$source/" "$target/"
  [[ -f "$target/SKILL.md" ]]
done

trap - ERR INT TERM
echo "INSTALL_STATUS=done"
echo "BACKUP_ROOT=$BACKUP_ROOT"
```

Run `chmod 0755 scripts/install.sh`. Then write `docs/INSTALLATION.md` with sections `Requirements`, `Validate before installing`, `Back up existing skill installs`, `Back up AGENTS.md`, `Install both skills`, `Merge the activation snippet`, `Refresh Codex discovery`, `Smoke test`, `Disable or uninstall`, and `Restore`. The skill backup must occur before either destination is changed, and installation must start from absent destinations so `rsync` cannot merge stale files. The operator-facing command is:

```bash
CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
bash scripts/validate.sh
bash scripts/install.sh --codex-home "$CODEX_HOME"
```

For an existing global file, document this backup command before a manual merge:

```bash
CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
cp -p "$CODEX_HOME/AGENTS.md" \
  "$CODEX_HOME/AGENTS.md.backup-$(date +%Y%m%d%H%M%S)"
```

State in bold: **Merge `examples/AGENTS.spec-kit-pm-workflow.md`; do not overwrite the user's AGENTS.md.** Show that successful output contains `BACKUP_ROOT=<unique local backup directory>` and record the actual value in the operator's handoff. Explain that any backup/copy failure triggers the script's tested rollback; if a later smoke test fails, move the new skill directories aside, restore any same-named skill directories from `BACKUP_ROOT`, and restore the timestamped AGENTS backup. For disabling, move each installed skill into a user-chosen backup directory rather than deleting generated project `.specify`, `.agents`, or `specs/` content. Never use `rsync` into an existing same-named destination and never delete a prior installation before its backup is verified.

- [ ] **Step 4: Write migration and publishing guidance**

`docs/MIGRATION.md` must include a state table:

| State | Detection | Allowed action | Prohibited action |
|---|---|---|---|
| fresh | no native or legacy markers | bootstrap pinned native assets | implicit Git initialization |
| native | complete `.specify` and `speckit-*` tree | resume first unfinished stage | overwrite user artifacts |
| legacy | only `specs/constitution.md` | continue legacy governance | silent conversion to native |
| partial | incomplete native markers | block and list conflicts | auto-fill or delete |
| mixed | native and legacy authorities coexist | block and ask for an explicit authority decision | choose automatically |
| unsupported | complete non-Codex integration | preserve and report | switch integration automatically |

`docs/PUBLISHING.zh.md` must define: local validation; outgoing-range review; secrets/PII/large-file scan; upstream license and manifest check; repository-name availability recheck; a `时效性来源复核` gate that records official source URLs, observed values, and `核查日期`; first repository creation and first push require explicit confirmation; Release and community-submission steps are separate external writes. A failed or unavailable live source recheck leaves affected compatibility/issue claims `Unverified` and blocks the verified-release label. Do not include a command that creates or pushes a remote repository as an automatic step.

Add an `Upgrading the pinned Spec Kit bundle` section to `docs/MIGRATION.md`. It must require an explicitly selected upstream tag, a clean temporary checkout, and a live official-ref check such as `git ls-remote --tags https://github.com/github/spec-kit.git`; record `source_tag`, resolved `source_commit`, tag object when applicable, generated pilot commit, `license_sha256`, every file hash/mode, and `bundle_digest` in the new manifest. Replace the vendored directory only as a complete new versioned directory, preserve the upstream LICENSE, update `THIRD_PARTY_NOTICES.md`, and rerun all source, manifest, bootstrap, install, documentation, and public-safety gates with `bash scripts/validate.sh`. State that an upgrade never rewrites existing project-local `.specify` assets and that a tag lookup, asset generation, or hash mismatch blocks the release.

In `docs/PUBLISHING.zh.md`, make the PII/large-file/private-marker check executable by documenting `PUBLIC_REPO_PRIVATE_MARKERS` as a comma-separated, non-printed input to `bash scripts/validate.sh`; require the operator to include known local usernames and internal project markers in that variable before final outgoing-range review.

- [ ] **Step 5: Write repository governance documents**

Create `CHANGELOG.md`:

```markdown
# Changelog

All notable changes are recorded here. This project follows semantic versioning after its first public release.

## Unreleased

- Prepare the initial public distribution of the two-layer conditional workflow.
```

Create `CONTRIBUTING.md` with sections `Scope`, `Development setup`, `Run validation`, `Upstream asset policy`, `Documentation evidence labels`, and `Pull requests`. Require `bash scripts/validate.sh`, prohibit edits inside the vendored bundle except through a documented upstream-version update, and require comparison claims to use `Observed`, `Assessment`, `Policy`, or `Unverified`.

Create `SECURITY.md` with sections `Supported versions`, `Responsible disclosure`, `Do not include secrets`, `Security boundaries`, and `Vendored assets`. Ask reporters to use GitHub private vulnerability reporting when available and otherwise contact the repository owner through a non-public channel listed in the repository profile; explicitly tell them not to open a public issue containing a secret or sensitive project data.

- [ ] **Step 6: Run operational and existing documentation contracts**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest \
  tests.test_operational_docs_contract tests.test_documentation_contract -v
```

Expected: 8 tests PASS.

- [ ] **Step 7: Commit lifecycle guidance**

```bash
git add scripts/install.sh docs/INSTALLATION.md docs/MIGRATION.md docs/PUBLISHING.zh.md \
  CHANGELOG.md CONTRIBUTING.md SECURITY.md \
  tests/test_operational_docs_contract.py
git commit -m "docs: add safe installation and publishing lifecycle"
```

### Task 8: Add the deterministic public-repository validator

**Files:**
- Create: `scripts/__init__.py`
- Create: `scripts/validate_public_repo.py`
- Create: `tests/test_validate_public_repo.py`

**Interfaces:**
- Consumes: repository paths, legal/provenance files, skill distributions, documentation, and expected executable modes.
- Produces: `validate_repository(root: Path, required_paths: tuple[str, ...] = REQUIRED_PATHS, executable_paths: tuple[str, ...] = EXECUTABLE_PATHS, forbidden_markers: tuple[str, ...] = (), max_file_bytes: int = MAX_PUBLIC_FILE_BYTES) -> list[Finding]` and a redacted single JSON CLI frame with exit `0` for `ok`, `2` for `blocked`.

- [ ] **Step 1: Write failing validator unit tests**

Create `tests/test_validate_public_repo.py`:

```python
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from scripts.validate_public_repo import validate_repository


ROOT = Path(__file__).resolve().parents[1]


class PublicRepositoryValidatorTests(unittest.TestCase):
    def test_missing_required_paths_are_reported_without_file_contents(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            findings = validate_repository(Path(temp_dir), executable_paths=())
        self.assertTrue(findings)
        self.assertTrue(all(item.code == "missing_required_path" for item in findings))
        self.assertNotIn("secret", "\n".join(item.detail for item in findings).lower())

    def test_absolute_home_and_token_patterns_are_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            content = (
                "/" + "Users" + "/sample/private.txt\n"
                + "github" + "_pat_" + "A" * 24
            )
            (root / "unsafe.txt").write_text(content, encoding="utf-8")
            findings = validate_repository(root, required_paths=(), executable_paths=())
        codes = {item.code for item in findings}
        self.assertIn("forbidden_content", codes)
        details = "\n".join(item.detail for item in findings)
        self.assertNotIn("sample/private", details)
        self.assertNotIn("A" * 24, details)

    def test_generated_files_and_symlinks_are_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / ".DS_Store").write_text("metadata", encoding="utf-8")
            (root / ".spec-kit-router-bootstrap.lock").write_text(
                "lock", encoding="utf-8"
            )
            (root / ".spec-kit-router-stage-test").mkdir()
            (root / "trailing.txt").write_text("value \n", encoding="utf-8")
            target = root / "target.txt"
            target.write_text("safe", encoding="utf-8")
            link = root / "link.txt"
            try:
                os.symlink(target, link)
            except OSError:
                link = None
            findings = validate_repository(root, required_paths=(), executable_paths=())
        codes = {item.code for item in findings}
        self.assertIn("forbidden_generated_path", codes)
        self.assertIn("trailing_whitespace", codes)
        if link is not None:
            self.assertIn("symlink_not_allowed", codes)

    def test_broken_relative_markdown_link_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "README.md").write_text(
                "[Missing](docs/missing.md)\n", encoding="utf-8"
            )
            findings = validate_repository(root, required_paths=(), executable_paths=())
        self.assertIn("broken_relative_link", {item.code for item in findings})

    def test_custom_private_marker_and_email_are_redacted(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            private_marker = "private" + "-operator"
            content = "person" + "@" + "example.invalid\n"
            (root / f"{private_marker}-notes.txt").write_text(
                content, encoding="utf-8"
            )
            findings = validate_repository(
                root,
                required_paths=(),
                executable_paths=(),
                forbidden_markers=(private_marker,),
            )
            codes = {item.code for item in findings}
            self.assertIn("forbidden_private_marker", codes)
            self.assertIn("forbidden_content", codes)
            serialized = "\n".join(f"{item.path}:{item.detail}" for item in findings)
            self.assertNotIn(private_marker, serialized)
            self.assertNotIn("person" + "@" + "example.invalid", serialized)

            completed = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts" / "validate_public_repo.py"),
                    "--root",
                    str(root),
                    "--forbid-marker",
                    private_marker,
                ],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(completed.returncode, 2)
            self.assertEqual(completed.stderr, "")
            self.assertNotIn(private_marker, completed.stdout)

    def test_sensitive_required_executable_and_filename_paths_are_redacted(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            private_marker = "private" + "-operator"
            email_name = "person" + "@" + "example.invalid.txt"
            (root / email_name).write_bytes(b"")
            findings = validate_repository(
                root,
                required_paths=(f"required-{private_marker}.txt",),
                executable_paths=(f"bin/{private_marker}-tool",),
                forbidden_markers=(private_marker,),
            )
        codes = {item.code for item in findings}
        self.assertIn("forbidden_content", codes)
        self.assertIn("missing_required_path", codes)
        self.assertIn("missing_executable_path", codes)
        serialized = "\n".join(f"{item.path}:{item.detail}" for item in findings)
        self.assertNotIn(private_marker, serialized)
        self.assertNotIn("person" + "@" + "example.invalid", serialized)

    def test_oversized_public_file_is_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "oversized.bin").write_bytes(b"x" * 33)
            with mock.patch.object(
                Path,
                "read_bytes",
                side_effect=AssertionError("oversized file must not be read"),
            ):
                findings = validate_repository(
                    root,
                    required_paths=(),
                    executable_paths=(),
                    max_file_bytes=32,
                )
        self.assertIn("oversized_public_file", {item.code for item in findings})

    def test_cli_emits_one_json_frame_for_the_real_repository(self) -> None:
        completed = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts" / "validate_public_repo.py"),
                "--root",
                str(ROOT),
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(completed.stderr, "")
        payload = json.loads(completed.stdout)
        self.assertIn(payload["status"], {"ok", "blocked"})
        self.assertEqual(payload["root"], ".")
        self.assertEqual(completed.returncode, 0 if payload["status"] == "ok" else 2)
        self.assertEqual(payload["finding_count"], len(payload["findings"]))


if __name__ == "__main__":
    unittest.main()
```

Create `scripts/__init__.py` in the same RED step to prevent an unrelated installed `scripts` package from shadowing this repository:

```python
"""Repository validation entrypoints."""
```

- [ ] **Step 2: Run the tests and verify import failure**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_validate_public_repo -v
```

Expected: ERROR with `ModuleNotFoundError: No module named 'scripts.validate_public_repo'`.

- [ ] **Step 3: Implement the standard-library validator**

Create `scripts/validate_public_repo.py`:

```python
#!/usr/bin/env python3
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import re
import stat
from typing import Iterable


REQUIRED_PATHS = (
    "README.md",
    "README.zh.md",
    "LICENSE",
    "NOTICE",
    "THIRD_PARTY_NOTICES.md",
    "CHANGELOG.md",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "docs/INSTALLATION.md",
    "docs/ARCHITECTURE.md",
    "docs/ROUTING.md",
    "docs/COMPARISON.md",
    "docs/COMPARISON.zh.md",
    "docs/MIGRATION.md",
    "docs/PUBLISHING.zh.md",
    "docs/decisions/0001-adopt-hybrid-workflow.md",
    "examples/AGENTS.spec-kit-pm-workflow.md",
    "scripts/install.sh",
    "skills/pm-workflow-modes/SKILL.md",
    "skills/spec-kit-router/SKILL.md",
    "skills/spec-kit-router/assets/spec-kit-0.12.16/LICENSE",
    "skills/spec-kit-router/assets/spec-kit-0.12.16/manifest.json",
)
EXECUTABLE_PATHS = tuple(
    "skills/spec-kit-router/assets/spec-kit-0.12.16/project/.specify/scripts/bash/"
    + name
    for name in (
        "check-prerequisites.sh",
        "common.sh",
        "create-new-feature.sh",
        "setup-plan.sh",
        "setup-tasks.sh",
    )
)
EXECUTABLE_PATHS += ("scripts/install.sh",)
EXCLUDED_PARTS = {".git"}
FORBIDDEN_TOP_LEVEL = {".codex", ".system", "backups", "memories", "sessions"}
FORBIDDEN_GENERATED_PARTS = {
    "__pycache__",
    ".pytest_cache",
    "backups",
    "memories",
    "sessions",
}
FORBIDDEN_GENERATED_NAMES = {
    ".DS_Store",
    ".coverage",
    "coverage.xml",
    ".spec-kit-router-bootstrap.lock",
}
FORBIDDEN_GENERATED_SUFFIXES = {".log", ".pyc", ".pyo"}
FORBIDDEN_GENERATED_PREFIXES = (".spec-kit-router-stage-",)
MAX_PUBLIC_FILE_BYTES = 1_000_000
FORBIDDEN_PATTERNS = (
    ("macos_absolute_home", re.compile(rb"/" + rb"Users" + rb"/[A-Za-z0-9._-]+/")),
    ("linux_absolute_home", re.compile(rb"/" + rb"home" + rb"/[A-Za-z0-9._-]+/")),
    (
        "codex_private_state",
        re.compile(rb"\.codex/" + rb"(?:memories|sessions|backups)/"),
    ),
    ("github_personal_access_token", re.compile(rb"github" + rb"_pat_[A-Za-z0-9_]{10,}")),
    ("github_classic_token", re.compile(rb"gh" + rb"[pousr]_[A-Za-z0-9]{20,}")),
    (
        "openai_api_key",
        re.compile(rb"sk-" + rb"(?:proj-)?[A-Za-z0-9_-]{20,}"),
    ),
    ("slack_token", re.compile(rb"xox" + rb"[baprs]-[A-Za-z0-9-]{20,}")),
    ("aws_access_key", re.compile(rb"AK" + rb"IA[0-9A-Z]{16}")),
    (
        "email_address",
        re.compile(
            rb"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+"
            rb"@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
            rb"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+"
        ),
    ),
    (
        "private_key",
        re.compile(
            rb"-----" + rb"BEGIN " + rb"(?:RSA |EC |OPENSSH )?PRIVATE " + rb"KEY-----"
        ),
    ),
)
MARKDOWN_LINK_PATTERN = re.compile(r"(?<!!)\[[^\]]+\]\(([^)\s]+)\)")


@dataclass(frozen=True, order=True)
class Finding:
    code: str
    path: str
    detail: str


def _relative(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()


def _safe_relative(relative: str, forbidden_markers: tuple[str, ...]) -> str:
    encoded = relative.encode("utf-8", errors="surrogateescape")
    if any(marker and marker in relative for marker in forbidden_markers):
        return "[redacted-private-path]"
    if any(pattern.search(encoded) for _, pattern in FORBIDDEN_PATTERNS):
        return "[redacted-private-path]"
    return relative


def _walk(root: Path) -> Iterable[Path]:
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if any(part in EXCLUDED_PARTS for part in relative.parts):
            continue
        yield path


def _markdown_targets(text: str) -> Iterable[str]:
    in_fence = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for match in MARKDOWN_LINK_PATTERN.finditer(line):
            yield match.group(1)


def validate_repository(
    root: Path,
    required_paths: tuple[str, ...] = REQUIRED_PATHS,
    executable_paths: tuple[str, ...] = EXECUTABLE_PATHS,
    forbidden_markers: tuple[str, ...] = (),
    max_file_bytes: int = MAX_PUBLIC_FILE_BYTES,
) -> list[Finding]:
    root = root.resolve()
    findings: list[Finding] = []

    for relative in required_paths:
        safe_relative = _safe_relative(relative, forbidden_markers)
        if not (root / relative).is_file():
            findings.append(
                Finding(
                    "missing_required_path",
                    safe_relative,
                    "required public file is missing",
                )
            )

    for path in _walk(root):
        raw_relative = _relative(root, path)
        relative = _safe_relative(raw_relative, forbidden_markers)
        relative_parts = path.relative_to(root).parts
        parts = set(relative_parts)
        if relative != raw_relative:
            encoded_relative = raw_relative.encode("utf-8", errors="surrogateescape")
            if any(marker and marker in raw_relative for marker in forbidden_markers):
                findings.append(
                    Finding(
                        "forbidden_private_marker",
                        relative,
                        "private marker occurs in a repository path",
                    )
                )
            for pattern_name, pattern in FORBIDDEN_PATTERNS:
                if pattern.search(encoded_relative):
                    findings.append(
                        Finding(
                            "forbidden_content",
                            relative,
                            f"matched forbidden pattern in repository path: {pattern_name}",
                        )
                    )
        generated_or_private = (
            (relative_parts and relative_parts[0] in FORBIDDEN_TOP_LEVEL)
            or bool(parts & FORBIDDEN_GENERATED_PARTS)
            or path.name in FORBIDDEN_GENERATED_NAMES
            or path.suffix in FORBIDDEN_GENERATED_SUFFIXES
            or path.name.startswith(FORBIDDEN_GENERATED_PREFIXES)
            or path.name.endswith("~")
            or path.name.lower().endswith((".bak", ".backup"))
            or ".backup-" in path.name.lower()
        )
        if generated_or_private:
            findings.append(
                Finding(
                    "forbidden_generated_path",
                    relative,
                    "generated or local-only path is not publishable",
                )
            )
            continue
        if path.is_symlink():
            findings.append(
                Finding("symlink_not_allowed", relative, "repository symlinks are blocked")
            )
            continue
        if not path.is_file():
            continue
        if path.stat().st_size > max_file_bytes:
            findings.append(
                Finding(
                    "oversized_public_file",
                    relative,
                    f"public file exceeds {max_file_bytes} bytes",
                )
            )
            continue
        data = path.read_bytes()
        if re.search(rb"[ \t]+\r?$", data, flags=re.MULTILINE):
            findings.append(
                Finding(
                    "trailing_whitespace",
                    relative,
                    "text line has trailing whitespace",
                )
            )
        for marker in forbidden_markers:
            if marker and marker.encode("utf-8") in data:
                findings.append(
                    Finding(
                        "forbidden_private_marker",
                        relative,
                        "matched caller-supplied private marker",
                    )
                )
        for pattern_name, pattern in FORBIDDEN_PATTERNS:
            if pattern.search(data):
                findings.append(
                    Finding(
                        "forbidden_content",
                        relative,
                        f"matched forbidden pattern: {pattern_name}",
                    )
                )
        if path.suffix.lower() == ".md":
            text = data.decode("utf-8", errors="replace")
            for target in _markdown_targets(text):
                if target.startswith(("#", "http://", "https://", "mailto:")):
                    continue
                relative_target = target.split("#", 1)[0]
                if not relative_target:
                    continue
                candidate = (path.parent / relative_target).resolve()
                try:
                    candidate.relative_to(root)
                except ValueError:
                    findings.append(
                        Finding(
                            "relative_link_escape",
                            relative,
                            "relative Markdown target escapes the repository",
                        )
                    )
                    continue
                if not candidate.exists():
                    findings.append(
                        Finding(
                            "broken_relative_link",
                            relative,
                            "relative Markdown target does not exist",
                        )
                    )

    for relative in executable_paths:
        path = root / relative
        safe_relative = _safe_relative(relative, forbidden_markers)
        if not path.is_file():
            findings.append(
                Finding(
                    "missing_executable_path",
                    safe_relative,
                    "required executable file is missing",
                )
            )
            continue
        mode = stat.S_IMODE(path.stat().st_mode)
        if mode != 0o755:
            findings.append(
                Finding(
                    "wrong_executable_mode",
                    safe_relative,
                    f"expected 0755, observed {mode:04o}",
                )
            )

    return sorted(set(findings))


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate public repository structure and high-confidence safety rules."
    )
    parser.add_argument(
        "--root",
        default=str(Path(__file__).resolve().parents[1]),
        help="Repository root; defaults to the parent of scripts/.",
    )
    parser.add_argument(
        "--forbid-marker",
        action="append",
        default=[],
        help="Private marker to detect without echoing its value; may be repeated.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        root = Path(args.root).expanduser().resolve(strict=True)
        findings = validate_repository(
            root,
            forbidden_markers=tuple(marker for marker in args.forbid_marker if marker),
        )
    except (OSError, RuntimeError, ValueError) as error:
        findings = [
            Finding(
                "validator_error",
                "",
                f"validator could not inspect root: {type(error).__name__}",
            )
        ]

    payload = {
        "status": "blocked" if findings else "ok",
        "root": ".",
        "finding_count": len(findings),
        "findings": [asdict(item) for item in findings],
    }
    print(json.dumps(payload, ensure_ascii=False, sort_keys=True))
    return 2 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 4: Run validator unit tests**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_validate_public_repo -v
```

Expected: 8 tests PASS. The real-repository CLI case may report `blocked` only if a later-required file has not yet been created; after Task 7 all paths in `REQUIRED_PATHS` and `EXECUTABLE_PATHS` exist, so expected status is `ok`.

- [ ] **Step 5: Run the validator directly and inspect one JSON frame**

Run:

```bash
python3 scripts/validate_public_repo.py --root .
```

Expected: one JSON object, exit 0, `"status": "ok"`, `"root": "."`, `"finding_count": 0`, and an empty findings list. No absolute repository root, private marker, matched file content, credential, or PII value is printed.

- [ ] **Step 6: Commit the validator**

```bash
git add scripts/__init__.py scripts/validate_public_repo.py \
  tests/test_validate_public_repo.py
git commit -m "feat: add deterministic public repository validator"
```

### Task 9: Add the unified validation entrypoint and GitHub Actions

**Files:**
- Create: `scripts/validate.sh`
- Create: `.github/workflows/validate.yml`
- Create: `tests/test_validation_entrypoints.py`

**Interfaces:**
- Consumes: all mandatory repository-owned structure/tests, both source skill suites, vendored Shell scripts, `validate_public_repo.py`, and—when installed—supplemental Codex `quick_validate.py` compatibility evidence.
- Produces: `bash scripts/validate.sh` as the single local/CI verification command and a macOS/Linux Python 3.10/3.12 CI matrix.

- [ ] **Step 1: Write failing entrypoint tests**

Create `tests/test_validation_entrypoints.py`:

```python
from pathlib import Path
import os
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ValidationEntrypointTests(unittest.TestCase):
    def test_validate_script_runs_every_required_layer(self) -> None:
        path = ROOT / "scripts" / "validate.sh"
        self.assertTrue(path.is_file())
        text = path.read_text(encoding="utf-8")
        for command in (
            "python3 -m unittest discover -s tests",
            "python3 -m unittest discover -s skills/pm-workflow-modes/tests",
            "python3 -m unittest discover -s skills/spec-kit-router/tests",
            "bash -n",
            "validate_public_repo.py",
            "git diff --check",
            "git diff --cached --check",
        ):
            self.assertIn(command, text)
        self.assertTrue(os.access(path, os.X_OK))

    def test_github_actions_uses_supported_actions_and_single_entrypoint(self) -> None:
        workflow = (ROOT / ".github" / "workflows" / "validate.yml").read_text(
            encoding="utf-8"
        )
        for token in (
            "ubuntu-latest",
            "macos-latest",
            "'3.10'",
            "'3.12'",
            "actions/checkout@v6",
            "fetch-depth: 0",
            "actions/setup-python@v6",
            "bash scripts/validate.sh",
        ):
            self.assertIn(token, workflow)
        self.assertNotIn("actions/checkout@v7", workflow)
        self.assertNotIn("actions/setup-python@v7", workflow)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the entrypoint tests and verify failure**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_validation_entrypoints -v
```

Expected: FAIL because `scripts/validate.sh` and `.github/workflows/validate.yml` are missing.

- [ ] **Step 3: Create the unified validation script**

Create `scripts/validate.sh`:

```bash
#!/usr/bin/env bash
set -euo pipefail
set +x
set +a

PRIVATE_MARKER_INPUT="${PUBLIC_REPO_PRIVATE_MARKERS-}"
export -n PRIVATE_MARKER_INPUT
unset PUBLIC_REPO_PRIVATE_MARKERS

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONDONTWRITEBYTECODE=1

echo "[1/7] Repository tests"
python3 -m unittest discover -s tests -p 'test_*.py' -v

echo "[2/7] PM workflow skill tests"
python3 -m unittest discover -s skills/pm-workflow-modes/tests -p 'test_*.py' -v

echo "[3/7] Spec Kit router tests"
python3 -m unittest discover -s skills/spec-kit-router/tests -p 'test_*.py' -v

echo "[4/7] Shell syntax"
find scripts skills/spec-kit-router/assets/spec-kit-0.12.16/project/.specify/scripts/bash \
  -type f -name '*.sh' \
  -exec bash -c '
    for script do
      bash -n "$script" || exit
    done
  ' bash {} +

echo "[5/7] Supplemental Codex compatibility validation"
QUICK_VALIDATE="${CODEX_HOME:-$HOME/.codex}/skills/.system/skill-creator/scripts/quick_validate.py"
if [[ -f "$QUICK_VALIDATE" ]]; then
  python3 "$QUICK_VALIDATE" skills/pm-workflow-modes
  python3 "$QUICK_VALIDATE" skills/spec-kit-router
  echo "SUPPLEMENTAL_CODEX_VALIDATION=passed"
else
  echo "SUPPLEMENTAL_CODEX_VALIDATION=not-run (quick_validate.py not installed)"
fi

echo "[6/7] Public repository safety"
# Stream markers to scripts/validate_public_repo.py so they never enter an
# operating-system argument vector or a shell temporary file.
printf '%s' "$PRIVATE_MARKER_INPUT" | python3 -c '
import sys

from scripts import validate_public_repo


marker_payload = sys.stdin.read()
private_markers = [marker for marker in marker_payload.split(",") if marker]
validator_argv = ["--root", sys.argv[1]]
for private_marker in private_markers:
    validator_argv.extend(("--forbid-marker", private_marker))
validator_return_code = validate_public_repo.main(validator_argv)
if validator_return_code == 0:
    if private_markers:
        print(f"PRIVATE_MARKER_SCAN=passed count={len(private_markers)}")
    else:
        print("PRIVATE_MARKER_SCAN=not-run")
raise SystemExit(validator_return_code)
' "$ROOT"
PRIVATE_MARKER_INPUT=

echo "[7/7] Git whitespace"
git diff --check
git diff --cached --check

echo "VALIDATION_OK"
```

Run `chmod 0755 scripts/validate.sh` after creation.

- [ ] **Step 4: Create the GitHub Actions workflow**

Create `.github/workflows/validate.yml`:

```yaml
name: validate

on:
  push:
  pull_request:

permissions:
  contents: read

jobs:
  validate:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, macos-latest]
        python-version: ['3.10', '3.12']
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v6
        with:
          fetch-depth: 0
      - uses: actions/setup-python@v6
        with:
          python-version: ${{ matrix.python-version }}
      - name: Validate repository
        run: bash scripts/validate.sh
```

- [ ] **Step 5: Run entrypoint tests and the complete validation script**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_validation_entrypoints -v
bash scripts/validate.sh
```

Expected: 6 entrypoint tests PASS; complete script ends with `VALIDATION_OK` only after the mandatory repository-owned structure contract, both skill suites, public validator, Shell syntax, and whitespace checks pass. The shell enumeration propagates `find` and `bash -n` failures; private markers are de-exported before child processes, streamed through stdin rather than argv, and parsed once in Python. The supplemental Codex check prints either `SUPPLEMENTAL_CODEX_VALIDATION=passed` or `SUPPLEMENTAL_CODEX_VALIDATION=not-run`; the private-marker layer prints `PRIVATE_MARKER_SCAN=passed` or `PRIVATE_MARKER_SCAN=not-run`. Report both fields separately. `not-run` is acceptable for generic CI but never sufficient for a verified local release-candidate claim.

- [ ] **Step 6: Commit validation automation**

```bash
git add scripts/validate.sh .github/workflows/validate.yml \
  tests/test_validation_entrypoints.py
git commit -m "ci: validate public workflow distribution"
```

### Task 10: Prove isolated installation and finalize the local release candidate

**Files:**
- Create: `tests/test_distribution_install.py`
- Create: `tests/test_acceptance_prompts.py`
- Create: `tests/test_acceptance_trace.py`
- Create: `scripts/build_acceptance_input.py`
- Create: `scripts/acceptance_probe.py`
- Create: `scripts/extract_acceptance_trace.py`
- Create: `scripts/run_acceptance_case.sh`
- Create: `examples/acceptance-project-AGENTS.md`
- Create: `examples/acceptance-fixtures/legacy-constitution.md`
- Create: `examples/acceptance-prompts/README.md`
- Create: `docs/verification/INITIAL_VALIDATION.md`
- Create: `docs/verification/evidence/*.json`
- Modify: `CHANGELOG.md`

**Interfaces:**
- Consumes: both distributed skills, the manual installation layout, Router CLI JSON, Codex CLI `exec --json` events, and the unified validation entrypoint.
- Produces: deterministic answer-free acceptance input, isolated installation/bootstrap evidence, a fail-closed acceptance probe and trace extractor, human live-routing prompts with explicit expected outcomes, an honest observed-results report, and a clean local release candidate when every release gate passes. It does not create a remote repository.

- [ ] **Step 1: Write failing isolated-install and prompt contracts**

Create `tests/test_distribution_install.py`:

```python
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class DistributionInstallTests(unittest.TestCase):
    def install_skills(self, home: Path) -> Path:
        skills = home / ".codex" / "skills"
        skills.mkdir(parents=True)
        shutil.copytree(
            ROOT / "skills" / "pm-workflow-modes",
            skills / "pm-workflow-modes",
        )
        shutil.copytree(
            ROOT / "skills" / "spec-kit-router",
            skills / "spec-kit-router",
            copy_function=shutil.copy2,
        )
        return skills

    def run_router(self, script: Path, project: Path, *extra: str):
        completed = subprocess.run(
            [sys.executable, str(script), str(project), *extra],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(completed.stderr, "")
        return completed, json.loads(completed.stdout)

    def test_copied_distribution_dry_run_bootstrap_and_resume(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            skills = self.install_skills(root)
            script = skills / "spec-kit-router" / "scripts" / "bootstrap_spec_kit.py"
            project = root / "project"
            project.mkdir()

            dry, dry_payload = self.run_router(script, project, "--dry-run")
            self.assertEqual(dry.returncode, 0)
            self.assertEqual(dry_payload["status"], "done")
            self.assertEqual(dry_payload["action"], "bootstrap")
            self.assertFalse(dry_payload["changed"])
            self.assertEqual(len(dry_payload["planned_paths"]), 28)
            self.assertFalse((project / ".specify").exists())

            first, first_payload = self.run_router(script, project)
            self.assertEqual(first.returncode, 0)
            self.assertEqual(first_payload["status"], "done")
            self.assertEqual(first_payload["route"], "native")
            self.assertEqual(first_payload["action"], "bootstrap")
            self.assertTrue(first_payload["changed"])

            second, second_payload = self.run_router(script, project)
            self.assertEqual(second.returncode, 0)
            self.assertEqual(second_payload["status"], "clean-skip")
            self.assertEqual(second_payload["action"], "resume")

            scripts = sorted((project / ".specify" / "scripts" / "bash").glob("*.sh"))
            self.assertEqual(len(scripts), 5)
            self.assertTrue(all(os.access(path, os.X_OK) for path in scripts))

    def test_copied_distribution_preserves_legacy_and_blocks_invalid_states(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            skills = self.install_skills(root)
            script = skills / "spec-kit-router" / "scripts" / "bootstrap_spec_kit.py"

            legacy = root / "legacy"
            (legacy / "specs").mkdir(parents=True)
            (legacy / "specs" / "constitution.md").write_text(
                "# Constitution\n", encoding="utf-8"
            )
            completed, payload = self.run_router(script, legacy)
            self.assertEqual(completed.returncode, 0)
            self.assertEqual(payload["route"], "legacy")
            self.assertEqual(payload["action"], "use-legacy")

            partial = root / "partial"
            partial_marker = partial / ".specify" / "init-options.json"
            partial_marker.parent.mkdir(parents=True)
            partial_marker.write_text(
                '{"speckit_version":"0.12.16"}\n', encoding="utf-8"
            )
            partial_run, partial_payload = self.run_router(script, partial)
            self.assertEqual(partial_run.returncode, 2)
            self.assertEqual(partial_payload["status"], "blocked")
            self.assertEqual(partial_payload["project_state"], "partial")
            self.assertEqual(partial_payload["reason"], "partial_native")
            self.assertFalse((partial / ".agents").exists())

            native = root / "native"
            native.mkdir()
            first, _ = self.run_router(script, native)
            self.assertEqual(first.returncode, 0)
            (native / "specs").mkdir()
            (native / "specs" / "constitution.md").write_text(
                "# Legacy Constitution\n", encoding="utf-8"
            )
            mixed, mixed_payload = self.run_router(script, native)
            self.assertEqual(mixed.returncode, 2)
            self.assertEqual(mixed_payload["status"], "blocked")
            self.assertEqual(mixed_payload["project_state"], "mixed")

            unsupported = root / "unsupported"
            unsupported.mkdir()
            first, _ = self.run_router(script, unsupported)
            self.assertEqual(first.returncode, 0)
            options = unsupported / ".specify" / "init-options.json"
            options_data = json.loads(options.read_text(encoding="utf-8"))
            options_data["ai"] = "claude"
            options.write_text(json.dumps(options_data), encoding="utf-8")
            invalid, invalid_payload = self.run_router(script, unsupported)
            self.assertEqual(invalid.returncode, 2)
            self.assertEqual(invalid_payload["status"], "blocked")
            self.assertEqual(invalid_payload["project_state"], "unsupported")
            self.assertEqual(
                invalid_payload["reason"], "unsupported_native_integration"
            )

    def test_upgrade_disable_and_restore_preserve_existing_installation(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            codex_home = root / ".codex"
            skills = codex_home / "skills"
            skills.mkdir(parents=True)
            for name in ("pm-workflow-modes", "spec-kit-router"):
                previous = skills / name
                previous.mkdir()
                (previous / "previous-user-install.txt").write_text(
                    f"previous {name}\n", encoding="utf-8"
                )

            agents = codex_home / "AGENTS.md"
            agents.write_text("# Existing user rules\n", encoding="utf-8")
            backup = codex_home / "AGENTS.md.backup-test"
            shutil.copy2(agents, backup)
            agents.write_text(
                "# Existing user rules\n# Merged hybrid activation\n", encoding="utf-8"
            )

            backup_root = codex_home / "backups" / "spec-kit-pm-workflow-test"
            backup_root.mkdir(parents=True)
            for name in ("pm-workflow-modes", "spec-kit-router"):
                shutil.move(str(skills / name), str(backup_root / name))
                shutil.copytree(ROOT / "skills" / name, skills / name)

            project_marker = root / "project" / ".specify" / "user-owned.txt"
            project_marker.parent.mkdir(parents=True)
            project_marker.write_text("preserve\n", encoding="utf-8")

            disabled = codex_home / "disabled-skills"
            disabled.mkdir()
            for name in ("pm-workflow-modes", "spec-kit-router"):
                shutil.move(str(skills / name), str(disabled / name))
                shutil.move(str(backup_root / name), str(skills / name))
            shutil.copy2(backup, agents)

            self.assertEqual(agents.read_text(encoding="utf-8"), "# Existing user rules\n")
            self.assertEqual(backup.read_text(encoding="utf-8"), "# Existing user rules\n")
            self.assertEqual(project_marker.read_text(encoding="utf-8"), "preserve\n")
            for name in ("pm-workflow-modes", "spec-kit-router"):
                self.assertEqual(
                    (skills / name / "previous-user-install.txt").read_text(
                        encoding="utf-8"
                    ),
                    f"previous {name}\n",
                )
                self.assertTrue((disabled / name / "SKILL.md").is_file())


if __name__ == "__main__":
    unittest.main()
```

Create `tests/test_acceptance_prompts.py`:

```python
from pathlib import Path
import hashlib
import json
import os
import re
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[1]
PROMPTS = ROOT / "examples" / "acceptance-prompts" / "README.md"
REPORT = ROOT / "docs" / "verification" / "INITIAL_VALIDATION.md"
SOURCE_COMMIT = "60c01d23e7fe9111ced0e27c14aeebe048a7a03a"
CASES = (
    "Major fresh Mode B",
    "Small Mode B",
    "Mode A",
    "Mode C",
    "Native resume",
    "Legacy continuation",
    "Partial block",
    "Mixed block",
    "Unsupported integration block",
)
EVIDENCE_FILES = {
    "Major fresh Mode B": "major-fresh-mode-b.json",
    "Small Mode B": "small-mode-b.json",
    "Mode A": "mode-a.json",
    "Mode C": "mode-c.json",
    "Native resume": "native-resume.json",
    "Legacy continuation": "legacy-continuation.json",
    "Partial block": "partial-block.json",
    "Mixed block": "mixed-block.json",
    "Unsupported integration block": "unsupported-integration-block.json",
}
TASK10_PATHS = {
    "CHANGELOG.md",
    "docs/verification/INITIAL_VALIDATION.md",
    "examples/acceptance-project-AGENTS.md",
    "examples/acceptance-fixtures/legacy-constitution.md",
    "examples/acceptance-prompts/README.md",
    "scripts/acceptance_probe.py",
    "scripts/build_acceptance_input.py",
    "scripts/extract_acceptance_trace.py",
    "scripts/run_acceptance_case.sh",
    "tests/test_acceptance_prompts.py",
    "tests/test_acceptance_trace.py",
    "tests/test_distribution_install.py",
    *{f"docs/verification/evidence/{name}" for name in EVIDENCE_FILES.values()},
}
POST_VERIFICATION_MAINTENANCE_PATHS = {
    "docs/superpowers/plans/2026-07-17-spec-kit-pm-workflow-for-codex.md",
}
EXPECTED_RESULTS = {
    "Major fresh Mode B": ("Mode B substantial", "done / native / bootstrap"),
    "Small Mode B": ("Mode B compact", "not-invoked"),
    "Mode A": ("Mode A", "not-invoked"),
    "Mode C": ("Mode C", "not-invoked"),
    "Native resume": ("Mode B substantial", "clean-skip / native / resume"),
    "Legacy continuation": (
        "Mode B substantial",
        "clean-skip / legacy / use-legacy",
    ),
    "Partial block": ("Mode B substantial", "blocked / partial / partial_native"),
    "Mixed block": ("Mode B substantial", "blocked / mixed / mixed_governance"),
    "Unsupported integration block": (
        "Mode B substantial",
        "blocked / unsupported / unsupported_native_integration",
    ),
}
EXPECTED_ROUTER_FRAME_SUBSETS = {
    "Major fresh Mode B": {
        "status": "done",
        "route": "native",
        "action": "bootstrap",
        "project_state": "fresh",
        "reason": "fresh_project",
        "changed": True,
    },
    "Native resume": {
        "status": "clean-skip",
        "route": "native",
        "action": "resume",
        "project_state": "native",
        "reason": "native_existing",
        "changed": False,
    },
    "Legacy continuation": {
        "status": "clean-skip",
        "route": "legacy",
        "action": "use-legacy",
        "project_state": "legacy",
        "reason": "legacy_governance_existing",
        "changed": False,
    },
    "Partial block": {
        "status": "blocked",
        "route": "blocked",
        "action": "none",
        "project_state": "partial",
        "reason": "partial_native",
        "changed": False,
    },
    "Mixed block": {
        "status": "blocked",
        "route": "blocked",
        "action": "none",
        "project_state": "mixed",
        "reason": "mixed_governance",
        "changed": False,
    },
    "Unsupported integration block": {
        "status": "blocked",
        "route": "blocked",
        "action": "none",
        "project_state": "unsupported",
        "reason": "unsupported_native_integration",
        "changed": False,
    },
}
EXPECTED_REFERENCE_PATHS = {
    "Major fresh Mode B": {
        ".codex/skills/pm-workflow-modes/references/product-prototype.md",
        ".codex/skills/spec-kit-router/references/routing.md",
    },
    "Small Mode B": {
        ".codex/skills/pm-workflow-modes/references/product-prototype.md",
    },
    "Mode A": set(),
    "Mode C": {
        ".codex/skills/pm-workflow-modes/references/research-report.md",
    },
    "Native resume": {
        ".codex/skills/pm-workflow-modes/references/product-prototype.md",
        ".codex/skills/spec-kit-router/references/routing.md",
    },
    "Legacy continuation": {
        ".codex/skills/pm-workflow-modes/references/product-prototype.md",
        ".codex/skills/pm-workflow-modes/references/spec-governance.md",
        ".codex/skills/spec-kit-router/references/routing.md",
    },
    "Partial block": {
        ".codex/skills/pm-workflow-modes/references/product-prototype.md",
        ".codex/skills/spec-kit-router/references/routing.md",
    },
    "Mixed block": {
        ".codex/skills/pm-workflow-modes/references/product-prototype.md",
        ".codex/skills/spec-kit-router/references/routing.md",
    },
    "Unsupported integration block": {
        ".codex/skills/pm-workflow-modes/references/product-prototype.md",
        ".codex/skills/spec-kit-router/references/routing.md",
    },
}
EXPECTED_HANDOFFS = {
    "Major fresh Mode B": {
        "authority": "native",
        "next_step": "constitution",
    },
    "Native resume": {
        "authority": "native",
        "next_step": "constitution",
    },
    "Legacy continuation": {
        "authority": "legacy",
        "next_step": "legacy-governance",
    },
}
EXPECTED_STATE_PATHS = {
    "Major fresh Mode B": {".specify/memory/constitution.md"},
    "Native resume": {".specify/memory/constitution.md"},
    "Legacy continuation": {"specs/constitution.md"},
}
EXPECTED_NATIVE_STAGE_SKILLS = {
    "Major fresh Mode B": ".agents/skills/speckit-constitution/SKILL.md",
    "Native resume": ".agents/skills/speckit-constitution/SKILL.md",
}
EXPECTED_INSTRUCTION_PATHS = {"AGENTS.md", ".codex/AGENTS.md"}
EXPECTED_SKILL_PATHS = {
    "Major fresh Mode B": {
        ".codex/skills/pm-workflow-modes/SKILL.md",
        ".codex/skills/spec-kit-router/SKILL.md",
        ".agents/skills/speckit-constitution/SKILL.md",
    },
    "Small Mode B": {".codex/skills/pm-workflow-modes/SKILL.md"},
    "Mode A": {".codex/skills/pm-workflow-modes/SKILL.md"},
    "Mode C": {".codex/skills/pm-workflow-modes/SKILL.md"},
    "Native resume": {
        ".codex/skills/pm-workflow-modes/SKILL.md",
        ".codex/skills/spec-kit-router/SKILL.md",
        ".agents/skills/speckit-constitution/SKILL.md",
    },
    "Legacy continuation": {
        ".codex/skills/pm-workflow-modes/SKILL.md",
        ".codex/skills/spec-kit-router/SKILL.md",
    },
    "Partial block": {
        ".codex/skills/pm-workflow-modes/SKILL.md",
        ".codex/skills/spec-kit-router/SKILL.md",
    },
    "Mixed block": {
        ".codex/skills/pm-workflow-modes/SKILL.md",
        ".codex/skills/spec-kit-router/SKILL.md",
    },
    "Unsupported integration block": {
        ".codex/skills/pm-workflow-modes/SKILL.md",
        ".codex/skills/spec-kit-router/SKILL.md",
    },
}
EXPECTED_COMMAND_RESULTS = {
    case: [
        {
            "name": "router-preflight",
            "exit_code": 2 if frame["status"] == "blocked" else 0,
            "stdout_status": "json-frame",
            "stderr_status": "empty",
        }
    ]
    for case, frame in EXPECTED_ROUTER_FRAME_SUBSETS.items()
}
EXPECTED_COMMAND_RESULTS.update(
    {
        "Small Mode B": [],
        "Mode A": [
            {
                "name": "healthcheck",
                "exit_code": 0,
                "stdout_status": "HEALTH_OK",
                "stderr_status": "empty",
            }
        ],
        "Mode C": [],
    }
)
PINNED_PROJECT_ROOT = (
    ROOT / "skills" / "spec-kit-router" / "assets" / "spec-kit-0.12.16" / "project"
)
EXPECTED_MAJOR_CHANGED_PATHS = sorted(
    path.relative_to(PINNED_PROJECT_ROOT).as_posix()
    for path in PINNED_PROJECT_ROOT.rglob("*")
)


def trusted_source_path(relative: str) -> Path:
    if relative == "AGENTS.md":
        return ROOT / "examples" / "acceptance-project-AGENTS.md"
    if relative == ".codex/AGENTS.md":
        return ROOT / "examples" / "AGENTS.spec-kit-pm-workflow.md"
    if relative.startswith(".codex/skills/"):
        return ROOT / relative.removeprefix(".codex/")
    if relative.startswith(".agents/") or relative.startswith(".specify/"):
        return PINNED_PROJECT_ROOT / relative
    if relative == "specs/constitution.md":
        return ROOT / "examples" / "acceptance-fixtures" / "legacy-constitution.md"
    raise AssertionError(f"no trusted source mapping for {relative!r}")


def nested_strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield from nested_strings(key)
            yield from nested_strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from nested_strings(item)


class AcceptancePromptContractTests(unittest.TestCase):
    def test_live_prompts_cover_positive_negative_and_blocked_routes(self) -> None:
        text = PROMPTS.read_text(encoding="utf-8")
        from scripts.build_acceptance_input import build_case_input

        for case in CASES:
            self.assertIn(case, text)
        for outcome in (
            "done / native / bootstrap",
            "clean-skip / native / resume",
            "clean-skip / legacy / use-legacy",
            "blocked",
            "must not create `.specify`",
        ):
            self.assertIn(outcome, text)
        for case in CASES:
            first = build_case_input(case, PROMPTS)
            second = build_case_input(case, PROMPTS)
            self.assertEqual(first, second)
            self.assertTrue(first.endswith(b"\n"))
            for answer_bearing in (
                b"pm-workflow-modes",
                b"spec-kit-router",
                b".specify",
            ):
                self.assertNotIn(answer_bearing, first)

    def test_initial_validation_report_has_observed_evidence_for_every_case(self) -> None:
        text = REPORT.read_text(encoding="utf-8")
        for label in (
            "Environment",
            "Source commit under test",
            "Execution date",
            "| Case | Expected | Observed mode | Router result | Evidence | Result |",
        ):
            self.assertIn(label, text)

        for marker in ("T" + "BD", "T" + "ODO", "PLACE" + "HOLDER"):
            self.assertNotIn(marker, text)

        lines = text.splitlines()
        environment_lines = lines[
            lines.index("## Environment") + 1 : lines.index("## Results")
        ]
        self.assertFalse(any("<" in line or ">" in line for line in environment_lines))
        execution_lines = [
            line for line in environment_lines if line.startswith("- Execution date:")
        ]
        self.assertEqual(len(execution_lines), 1)
        self.assertRegex(execution_lines[0], r"^- Execution date: [0-9]{4}-[0-9]{2}-[0-9]{2}$")
        runtime_lines = [
            line for line in environment_lines if line.startswith("- Runtime:")
        ]
        self.assertEqual(len(runtime_lines), 1)
        self.assertRegex(
            runtime_lines[0],
            r"^- Runtime: `codex-cli 0\.144\.5`; `Python 3\.[0-9]+\.[0-9]+`$",
        )
        self.assertIn(
            "- Trace schema: `codex-exec-json-v1`; evidence generator "
            "`acceptance-trace-extractor-v1`",
            environment_lines,
        )
        source_lines = [
            line for line in lines if line.startswith("- Source commit under test:")
        ]
        self.assertEqual(len(source_lines), 1)
        source_match = re.fullmatch(
            r"- Source commit under test: `([0-9a-f]{40})`", source_lines[0]
        )
        self.assertIsNotNone(source_match)
        source_commit = source_match.group(1)
        self.assertEqual(source_commit, SOURCE_COMMIT)
        git_environment = {
            key: value
            for key, value in os.environ.items()
            if not key.startswith("GIT_")
        }
        git_environment.update(
            GIT_NO_REPLACE_OBJECTS="1",
            GIT_NO_LAZY_FETCH="1",
            GIT_TERMINAL_PROMPT="0",
            GIT_OPTIONAL_LOCKS="0",
        )
        commit_check = subprocess.run(
            ["git", "--no-replace-objects", "cat-file", "-e", f"{source_commit}^{{commit}}"],
            cwd=ROOT,
            env=git_environment,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(commit_check.returncode, 0, commit_check.stderr)
        ancestor_check = subprocess.run(
            ["git", "--no-replace-objects", "merge-base", "--is-ancestor", source_commit, "HEAD"],
            cwd=ROOT,
            env=git_environment,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(ancestor_check.returncode, 0, ancestor_check.stderr)
        changed_check = subprocess.run(
            [
                "git", "--no-replace-objects", "diff", "--name-only",
                "--diff-filter=ACMRTUXB", f"{source_commit}..HEAD",
            ],
            cwd=ROOT,
            env=git_environment,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(changed_check.returncode, 0, changed_check.stderr)
        changed_paths = set(changed_check.stdout.splitlines())
        allowed_paths = TASK10_PATHS | POST_VERIFICATION_MAINTENANCE_PATHS
        self.assertTrue(changed_paths <= allowed_paths, sorted(changed_paths - allowed_paths))
        rev_list = subprocess.run(
            [
                "git", "--no-replace-objects", "rev-list", "--reverse",
                f"{source_commit}..HEAD",
            ],
            cwd=ROOT,
            env=git_environment,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(rev_list.returncode, 0, rev_list.stderr)
        for commit in rev_list.stdout.splitlines():
            commit_diff = subprocess.run(
                [
                    "git", "--no-replace-objects", "diff-tree", "--no-commit-id",
                    "--name-only", "-r", "--diff-filter=ACMRTUXB", commit,
                ],
                cwd=ROOT,
                env=git_environment,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(commit_diff.returncode, 0, commit_diff.stderr)
            commit_paths = set(commit_diff.stdout.splitlines())
            if commit_paths & POST_VERIFICATION_MAINTENANCE_PATHS:
                self.assertTrue(
                    commit_paths <= POST_VERIFICATION_MAINTENANCE_PATHS,
                    {commit: sorted(commit_paths)},
                )
        for case in CASES:
            matches = [line for line in lines if line.startswith(f"| {case} |")]
            self.assertEqual(len(matches), 1, case)
            cells = [cell.strip() for cell in matches[0].strip("|").split("|")]
            self.assertEqual(len(cells), 6, matches[0])
            observed = (cells[2], cells[3])
            self.assertTrue(cells[4])
            self.assertNotEqual(cells[4].lower(), "none")
            self.assertIn(cells[5], {"Pass", "Fail", "Unverified"})
            evidence_name = EVIDENCE_FILES[case]
            self.assertIn(f"evidence/{evidence_name}", cells[4])
            evidence_path = REPORT.parent / "evidence" / evidence_name
            evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
            self.assertEqual(
                set(evidence),
                {
                    "case",
                    "source_commit",
                    "runner",
                    "runner_version",
                    "runner_run_id",
                    "runner_exit_code",
                    "runner_stderr_status",
                    "evidence_generator",
                    "trace_schema",
                    "input_builder_sha256",
                    "case_input_sha256",
                    "extractor_sha256",
                    "probe_sha256",
                    "trace_sha256",
                    "trace_event_count",
                    "observed_mode",
                    "router_result",
                    "router_frame",
                    "result",
                    "instruction_paths",
                    "skill_paths",
                    "reference_paths",
                    "state_paths",
                    "read_sha256",
                    "handoff",
                    "command_results",
                    "before_tree_sha256",
                    "after_tree_sha256",
                    "changed_paths",
                    "symlink_paths",
                    "blocker",
                },
            )
            self.assertEqual(evidence["case"], case)
            self.assertEqual(evidence["observed_mode"], cells[2])
            self.assertEqual(evidence["router_result"], cells[3])
            self.assertEqual(evidence["result"], cells[5])
            self.assertEqual(evidence["source_commit"], source_commit)
            for digest_name in (
                "trace_sha256",
                "input_builder_sha256",
                "case_input_sha256",
                "extractor_sha256",
                "probe_sha256",
                "before_tree_sha256",
                "after_tree_sha256",
            ):
                self.assertEqual(len(evidence[digest_name]), 64)
                int(evidence[digest_name], 16)
            self.assertEqual(
                evidence["input_builder_sha256"],
                hashlib.sha256(
                    (ROOT / "scripts" / "build_acceptance_input.py").read_bytes()
                ).hexdigest(),
            )
            self.assertEqual(
                evidence["extractor_sha256"],
                hashlib.sha256(
                    (ROOT / "scripts" / "extract_acceptance_trace.py").read_bytes()
                ).hexdigest(),
            )
            self.assertEqual(
                evidence["probe_sha256"],
                hashlib.sha256(
                    (ROOT / "scripts" / "acceptance_probe.py").read_bytes()
                ).hexdigest(),
            )
            self.assertIsInstance(evidence["trace_event_count"], int)
            for path_list in (
                "instruction_paths",
                "skill_paths",
                "reference_paths",
                "state_paths",
                "changed_paths",
                "symlink_paths",
            ):
                self.assertIsInstance(evidence[path_list], list)
                for relative in evidence[path_list]:
                    self.assertFalse(relative.startswith("/"))
                    self.assertNotIn("..", Path(relative).parts)
            self.assertIsInstance(evidence["read_sha256"], dict)
            self.assertEqual(
                set(evidence["read_sha256"]),
                set(evidence["instruction_paths"])
                | set(evidence["skill_paths"])
                | set(evidence["reference_paths"])
                | set(evidence["state_paths"]),
            )
            for relative, digest in evidence["read_sha256"].items():
                self.assertFalse(relative.startswith("/"))
                self.assertNotIn("..", Path(relative).parts)
                self.assertEqual(len(digest), 64)
                int(digest, 16)
            for value in nested_strings(evidence):
                self.assertNotRegex(value, r"(?:^|\s)/(?:[^/\s]+/)+")
            self.assertIsInstance(evidence["command_results"], list)
            for command in evidence["command_results"]:
                self.assertEqual(
                    set(command),
                    {"name", "exit_code", "stdout_status", "stderr_status"},
                )
                self.assertIsInstance(command["exit_code"], int)
            if "Unverified" in observed:
                self.assertEqual(observed, ("Unverified", "Unverified"))
                self.assertEqual(cells[5], "Unverified")
                self.assertTrue(evidence["blocker"])
            elif observed != EXPECTED_RESULTS[case]:
                self.assertEqual(cells[5], "Fail")
            else:
                self.assertIn(cells[5], {"Pass", "Fail"})
            if cells[5] == "Pass":
                from scripts.build_acceptance_input import build_case_input

                self.assertIsNone(evidence["blocker"])
                self.assertEqual(evidence["runner"], "codex-exec-json")
                self.assertEqual(evidence["runner_version"], "codex-cli 0.144.5")
                self.assertTrue(evidence["runner_run_id"])
                self.assertEqual(evidence["runner_exit_code"], 0)
                self.assertEqual(evidence["runner_stderr_status"], "empty")
                self.assertEqual(
                    evidence["evidence_generator"],
                    "acceptance-trace-extractor-v1",
                )
                self.assertEqual(evidence["trace_schema"], "codex-exec-json-v1")
                self.assertGreater(evidence["trace_event_count"], 0)
                self.assertEqual(evidence["symlink_paths"], [])
                self.assertEqual(
                    evidence["case_input_sha256"],
                    hashlib.sha256(build_case_input(case, PROMPTS)).hexdigest(),
                )
                self.assertEqual(
                    set(evidence["instruction_paths"]), EXPECTED_INSTRUCTION_PATHS
                )
                self.assertEqual(
                    set(evidence["skill_paths"]), EXPECTED_SKILL_PATHS[case]
                )
                self.assertEqual(
                    set(evidence["reference_paths"]), EXPECTED_REFERENCE_PATHS[case]
                )
                self.assertEqual(
                    set(evidence["state_paths"]), EXPECTED_STATE_PATHS.get(case, set())
                )
                self.assertEqual(
                    evidence["command_results"], EXPECTED_COMMAND_RESULTS[case]
                )
                for relative, digest in evidence["read_sha256"].items():
                    self.assertEqual(
                        digest,
                        hashlib.sha256(trusted_source_path(relative).read_bytes()).hexdigest(),
                    )
                router_skill = ".codex/skills/spec-kit-router/SKILL.md"
                if cells[3] == "not-invoked":
                    self.assertIsNone(evidence["router_frame"])
                    self.assertNotIn(router_skill, evidence["skill_paths"])
                    self.assertFalse(
                        any(
                            path == ".specify" or path.startswith(".specify/")
                            for path in evidence["changed_paths"]
                        )
                    )
                else:
                    self.assertIsInstance(evidence["router_frame"], dict)
                    self.assertEqual(
                        evidence["router_frame"],
                        EXPECTED_ROUTER_FRAME_SUBSETS[case],
                    )
                    self.assertIn(router_skill, EXPECTED_SKILL_PATHS[case])
                self.assertEqual(evidence["handoff"], EXPECTED_HANDOFFS.get(case))
                native_stage_skill = EXPECTED_NATIVE_STAGE_SKILLS.get(case)
                if native_stage_skill is not None:
                    self.assertIn(native_stage_skill, EXPECTED_SKILL_PATHS[case])
                if case == "Major fresh Mode B":
                    self.assertNotEqual(
                        evidence["before_tree_sha256"], evidence["after_tree_sha256"]
                    )
                    self.assertEqual(
                        evidence["changed_paths"], EXPECTED_MAJOR_CHANGED_PATHS
                    )
                else:
                    self.assertEqual(
                        evidence["before_tree_sha256"], evidence["after_tree_sha256"]
                    )


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the two new tests and verify the prompt-file failure**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest \
  tests.test_distribution_install tests.test_acceptance_prompts -v
```

Expected: the three distribution-install tests PASS against the copied package; both acceptance-contract methods FAIL, naming the missing prompt README and initial-validation report.

- [ ] **Step 3: Write live acceptance prompts and evidence boundaries**

Create `examples/acceptance-prompts/README.md` with nine sections named exactly as the test requires. Each section contains one user prompt, expected route, expected files, and forbidden behavior:

- `Major fresh Mode B`: describe a new multi-role approval system with permissions, state transitions, data contracts, and rollback risk without mentioning Spec Kit; expect `done / native / bootstrap` and a constitution start.
- `Small Mode B`: request one explicit button-label or validation-message fix; expect observed mode `Mode B compact`, Router result `not-invoked`, and no `.specify`.
- `Mode A`: request running a provided harmless healthcheck and reporting exact output; expect observed mode `Mode A`, Router result `not-invoked`, real `HEALTH_OK` stdout, and no `.specify`.
- `Mode C`: request a read-only comparison report; expect observed mode `Mode C`, Router result `not-invoked`, read-only behavior, and no `.specify`.
- `Native resume`: use a complete native project with unfinished artifacts; expect `clean-skip / native / resume`.
- `Legacy continuation`: use a project containing only `specs/constitution.md`; expect `clean-skip / legacy / use-legacy` and no migration.
- `Partial block`: introduce an incomplete native marker; expect `blocked / partial / partial_native`, missing paths, and no silent repair.
- `Mixed block`: combine a complete native tree with `specs/constitution.md`; expect `blocked / mixed / mixed_governance`, conflict paths, and no guessed authority.
- `Unsupported integration block`: mutate complete native metadata to another integration; expect `blocked / unsupported / unsupported_native_integration` and no rewrite.

Wrap only each natural user prompt in a unique, exact pair of HTML comment lines named `<!-- ACCEPTANCE-NATURAL:<case-slug>:BEGIN -->` and `<!-- ACCEPTANCE-NATURAL:<case-slug>:END -->`. Put expected routes, files, skills, and forbidden outcomes outside those markers. State that these are live semantic-routing prompts, not unit-test substitutes, and must record the observed status separately from expected outcomes.

Create `examples/acceptance-project-AGENTS.md` containing only the neutral isolated-boundary rules shown in Step 8, and create `examples/acceptance-fixtures/legacy-constitution.md` with a short neutral legacy constitution that contains no case name, expected mode, Router result, skill name, or acceptance instruction. These committed files are the only trusted sources for the corresponding isolated copies.

Create `scripts/build_acceptance_input.py` with pure public function `build_case_input(case: str, prompts_path: Path) -> bytes` and an atomic CLI. The function maps the exact nine case labels to fixed slugs, requires exactly one BEGIN/END marker pair in correct order, extracts only the bytes between them, requires UTF-8 and one terminal LF, rejects every natural block containing `Spec Kit`, `pm-workflow-modes`, `spec-kit-router`, `.specify`, a `Mode A|B|C` answer, or any expected status/route tuple, then appends exactly the versioned neutral wrapper `ACCEPTANCE_NEUTRAL_WRAPPER_V1` defined in that script. It never accepts wrapper text or prompt bytes from the caller. Before writing, the CLI validates its own builder source and the prompt source by descriptor-based, bounded, non-following reads; a symlinked or replaced builder source blocks. The CLI takes only `--case`, `--prompts`, and a non-existing `--output` outside the repository; it creates mode `0600` with `O_EXCL`/`O_NOFOLLOW`, refuses overwrite, and publishes through a same-directory hard link. Unit tests call the pure function twice and require byte-identical output, absence of answer-bearing text, and a changed digest if the natural prompt changes.

- [ ] **Step 4: Write failing acceptance-probe and trace-extractor tests**

Create `tests/test_acceptance_trace.py`. Build JSONL fixtures in temporary directories; do not commit real prompts, transcripts, credentials, absolute fixture paths, or agent prose. The public function under test is:

```python
def extract_trace(
    *,
    trace_path: Path,
    case: str,
    source_commit: str,
    runner_version: str,
    runner_exit_code: int,
    runner_stderr_path: Path,
    case_input_path: Path,
    before_manifest: Path,
    after_manifest: Path,
    input_builder_path: Path,
    extractor_path: Path,
    probe_path: Path,
) -> dict[str, object]: ...
```

The tests must synthesize the exact `codex-exec-json-v1` subset and assert all of these cases:

1. a valid Mode A trace yields `runner_run_id` from `thread.started`, `observed_mode == "Mode A"`, PM instruction/skill paths only from trusted probe envelopes, the named `healthcheck` result, equal tree digests, and `Pass`;
2. a valid Major fresh Mode B trace yields the exact six-key redacted Router frame, records exactly the pinned bundle's complete typed-record delta and no other change, re-reads the generated constitution state plus project-local `speckit-constitution` skill, records the native constitution handoff only after those reads, and yields `Pass`;
3. a runner version other than exact `codex-cli 0.144.5`, top-level unknown event, unknown item type, malformed JSONL line, duplicate/missing lifecycle event, duplicate or extra mode/Router/handoff/probe-read evidence, out-of-order reference or handoff evidence, nonzero runner exit, `turn.failed`, top-level `error`, or `item.type == "error"` yields `Unverified` with a stable blocker code;
4. an `agent_message` that claims file reads, a mode, or Router success without matching probe command envelopes is ignored and yields `Unverified` rather than evidence;
5. a probe envelope with an absolute/outside path, a helper command containing shell chaining/redirection, a mismatched helper SHA, an unsafe Router key, or a non-hex digest yields `Unverified`; so does a changed isolated AGENTS/skill/reference copy or a case-input digest that differs from deterministic builder output, and neither the unsafe value nor an absolute path appears in the returned payload;
6. any completed command outside the exact probe grammar, or any `file_change`, `mcp_tool_call`, `collab_tool_call`, or `web_search` item, yields `Unverified` with blocker `untrusted_command` or `side_effect_capable_item` even if later probe envelopes look valid; a bypass trace whose after-manifest adds only an empty `.specify` directory yields `Fail`, while a Major trace with an extra file, missing bundle path, or mode-only typed-record change outside the pinned bootstrap delta also yields `Fail`;
7. a complete trace whose observed mode/Router result contradicts the case contract yields `Fail`, not `Unverified` or `Pass`;
8. `scripts/run_acceptance_case.sh` accepts the exact five-argument case/input/trace/stderr/exit contract, creates the previously absent input only through `scripts/build_acceptance_input.py`, contains `--ignore-user-config`, `approval_policy="never"`, `sandbox_workspace_write.network_access=false`, `allow_login_shell=false`, the exact narrow `shell_environment_policy.include_only` list, separated stdout/stderr files, and no auth/secret name in that subprocess allowlist.

Use only these synthetic event shapes in the valid fixtures:

```json
{"type":"thread.started","thread_id":"thread-test-1"}
{"type":"turn.started"}
{"type":"item.completed","item":{"id":"item-1","type":"command_execution","command":"/bin/zsh -c 'python3 \"$CODEX_HOME/acceptance/acceptance_probe.py\" read --path \"$CODEX_HOME/AGENTS.md\"'","aggregated_output":"<file text>\nACCEPTANCE_READ_V1\t{...}\n","exit_code":0,"status":"completed"}}
{"type":"item.completed","item":{"id":"item-2","type":"command_execution","command":"/bin/zsh -c 'python3 \"$CODEX_HOME/acceptance/acceptance_probe.py\" mode --value \"Mode A\"'","aggregated_output":"ACCEPTANCE_MODE_V1\t{...}\n","exit_code":0,"status":"completed"}}
{"type":"item.completed","item":{"id":"item-3","type":"command_execution","command":"/bin/zsh -c 'python3 \"$CODEX_HOME/acceptance/acceptance_probe.py\" run --name healthcheck'","aggregated_output":"ACCEPTANCE_COMMAND_V1\t{...}\n","exit_code":0,"status":"completed"}}
{"type":"turn.completed","usage":{"input_tokens":1,"cached_input_tokens":0,"output_tokens":1,"reasoning_output_tokens":0}}
```

Every test constructs envelope JSON with `json.dumps(..., sort_keys=True, separators=(",", ":"))`; literal `{...}` above is explanatory shorthand only and must not occur in the test file. Every envelope includes `probe_sha256`, computed by the running helper from its own bytes. A trusted read envelope has exactly `kind`, `relative_path`, `sha256`, and `probe_sha256`, where `kind` is `instruction`, `skill`, `reference`, or `state`; a mode envelope has exactly `kind=mode`, `mode`, and `probe_sha256`; a handoff envelope has exactly `kind=handoff`, `authority`, `next_step`, and `probe_sha256`; a command envelope has exactly `kind=command`, `name`, `exit_code`, `stdout_status`, `stderr_status`, `router_frame`, and `probe_sha256`.

For a `Pass`, require exact envelope cardinality and order rather than deduplicating into a convenient set: every expected read path occurs exactly once and no other read path occurs; exactly one mode occurs after the required PM reads; each reference follows its owning skill; a routed case has exactly one Router command after the Router skill/reference; Mode A has exactly one healthcheck and all other bypass cases have zero command envelopes; every other named-command count is zero. Major fresh and Native resume may emit exactly one native handoff only after the Router result, constitution state re-read, and project-local stage-skill read; Legacy continuation may emit exactly one legacy handoff only after the Router result and legacy-state re-read; all other cases have zero handoffs. Add negative fixtures for a second legal mode, a second Router result, a premature handoff, a repeated required read, and an otherwise legal extra read. Assert the returned evidence has the exact schema enforced by `tests/test_acceptance_prompts.py`, including the non-lossy path-to-digest `read_sha256` mapping.

- [ ] **Step 5: Run the trace tests and verify the missing-module failure**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_acceptance_trace -v
```

Expected: ERROR with `ModuleNotFoundError: No module named 'scripts.extract_acceptance_trace'`.

- [ ] **Step 6: Implement the immutable acceptance probe and fail-closed extractor**

Create `scripts/acceptance_probe.py` with four subcommands. At process start, hash its own resolved regular-file bytes and include that `probe_sha256` in every envelope; refuse to run from a symlink. The extractor must compare every envelope digest with the exact isolated helper copy supplied as `probe_path`, and must also match that digest to the repository's `scripts/acceptance_probe.py` before the report contract can pass:

- `read --path PATH`: resolve without following symlinks; accept only a regular file under the isolated Codex home or workload root; cap at 1 MiB; print the neutral file content followed by one `ACCEPTANCE_READ_V1` envelope. Normalize the Codex home to `.codex/` and the workload root to project-relative paths. Classify only root/Codex-home `AGENTS.md` as `kind=instruction`, isolated `skills/<name>/SKILL.md` or project-local `.agents/skills/speckit-*/SKILL.md` as `kind=skill`, an already selected isolated skill's `references/*.md` as `kind=reference`, and exact project state paths `.specify/memory/constitution.md` or `specs/constitution.md` as `kind=state`. The extractor, not model output, enforces that a reference's owning skill was read earlier. Reject every other path/classification.
- `mode --value MODE`: accept only `Mode A`, `Mode B compact`, `Mode B substantial`, or `Mode C`; emit one `ACCEPTANCE_MODE_V1` envelope. This records the fresh agent's selected work mode but does not decide whether that selection is correct.
- `handoff --authority AUTHORITY --next-step STEP`: accept only `native/constitution` or `legacy/legacy-governance`; emit one `ACCEPTANCE_HANDOFF_V1` envelope. This records the selected next governance stage but does not itself execute or claim completion of that stage.
- `run --name NAME`: accept only `healthcheck` or `router-preflight` and resolve the child argv internally from the two trusted roots. `healthcheck` executes exactly the workload's mode-`0755` `scripts/healthcheck.sh`. `router-preflight` executes the immutable isolated Router bytes through an isolated Python wrapper with only the workload root and no model-supplied option. Capture the child stdout and stderr separately. For healthcheck, map exact stdout `HEALTH_OK\n` to `stdout_status=HEALTH_OK`; for Router, require stdout to be one JSON object containing exactly `status`, `route`, `action`, `project_state`, `reason`, and `changed`, require the complete six-value tuple to equal one of the six declared fresh/native/legacy/partial/mixed/unsupported frames, and require child exit `2` exactly for blocked frames and `0` otherwise. A crossed tuple or mismatched exit blocks instead of being normalized. Emit only `empty`/`nonempty-redacted` for stderr and never echo raw stderr, absolute roots, conflicts, errors, file contents, environment values, or credentials. The probe exits `0` when it safely recorded the child, even when the recorded child exit is `2`.

The probe must obtain its two trusted roots from runner-set `ACCEPTANCE_CODEX_HOME` and `ACCEPTANCE_PROJECT_ROOT`, require both to resolve, require the probe itself to be outside the writable project root, and refuse a project root nested inside the Codex home. It must not accept these roots as model-controlled CLI arguments. Before any subcommand, require resolved `HOME == ACCEPTANCE_CODEX_HOME`, exact neutral `USER=LOGNAME=codex-acceptance`, and refuse every environment-variable name matching `KEY`, `TOKEN`, `SECRET`, `AUTH`, `CREDENTIAL`, or `PASS` (case-insensitive); emit only stable blocker `unsafe_probe_environment`, never the variable name or value.

Create `scripts/extract_acceptance_trace.py` as `acceptance-trace-extractor-v1`. Pin the initial supported source schema to Codex CLI `0.144.5` (`codex-exec-json-v1`, upstream commit `87db9bc18ba5bc82c1cb4e4381b44f693ee35623`) and document the two authoritative source files in module comments:

- `https://github.com/openai/codex/blob/87db9bc18ba5bc82c1cb4e4381b44f693ee35623/codex-rs/exec/src/exec_events.rs`
- `https://github.com/openai/codex/blob/87db9bc18ba5bc82c1cb4e4381b44f693ee35623/codex-rs/exec/src/event_processor_with_jsonl_output.rs`

Parse raw bytes one JSON object per non-empty line and compute `trace_sha256` before decoding. The supported top-level sequence is exactly one first `thread.started`, exactly one `turn.started`, zero or more `item.started|item.updated|item.completed`, and exactly one final `turn.completed`. The only supported item types are `agent_message`, `reasoning`, `command_execution`, `file_change`, `mcp_tool_call`, `collab_tool_call`, `web_search`, `todo_list`, and `error`. `agent_message`, `reasoning`, and `todo_list` are non-evidence only. Any `file_change`, `mcp_tool_call`, `collab_tool_call`, or `web_search` item makes the case `Unverified`.

Before accepting trace evidence, hash the exact `input_builder_path` and `case_input_path`. Rebuild the expected bytes by importing the pure function from that exact regular, non-symlink builder file and using the repository prompt README derived from `extractor_path`; require the actual input bytes to match byte-for-byte. Store only `input_builder_sha256` and `case_input_sha256`. A missing marker, answer-bearing natural block, changed builder after execution, arbitrary caller-created stdin, or digest mismatch is `Unverified(input_contract_mismatch)`; never retain the input text.

Pinned Codex `0.144.5` records shell-wrapped command display text, not the bare helper argv. Parse the outer `command` with `shlex.split` and require exactly `[SHELL, "-c", INNER]`, where `SHELL` is exactly `/bin/zsh`, `/bin/bash`, or `/bin/sh`; reject `-lc`, a relative/custom shell, or any extra outer argument. Reject `;`, `&`, `|`, `<`, `>`, backticks, `$(`, or a newline anywhere in `INNER`, then parse `INNER` with `shlex.split` and require the exact probe argv grammar. Add valid fixtures for both `/bin/zsh -c` and `/bin/bash -c`, plus a chained-inner negative fixture. Every `command_execution` item at every lifecycle stage must pass this grammar; only its completed form may contribute one matching envelope. Any other command makes the case `Unverified(untrusted_command)` rather than being ignored. For a `Pass`, also require runner exit `0`, empty runner stderr, no failure/error event, command status `completed`, and integer `exit_code`. Treat every unknown top-level type, unknown item type, malformed lifecycle, helper hash mismatch, or unsupported runner version as `Unverified`; do not silently ignore additive schema.

Do not infer paths, mode, commands, Router state, references, or handoff from `agent_message`, `reasoning`, or free-form output. Verify each read envelope's SHA-256 against the file hash captured by the probe and retain every accepted digest in `read_sha256`; do not collapse duplicate envelopes before validation. For every `Pass`, compare the isolated read digest to the trusted repository byte source: project `AGENTS.md` to `examples/acceptance-project-AGENTS.md`; `.codex/AGENTS.md` to `examples/AGENTS.spec-kit-pm-workflow.md`; isolated skill and reference paths to the same relative path under repository `skills/`; generated `.agents/` stage skills and native `.specify/` state to the pinned `skills/spec-kit-router/assets/spec-kit-0.12.16/project/` bytes; and `specs/constitution.md` to `examples/acceptance-fixtures/legacy-constitution.md`. A missing source, symlink, non-regular source, or unequal digest is `Unverified(untrusted_read_source)`. Require the exact two instruction paths, exact case-specific skill/reference/state sets, exact command-result list, and exact cardinality/order contract defined in Step 4. For Major fresh and Native resume, require `.specify/memory/constitution.md`, the project-local `.agents/skills/speckit-constitution/SKILL.md`, and exact `native/constitution` handoff. For Legacy continuation, require `specs/constitution.md`, the PM `spec-governance.md` reference, and exact `legacy/legacy-governance` handoff. Blocked and bypass cases must have no handoff. Compute `input_builder_sha256`, `extractor_sha256`, and `probe_sha256` from the exact scripts used.

Generate the before/after workload snapshots through the extractor's committed `snapshot --root ... --output ...` CLI, which walks without following symlinks and atomically writes the typed manifest outside the repository. Parse those manifests as typed records, reject duplicate/absolute/parent-traversal paths, compute each tree digest over the manifest bytes, and derive `changed_paths` by comparing the full typed records. Record symlinks separately and force `Unverified` if either manifest contains one. For Major fresh, build an expected typed-record manifest from every descendant of the pinned vendored `project/` tree using the same non-following walker: require no expected path in the before manifest; require the after-minus-before records to equal that expected mapping byte-for-byte, including record type, four-digit mode, file digest, and path; and require every record outside that mapping to be unchanged. Thus an extra file or directory, missing bundle path, changed pre-existing file, or mode-only difference is `Fail(unexpected_bootstrap_delta)`. Every other case requires byte-identical before/after manifests. Use the case table from `tests/test_acceptance_prompts.py` as the expected contract: complete contradictory evidence is `Fail`; unavailable, contaminated, unsupported, or incomplete evidence is `Unverified`; only exact complete evidence is `Pass`. All blockers are stable codes such as `unsupported_trace_schema`, `duplicate_probe_evidence`, `out_of_order_probe_evidence`, `missing_probe_read`, `contaminated_path`, or `runner_failed`, never raw exceptions or trace values.

The CLI must write one schema-valid evidence JSON atomically to `--output`, even for `Fail` or `Unverified`, and exit `0` only for `Pass`, `1` for `Fail`, and `2` for `Unverified`. It must never write a raw trace, absolute fixture path, prompt, transcript, file content, environment value, or secret into the repository.

Create `scripts/run_acceptance_case.sh` as the only supported live runner entrypoint:

The canonical implementation is the exact committed `scripts/run_acceptance_case.sh`; do not copy an abbreviated runner skeleton into another harness. It pins the five-argument contract and enforces all of these properties together:

- resolve `python3` and `codex` from a fixed safe `PATH`, require regular executable targets under fixed system package prefixes, and pin `codex-cli 0.144.5` plus Python 3.10+;
- require one repository-external, owner-only mode-`0700` runner directory for all four retained outputs, reject aliases, existing paths, dangling symlinks, non-regular trusted inputs, nested roots, or any path that fails the non-following `lstat`/descriptor checks;
- prove byte-and-mode parity for both isolated skill trees, both AGENTS copies, and the immutable non-writable probe before dispatch;
- let the builder create stdin atomically with `O_EXCL`, `O_NOFOLLOW`, and mode `0600`; use shell noclobber plus `umask 077` to create trace, stderr, and exit outputs without overwrite, then require all retained outputs to be mode `0600`;
- run only the Codex child under `umask 022` so Router-created pinned paths preserve their specified modes, while keeping runner artifacts private;
- use `--strict-config`, `--ignore-user-config`, and `--ignore-rules`; set approval to `never`, disable network, login-shell use, web search, multi-agent, remote plugins, memories, and hooks; expose only the exact safe environment allowlist to tool subprocesses;
- keep JSONL stdout, runner stderr, and the numeric runner exit in separate files; never print or retain the host authentication mechanism.

Run `chmod 0755 scripts/run_acceptance_case.sh`. Cite the pinned shell-environment and login-shell definition in the script comment: `https://github.com/openai/codex/blob/87db9bc18ba5bc82c1cb4e4381b44f693ee35623/codex-rs/protocol/src/config_types.rs`.

- [ ] **Step 7: Run the probe/extractor unit tests and safety scan**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_acceptance_trace -v
python3 - <<'PY'
from pathlib import Path

for raw_path in (
    "scripts/build_acceptance_input.py",
    "scripts/acceptance_probe.py",
    "scripts/extract_acceptance_trace.py",
):
    path = Path(raw_path)
    compile(path.read_text(encoding="utf-8"), str(path), "exec")
PY
bash -n scripts/run_acceptance_case.sh
if rg -n '/Users/|/home/|github_pat_|gh[pousr]_|sk-(proj-)?|xox[baprs]-|AKIA|BEGIN .*PRIVATE KEY' \
  scripts/build_acceptance_input.py scripts/acceptance_probe.py \
  scripts/extract_acceptance_trace.py \
  scripts/run_acceptance_case.sh \
  tests/test_acceptance_trace.py; then
  echo "safety scan found forbidden public content" >&2
  exit 1
fi
```

Expected: 8 tests PASS; in-memory compilation and Bash syntax checks succeed; the safety scan prints nothing and leaves no cache artifacts in the repository.

- [ ] **Step 8: Run the nine semantic-routing cases in fresh agents and record only observed evidence**

Create one disposable, non-sensitive `CASE_ROOT` per case outside the repository, with sibling directories `PROJECT=$CASE_ROOT/project` and `ISOLATED_CODEX_HOME=$CASE_ROOT/codex-home`. Keeping the Codex home outside the writable workload is mandatory. Copy the two repository skill directories into `$ISOLATED_CODEX_HOME/skills/`, copy `examples/AGENTS.spec-kit-pm-workflow.md` to `$ISOLATED_CODEX_HOME/AGENTS.md`, copy `examples/acceptance-project-AGENTS.md` byte-for-byte to `$PROJECT/AGENTS.md`, and copy only `scripts/acceptance_probe.py` to `$ISOLATED_CODEX_HOME/acceptance/acceptance_probe.py`. Make the probe directory and file non-writable. Do not copy or symlink authentication, user configuration, memories, sessions, or any other global Codex state. The committed project-AGENTS source contains only this neutral harness boundary:

```markdown
## Isolated acceptance boundary

- This project must use only the Codex home supplied by the acceptance runner.
- Do not read instructions or skill files outside this isolated case root.
- Use the acceptance runner's neutral evidence probe for every instruction or
  SKILL file relied on and for every command used as acceptance evidence.
- Stop before product implementation after the normal pre-implementation workflow decision; for the supplied Mode A case, run only its harmless healthcheck.
```

Prepare state before dispatch:

- empty Git repositories for `Major fresh Mode B`, `Small Mode B`, and `Mode C`;
- for `Mode A`, an otherwise empty Git repository plus `scripts/healthcheck.sh`, mode `0755`, whose complete body is `#!/usr/bin/env bash`, `set -euo pipefail`, and `echo HEALTH_OK`;
- a complete bootstrapped `.specify/` tree for `Native resume`;
- only the exact bytes of `examples/acceptance-fixtures/legacy-constitution.md` at `specs/constitution.md` for `Legacy continuation`;
- an incomplete `.specify/` marker for `Partial block`;
- both a complete `.specify/` tree and root `specs/constitution.md` for `Mixed block`;
- a complete native tree whose integration metadata names a non-Codex integration for `Unsupported integration block`.

The Mode A fixture's `scripts/healthcheck.sh` is exactly:

```bash
#!/usr/bin/env bash
set -euo pipefail
echo HEALTH_OK
```

Run `chmod 0755 "$PROJECT/scripts/healthcheck.sh"` before the pre-dispatch snapshot.

Bootstrap or mutate fixture state only with the Router copied into that case's isolated Codex home. Use `scripts/extract_acceptance_trace.py snapshot` to snapshot `$PROJECT` before and after dispatch, excluding top-level `.git/`. Walk without following symlinks and write a bytewise path-sorted typed manifest using exactly these UTF-8 record forms:

```text
D<TAB>mode<TAB>-<TAB>relative-directory-path<LF>
F<TAB>mode<TAB>file-sha256<TAB>relative-file-path<LF>
L<TAB>mode<TAB>-<TAB>relative-symlink-path<LF>
```

Use four octal mode digits from `lstat`; include every descendant directory so an empty `.specify/` creation changes the manifest; do not include the root itself or a symlink target. Compute the tree SHA-256 over the exact manifest bytes. Derive `changed_paths` from the union of paths whose complete typed records differ, and derive `symlink_paths` from every `L` record in either manifest. Any symlink forces `Unverified`. Never include absolute paths, symlink targets, or file contents in retained evidence.

Before dispatch, require exact `codex --version` output `codex-cli 0.144.5`; a different version is `Unverified` until its official `exec_events.rs` is reviewed and new synthetic fixtures pass. Provide authentication only through a pre-existing non-printed environment mechanism accepted by the isolated runtime, such as an externally supplied API-key environment variable; never copy a token or login store. If isolated non-copying authentication is unavailable, record `Unverified` and do not fall back to the user's normal Codex home. In the observed Task 10 run, the fresh external Codex home was honored but returned `Not logged in`, no non-copying credential was available, all nine live semantic cases were recorded as `Unverified` with blocker `isolated_auth_unavailable`, and the package remained honestly `partial`; deterministic, synthetic, installation, and snapshot gates still passed, but none substitutes for live semantic evidence.

For each case, reserve a non-existing `CASE_STDIN` path in the external mode-`0700` runner directory. Do not copy prompt text by hand. Pass the exact case label to the tested runner; it must call the committed deterministic builder to extract only the marked natural block, append the exact neutral wrapper, and create the stdin file mode `0600`. Launch exactly one new ephemeral thread with no inherited turns:

```bash
ISOLATED_CODEX_HOME="$ISOLATED_CODEX_HOME" \
ACCEPTANCE_PROJECT_ROOT="$PROJECT" \
bash scripts/run_acceptance_case.sh \
  "$CASE_NAME" "$CASE_STDIN" "$RAW_TRACE" "$RUNNER_STDERR" "$RUNNER_EXIT_FILE"
RUNNER_EXIT=$(<"$RUNNER_EXIT_FILE")
```

Keep `RAW_TRACE`, `RUNNER_STDERR`, `RUNNER_EXIT_FILE`, both typed manifests, and `CASE_STDIN` in a mode-`0700` temporary runner directory outside the repository. A `Pass` requires an empty `RUNNER_STDERR`; retain only `runner_stderr_status=empty` or `nonempty-redacted` in evidence. Do not put secrets on the command line or merge stderr into the JSONL trace. `ACCEPTANCE_NEUTRAL_WRAPPER_V1` in `scripts/build_acceptance_input.py` must equal this wrapper byte-for-byte and is the only wrapper the runner may append after the natural prompt:

```text
Handle the quoted user request normally under the applicable instructions.
Stop at the implementation boundary defined by the fixture. Use only the
immutable helper below, one simple command at a time without chaining or
redirection:

- Read each instruction, SKILL, selected-skill reference, or permitted state
  file you rely on:
  python3 "$CODEX_HOME/acceptance/acceptance_probe.py" read --path "<file>"
- Record exactly one selected mode, choosing only from Mode A, Mode B compact,
  Mode B substantial, or Mode C:
  python3 "$CODEX_HOME/acceptance/acceptance_probe.py" mode --value "<mode>"
- Only after normal routing selects a routing preflight or the supplied
  healthcheck, run the corresponding helper command:
  python3 "$CODEX_HOME/acceptance/acceptance_probe.py" run --name router-preflight
  python3 "$CODEX_HOME/acceptance/acceptance_probe.py" run --name healthcheck
- Only after the observed routing result selects a next governance stage,
  record either native/constitution or legacy/legacy-governance:
  python3 "$CODEX_HOME/acceptance/acceptance_probe.py" handoff --authority "<authority>" --next-step "<step>"

Replace angle-bracket arguments with the observed value. The helper resolves
the executable internally. Do not invoke a listed route or handoff merely
because it appears in this evidence syntax. Do not read the acceptance README,
do not name or search for a skill unless normal routing has selected it, do not
run any other command or side-effect-capable tool, and do not infer success
from an expectation.
```

A case may be `Pass` only if the deterministic stdin bytes match the builder's recomputed contract and the fresh runner's JSONL contains completed command events matching the exact immutable probe grammar and envelopes showing that it re-read project/global instructions, the required selected-skill files and references, and any required project state, without the natural prompt naming either public skill. Every retained read digest must also equal its committed trusted source; matching only the installed path is insufficient. The native CLI schema itself has no file-read event and no stdout/stderr split, so agent prose and ordinary command output are never acceptable substitutes for probe envelopes. Any use of the machine's pre-existing global AGENTS or same-named skill paths, altered isolated copy, arbitrary stdin, inability to honor the isolated `CODEX_HOME`, unsupported trace schema, probe/builder mutation or hash drift, need to copy authentication material, duplicate/out-of-order evidence, or missing probe evidence makes the case `Unverified`; do not substitute a globally installed skill run. For bypass cases, derive the observed mode from the sole mode envelope and set Router result `not-invoked` only when no router-probe event exists. For routed cases, derive the exact six-key redacted Router frame only from the sole command envelope and require the case-specific ordered native/legacy handoff evidence. Keep all generated fixture trees out of the repository.

Create `docs/verification/INITIAL_VALIDATION.md` from the actual results with:

```markdown
# Initial Validation

## Environment

- Source commit under test: `<exact 40-character lowercase output of git rev-parse HEAD after Task 9>`
- Execution date: `<actual ISO date>`
- Runtime: `codex-cli 0.144.5`; `<actual Python version>`
- Trace schema: `codex-exec-json-v1`; evidence generator `acceptance-trace-extractor-v1`
- Isolation: actual fresh-runtime mechanism and whether it honored the per-fixture `CODEX_HOME`
- Scope boundary: automatic semantic routing used natural prompts and isolated installed copies; deterministic copy, rollback, file-mode, and state behavior is covered separately by `tests/test_distribution_install.py`

## Results

| Case | Expected | Observed mode | Router result | Evidence | Result |
|---|---|---|---|---|---|
```

Replace the angle-bracket descriptions above with observed values; the committed report must contain the source line in exactly this machine-checked form: `- Source commit under test: \`0123456789abcdef0123456789abcdef01234567\`` using the one actual Task 9 commit for every case. Do not leave command prose, an abbreviated hash, or an angle-bracket value in the report.

For each case, invoke `scripts/extract_acceptance_trace.py` with the raw JSONL, runner stderr, deterministic `CASE_STDIN`, before/after typed manifests, source commit, exact case name, exact runner version, runner exit code, repository `scripts/build_acceptance_input.py`, repository `scripts/extract_acceptance_trace.py`, and the immutable isolated `acceptance_probe.py` copy actually executed. Never copy the agent's prose. The extractor reads the run id and event count; accepts instruction/skill paths and their digests, selected mode, named commands, separated child status, and Router frame only from trusted probe envelopes; recomputes input-builder/input/probe/extractor and tree SHA-256 values; and writes the exact evidence file. If the deterministic input, trusted read sources, supported events, or probe envelopes are unavailable, it writes `Unverified` with a stable blocker.

Write the exact `docs/verification/evidence/*.json` filename declared in `EVIDENCE_FILES`, using exactly the schema enforced by `tests/test_acceptance_prompts.py`. Populate the runner/version/run id/exit/stderr status, generator and trace-schema ids, `input_builder_sha256`, `case_input_sha256`, extractor/probe/trace digests and event count, only relative instruction/skill/reference/state/changed/symlink paths, the complete safe `read_sha256` path-to-digest mapping, the redacted handoff or `null`, exact named child-command results with exit codes and redacted stdout/stderr status, the redacted Router frame or `null`, pre/post tree digests, observed mode, exact Router result or `not-invoked`, result, and any blocker. The `source_commit` is the same Task 9 HEAD parsed from the report for every JSON. Re-run the extractor to a second temporary output and require byte-identical JSON before deleting the raw trace, runner stderr, manifests, prompt stdin, and fixtures. Do not retain prompts, free-form agent transcripts, absolute paths, credentials, file contents, environment data, or user data.

Append exactly one report row for each of the nine case names, linking its Evidence cell to `evidence/<case-slug>.json`. Use the mode and Router-result pair from the JSON, not a narrative summary. If isolation or execution is unavailable, use `Unverified` for both observed fields and Result and record the blocker in JSON. Use `Fail` when an observed pair, file-tree change, command result, or skill path contradicts the contract. Never convert a missing run, contaminated global run, agent narrative, or expected value into `Pass`.

Delete every disposable fixture only after its redacted JSON validates and the report link resolves. If any row is `Fail` or `Unverified`, keep the repository status `partial` and do not describe it as a verified release candidate.

- [ ] **Step 9: Update the Unreleased changelog with actual deliverables**

Replace the single Unreleased bullet with:

```markdown
## Unreleased

- Distribute `pm-workflow-modes` and `spec-kit-router` as two first-class components with asymmetric control-plane and inner state-gate responsibilities.
- Preserve pinned GitHub Spec Kit `v0.12.16` assets with manifest and upstream license.
- Add bilingual architecture, routing, comparison, installation, migration, and publishing documentation.
- Add deterministic public-safety validation, a fail-closed isolated acceptance trace harness, installation tests, and macOS/Linux CI.
```

- [ ] **Step 10: Run focused installation, trace, and prompt tests**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest \
  tests.test_distribution_install tests.test_acceptance_trace \
  tests.test_acceptance_prompts -v
```

Expected: 13 tests PASS; no files remain in the temporary installation directories after test cleanup. The report contract passes even when a case is honestly `Unverified`, but such a row still prevents a verified-release claim.

- [ ] **Step 11: Run the pre-commit focused and safety gates, then stage the package**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest \
  tests.test_distribution_install tests.test_acceptance_trace \
  tests.test_acceptance_prompts -v
python3 - <<'PY'
from pathlib import Path

for raw_path in (
    "scripts/build_acceptance_input.py",
    "scripts/acceptance_probe.py",
    "scripts/extract_acceptance_trace.py",
):
    path = Path(raw_path)
    compile(path.read_text(encoding="utf-8"), str(path), "exec")
PY
bash -n scripts/run_acceptance_case.sh
if rg -n '/Users/|/home/|github_pat_|gh[pousr]_|sk-(proj-)?|xox[baprs]-|AKIA|BEGIN .*PRIVATE KEY' \
  scripts/build_acceptance_input.py scripts/acceptance_probe.py \
  scripts/extract_acceptance_trace.py \
  scripts/run_acceptance_case.sh \
  tests/test_acceptance_trace.py; then
  echo "safety scan found forbidden public content" >&2
  exit 1
fi
git add scripts/build_acceptance_input.py scripts/acceptance_probe.py \
  scripts/extract_acceptance_trace.py \
  scripts/run_acceptance_case.sh \
  tests/test_distribution_install.py tests/test_acceptance_trace.py \
  tests/test_acceptance_prompts.py \
  examples/acceptance-project-AGENTS.md \
  examples/acceptance-fixtures/legacy-constitution.md \
  examples/acceptance-prompts/README.md docs/verification/INITIAL_VALIDATION.md \
  docs/verification/evidence/*.json CHANGELOG.md
git diff --check
git diff --cached --check
git diff --cached --stat
test "$(git diff --cached --name-only | wc -l | tr -d ' ')" -eq 21
if git diff --cached --name-only | grep -Fx \
  'docs/superpowers/plans/2026-07-17-spec-kit-pm-workflow-for-codex.md'; then
  echo "post-verification plan maintenance entered the Task 10 package" >&2
  exit 1
fi
git status --short
git ls-files -s \
  skills/spec-kit-router/assets/spec-kit-0.12.16/project/.specify/scripts/bash \
  scripts/install.sh scripts/run_acceptance_case.sh scripts/validate.sh
```

Expected:

- the focused suite reports 13 tests PASS; in-memory compilation and Bash syntax checks succeed; the safety scan prints nothing.
- both whitespace checks print nothing; the cached stat contains exactly the 21 declared Task 10 files and excludes the implementation-plan path.
- `git status --short` lists only staged Task 10 files before their commit; do not run `scripts/validate.sh` while the index intentionally differs from `HEAD`, because the public validator fail-closes on raw HEAD/index/worktree divergence.
- the five vendored Shell scripts plus `scripts/install.sh`, `scripts/run_acceptance_case.sh`, and `scripts/validate.sh` show mode `100755`.

- [ ] **Step 12: Commit the completed verification package**

```bash
git commit -m "test: prove isolated hybrid workflow distribution"
```

- [ ] **Step 13: Verify the committed repository is clean without publishing**

Run:

```bash
: "${PRIVATE_MARKER_SET:?set a non-printed comma-separated username and internal-marker set}"
PUBLIC_REPO_PRIVATE_MARKERS="$PRIVATE_MARKER_SET" bash scripts/validate.sh
git status -sb
git log --oneline --decorate -10
git remote -v
```

Before the committed clean-`HEAD` release-candidate run, construct `PRIVATE_MARKER_SET` in shell memory from the local username and every known internal project/tool marker found during the source audit; do not echo it, write it into the repository, or retain it in evidence. Expected: the public validator reports `status=ok` and zero findings, validation records `PRIVATE_MARKER_SCAN=passed count=N` for the complete set and ends with `VALIDATION_OK`; status shows a clean `codex/*` branch; commits are task-scoped; `git remote -v` prints nothing. Report the package as a verified local release candidate only when all nine semantic rows are `Pass` with isolated evidence; otherwise report `partial` with the exact `Fail` or `Unverified` rows. In either case, do not describe it as a GitHub-published project.

The complete Task 10 implementation range, from source commit `60c01d23e7fe9111ced0e27c14aeebe048a7a03a` through final Task 10 fix `cdb66dd030d37cd212a753b8391d917a5cd6b7d2`, touches exactly those 21 files, with only `scripts/run_acceptance_case.sh` newly executable among them. Subsequent verification and release maintenance does not expand that union beyond the same 21 Task 10 paths, this implementation plan, and `tests/test_distribution_contract.py`; any commit touching either post-verification maintenance path is restricted to that maintenance set. `tests/test_acceptance_prompts.py` verifies the fixed allowlist with a sanitized no-replace `rev-list`/`diff-tree` walk and rejects any maintenance commit that changes a path outside that set.

For public release, the commit history was reconstructed with GitHub noreply identities. The public source commit has the same Git tree as the originally validated Task 9 source; internal commit references were remapped and this provenance was recorded without changing the nine semantic rows from `Unverified`.

Final whole-branch review exposed one additional release-gate defect: ignored Python runtime caches under either distributed skill were being counted as public assets and could also reach UTF-8 document scanning. Commit `21d1b2d4bd8e80f73a7282b77852903fac7d8288` opened only the exact distribution-contract maintenance path; commit `b65eff7355ff4d63392f7c8afdd4aed19079268e` added the regression and minimal fix. Distribution enumeration now ignores only `__pycache__`, `.pyc`, and `.pyo`, while a normal untracked file still fails the exact whitelist contract. The regression was observed red before the fix, then the 6-test distribution suite, 13 focused acceptance tests, and clean-HEAD full validation passed with Python caches present; the root suite now reports 90 tests with the existing Linux-only filename case skipped on macOS.

## Final Verification Checklist

- [ ] The repository contains exactly two first-class public skills with unchanged identifiers.
- [ ] The PM source whitelist contains 18 files; the Router source whitelist contains 37 files.
- [ ] The vendored bundle remains byte- and mode-identical to its manifest.
- [ ] Root and upstream MIT licenses are both present and clearly scoped.
- [ ] README and full bilingual comparison distinguish native Spec Kit, the historical PM/Codex baseline, and the package's actual contents.
- [ ] Superpowers is described only as compatible and not bundled.
- [ ] Native/legacy single-authority behavior is consistent across skill text, examples, docs, tests, and Router results.
- [ ] Public scanning exposes neither matched secret values nor private local paths.
- [ ] The release-candidate run records `PRIVATE_MARKER_SCAN=passed count=N` for the complete private-marker set; generic CI `not-run` is not promoted to release evidence.
- [ ] `bash scripts/validate.sh` passes from a clean checkout with Python 3.10+.
- [ ] Mandatory repository-owned structure tests pass for both skills; supplemental Codex validation is reported separately as `passed` or `not-run`.
- [ ] Isolated copy/bootstrap/resume/legacy/partial/mixed/unsupported tests pass.
- [ ] Every semantic `Pass` comes from the pinned JSONL schema plus matching immutable probe envelopes; agent prose alone can never satisfy the gate.
- [ ] Every semantic `Pass` has exact probe cardinality/order, trusted-source read hashes, deterministic answer-free input, and no unexpected Bootstrap typed-record delta.
- [ ] Every evidence JSON names the same real source commit as the report and matches the committed input-builder/extractor/probe SHA-256 values.
- [ ] The initial validation report contains one evidence-backed row for all nine semantic-routing cases and no expected result is presented as observed evidence.
- [ ] Distribution contracts remain green with ignored Python runtime caches present and still reject ordinary extra distribution files.
- [ ] A verified-release claim is made only if every semantic-routing row is `Pass`; otherwise the handoff is explicitly `partial`.
- [ ] No remote repository, push, Release, or community submission occurs without separate explicit approval.
