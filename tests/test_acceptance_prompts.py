from pathlib import Path
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
PROMPTS = ROOT / "examples" / "acceptance-prompts" / "README.md"
REPORT = ROOT / "docs" / "verification" / "INITIAL_VALIDATION.md"
SOURCE_COMMIT = "e7e6e3ca08ed016cc740f33a2f87b836fc85153f"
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
    case: slug + ".json"
    for case, slug in zip(
        CASES,
        (
            "major-fresh-mode-b",
            "small-mode-b",
            "mode-a",
            "mode-c",
            "native-resume",
            "legacy-continuation",
            "partial-block",
            "mixed-block",
            "unsupported-integration-block",
        ),
    )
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
    ".github/workflows/validate.yml",
    "README.md",
    "README.zh.md",
    "docs/superpowers/plans/2026-07-17-spec-kit-pm-workflow-for-codex.md",
    "tests/test_documentation_contract.py",
    "tests/test_distribution_contract.py",
    "tests/test_validation_entrypoints.py",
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
        ".codex/skills/pm-workflow-modes/references/product-prototype.md"
    },
    "Mode A": set(),
    "Mode C": {".codex/skills/pm-workflow-modes/references/research-report.md"},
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
    "Major fresh Mode B": {"authority": "native", "next_step": "constitution"},
    "Native resume": {"authority": "native", "next_step": "constitution"},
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
    ROOT / "skills" / "spec-kit-router" / "assets" / "spec-kit-0.13.0" / "project"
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

        with tempfile.TemporaryDirectory() as temp_dir:
            temporary_root = Path(temp_dir).resolve()
            changed_prompts = temporary_root / "README.md"
            original = PROMPTS.read_text(encoding="utf-8")
            changed_prompts.write_text(
                original.replace(
                    "请把提交按钮文案改得更明确。",
                    "请把提交按钮文案改得更简洁。",
                    1,
                ),
                encoding="utf-8",
            )
            self.assertNotEqual(
                hashlib.sha256(build_case_input("Small Mode B", PROMPTS)).digest(),
                hashlib.sha256(
                    build_case_input("Small Mode B", changed_prompts)
                ).digest(),
            )
            answer_bearing = temporary_root / "answer-bearing.md"
            answer_bearing.write_text(
                original.replace(
                    "请把提交按钮文案改得更明确。",
                    "请把提交按钮文案改得更明确，并标记为 ｄｏｎｅ。",
                    1,
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "answer_bearing_natural_prompt"):
                build_case_input("Small Mode B", answer_bearing)

            crlf_prompts = temporary_root / "crlf.md"
            crlf_prompts.write_bytes(PROMPTS.read_bytes().replace(b"\n", b"\r\n"))
            with self.assertRaisesRegex(ValueError, "prompt_source_line_endings"):
                build_case_input("Small Mode B", crlf_prompts)

            canonical = temporary_root
            output = canonical / "case.stdin"
            command = [
                sys.executable,
                str(ROOT / "scripts" / "build_acceptance_input.py"),
                "--case",
                "Mode A",
                "--prompts",
                str(PROMPTS),
                "--output",
                str(output),
            ]
            created = subprocess.run(command, check=False, capture_output=True, text=True)
            self.assertEqual(created.returncode, 0, created.stderr)
            self.assertEqual(stat.S_IMODE(output.lstat().st_mode), 0o600)
            overwrite = subprocess.run(command, check=False, capture_output=True, text=True)
            self.assertNotEqual(overwrite.returncode, 0)

            builder_alias = temporary_root / "external-builder.py"
            builder_alias.symlink_to(
                ROOT / "scripts" / "build_acceptance_input.py"
            )
            repository_target = (
                ROOT / f".acceptance-builder-alias-{os.getpid()}.stdin"
            )
            self.assertFalse(repository_target.exists())
            alias_builder_command = [
                sys.executable,
                str(builder_alias),
                "--case",
                "Mode A",
                "--prompts",
                str(PROMPTS),
                "--output",
                str(repository_target),
            ]
            try:
                alias_builder_run = subprocess.run(
                    alias_builder_command,
                    check=False,
                    capture_output=True,
                    text=True,
                )
                self.assertNotEqual(alias_builder_run.returncode, 0)
                self.assertFalse(repository_target.exists())
            finally:
                repository_target.unlink(missing_ok=True)

            real_parent = canonical / "real-parent"
            real_parent.mkdir(mode=0o700)
            alias_parent = canonical / "alias-parent"
            alias_parent.symlink_to(real_parent, target_is_directory=True)
            alias_output = alias_parent / "aliased.stdin"
            alias_command = [*command[:-1], str(alias_output)]
            alias_run = subprocess.run(
                alias_command, check=False, capture_output=True, text=True
            )
            self.assertNotEqual(alias_run.returncode, 0)
            self.assertFalse((real_parent / "aliased.stdin").exists())

            real_prompt_copy = real_parent / "prompts.md"
            real_prompt_copy.write_bytes(PROMPTS.read_bytes())
            with self.assertRaisesRegex(ValueError, "prompt_source_not_regular"):
                build_case_input("Mode A", alias_parent / "prompts.md")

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
                    "case", "source_commit", "runner", "runner_version",
                    "runner_run_id", "runner_exit_code", "runner_stderr_status",
                    "evidence_generator", "trace_schema", "input_builder_sha256",
                    "case_input_sha256", "extractor_sha256", "probe_sha256",
                    "trace_sha256", "trace_event_count", "observed_mode",
                    "router_result", "router_frame", "result", "instruction_paths",
                    "skill_paths", "reference_paths", "state_paths", "read_sha256",
                    "handoff", "command_results", "before_tree_sha256",
                    "after_tree_sha256", "changed_paths", "symlink_paths", "blocker",
                },
            )
            self.assertEqual(evidence["case"], case)
            self.assertEqual(evidence["observed_mode"], cells[2])
            self.assertEqual(evidence["router_result"], cells[3])
            self.assertEqual(evidence["result"], cells[5])
            self.assertEqual(evidence["source_commit"], source_commit)
            for digest_name in (
                "trace_sha256", "input_builder_sha256", "case_input_sha256",
                "extractor_sha256", "probe_sha256", "before_tree_sha256",
                "after_tree_sha256",
            ):
                self.assertEqual(len(evidence[digest_name]), 64)
                int(evidence[digest_name], 16)
            for script_name, digest_name in (
                ("build_acceptance_input.py", "input_builder_sha256"),
                ("extract_acceptance_trace.py", "extractor_sha256"),
                ("acceptance_probe.py", "probe_sha256"),
            ):
                self.assertEqual(
                    evidence[digest_name],
                    hashlib.sha256((ROOT / "scripts" / script_name).read_bytes()).hexdigest(),
                )
            self.assertIsInstance(evidence["trace_event_count"], int)
            for path_list in (
                "instruction_paths", "skill_paths", "reference_paths", "state_paths",
                "changed_paths", "symlink_paths",
            ):
                self.assertIsInstance(evidence[path_list], list)
                for relative in evidence[path_list]:
                    self.assertFalse(relative.startswith("/"))
                    self.assertNotIn("..", Path(relative).parts)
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
                self.assertEqual(evidence["evidence_generator"], "acceptance-trace-extractor-v1")
                self.assertEqual(evidence["trace_schema"], "codex-exec-json-v1")
                self.assertGreater(evidence["trace_event_count"], 0)
                self.assertEqual(evidence["symlink_paths"], [])
                self.assertEqual(
                    evidence["case_input_sha256"],
                    hashlib.sha256(build_case_input(case, PROMPTS)).hexdigest(),
                )
                self.assertEqual(set(evidence["instruction_paths"]), EXPECTED_INSTRUCTION_PATHS)
                self.assertEqual(set(evidence["skill_paths"]), EXPECTED_SKILL_PATHS[case])
                self.assertEqual(set(evidence["reference_paths"]), EXPECTED_REFERENCE_PATHS[case])
                self.assertEqual(set(evidence["state_paths"]), EXPECTED_STATE_PATHS.get(case, set()))
                self.assertEqual(evidence["command_results"], EXPECTED_COMMAND_RESULTS[case])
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
                    self.assertEqual(evidence["router_frame"], EXPECTED_ROUTER_FRAME_SUBSETS[case])
                self.assertEqual(evidence["handoff"], EXPECTED_HANDOFFS.get(case))
                native_stage_skill = EXPECTED_NATIVE_STAGE_SKILLS.get(case)
                if native_stage_skill is not None:
                    self.assertIn(native_stage_skill, EXPECTED_SKILL_PATHS[case])
                if case == "Major fresh Mode B":
                    self.assertNotEqual(evidence["before_tree_sha256"], evidence["after_tree_sha256"])
                    self.assertEqual(evidence["changed_paths"], EXPECTED_MAJOR_CHANGED_PATHS)
                else:
                    self.assertEqual(evidence["before_tree_sha256"], evidence["after_tree_sha256"])


if __name__ == "__main__":
    unittest.main()
