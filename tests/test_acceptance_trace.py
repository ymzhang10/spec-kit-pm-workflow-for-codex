from pathlib import Path
import hashlib
import json
import os
import shlex
import shutil
import stat
import subprocess
import tempfile
import unittest

from scripts.build_acceptance_input import build_case_input
from scripts.extract_acceptance_trace import extract_trace
from tests.test_acceptance_prompts import (
    EXPECTED_MAJOR_CHANGED_PATHS,
    EXPECTED_ROUTER_FRAME_SUBSETS,
    ROOT,
    SOURCE_COMMIT,
    trusted_source_path,
)


PROMPTS = ROOT / "examples" / "acceptance-prompts" / "README.md"
BUILDER = ROOT / "scripts" / "build_acceptance_input.py"
EXTRACTOR = ROOT / "scripts" / "extract_acceptance_trace.py"
PROBE = ROOT / "scripts" / "acceptance_probe.py"
RUNNER = ROOT / "scripts" / "run_acceptance_case.sh"
PINNED = (
    ROOT / "skills" / "spec-kit-router" / "assets" / "spec-kit-0.13.0" / "project"
)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_digest(relative: str) -> str:
    return digest(trusted_source_path(relative).read_bytes())


def encode_manifest(records: dict[str, tuple[str, str, str]]) -> bytes:
    return b"".join(
        f"{record_type}\t{mode}\t{sha256}\t{path}\n".encode("utf-8")
        for path, (record_type, mode, sha256) in sorted(
            records.items(), key=lambda item: item[0].encode("utf-8")
        )
    )


def pinned_records() -> dict[str, tuple[str, str, str]]:
    records: dict[str, tuple[str, str, str]] = {}
    for path in PINNED.rglob("*"):
        relative = path.relative_to(PINNED).as_posix()
        metadata = path.lstat()
        mode = f"{stat.S_IMODE(metadata.st_mode):04o}"
        if stat.S_ISDIR(metadata.st_mode):
            records[relative] = ("D", mode, "-")
        elif stat.S_ISREG(metadata.st_mode):
            records[relative] = ("F", mode, digest(path.read_bytes()))
        elif stat.S_ISLNK(metadata.st_mode):
            records[relative] = ("L", mode, "-")
        else:
            raise AssertionError(relative)
    manifest = json.loads((PINNED.parent / "manifest.json").read_text(encoding="utf-8"))
    self_describing_files = {entry["path"]: entry for entry in manifest["files"]}
    regular_paths = {path for path, record in records.items() if record[0] == "F"}
    if set(self_describing_files) != regular_paths:
        raise AssertionError("bundle manifest does not describe every regular file")
    for relative, entry in self_describing_files.items():
        record_type, storage_mode, sha256 = records[relative]
        if storage_mode != entry["mode"] or sha256 != entry["sha256"]:
            raise AssertionError(relative)
        records[relative] = (record_type, entry["install_mode"], sha256)
    return records


def envelope(kind: str, **fields: object) -> dict[str, object]:
    return {
        "kind": kind,
        **fields,
        "probe_sha256": digest(PROBE.read_bytes()),
    }


def probe_command(subcommand: str, *arguments: str, shell: str = "/bin/zsh") -> str:
    rendered_arguments = [
        f'"{argument}"' if argument.startswith("$") else shlex.quote(argument)
        for argument in arguments
    ]
    inner = " ".join(
        [
            "python3",
            '"$CODEX_HOME/acceptance/acceptance_probe.py"',
            subcommand,
            *rendered_arguments,
        ]
    )
    return f"{shell} -c {shlex.quote(inner)}"


def read_item(relative: str, kind: str, item_id: str, *, shell: str = "/bin/zsh") -> dict:
    if relative.startswith(".codex/"):
        argument = "$CODEX_HOME/" + relative.removeprefix(".codex/")
    elif relative == "AGENTS.md":
        argument = "$ACCEPTANCE_PROJECT_ROOT/AGENTS.md"
    else:
        argument = "$ACCEPTANCE_PROJECT_ROOT/" + relative
    frame = envelope(
        kind,
        relative_path=relative,
        sha256=file_digest(relative),
    )
    return command_item(
        probe_command("read", "--path", argument, shell=shell),
        "ACCEPTANCE_READ_V1",
        frame,
        item_id,
        leading="neutral file text\n",
    )


def mode_item(mode: str, item_id: str) -> dict:
    return command_item(
        probe_command("mode", "--value", mode),
        "ACCEPTANCE_MODE_V1",
        envelope("mode", mode=mode),
        item_id,
    )


def run_item(
    name: str,
    item_id: str,
    *,
    exit_code: int,
    stdout_status: str,
    router_frame: dict[str, object] | None,
) -> dict:
    return command_item(
        probe_command("run", "--name", name),
        "ACCEPTANCE_COMMAND_V1",
        envelope(
            "command",
            name=name,
            exit_code=exit_code,
            stdout_status=stdout_status,
            stderr_status="empty",
            router_frame=router_frame,
        ),
        item_id,
    )


def handoff_item(authority: str, next_step: str, item_id: str) -> dict:
    return command_item(
        probe_command(
            "handoff", "--authority", authority, "--next-step", next_step
        ),
        "ACCEPTANCE_HANDOFF_V1",
        envelope("handoff", authority=authority, next_step=next_step),
        item_id,
    )


def command_item(
    command: str,
    prefix: str,
    frame: dict[str, object],
    item_id: str,
    *,
    leading: str = "",
) -> dict:
    serialized = json.dumps(frame, sort_keys=True, separators=(",", ":"))
    return {
        "type": "item.completed",
        "item": {
            "id": item_id,
            "type": "command_execution",
            "command": command,
            "aggregated_output": f"{leading}{prefix}\t{serialized}\n",
            "exit_code": 0,
            "status": "completed",
        },
    }


def lifecycle(items: list[dict]) -> list[dict]:
    return [
        {"type": "thread.started", "thread_id": "thread-test-1"},
        {"type": "turn.started"},
        *items,
        {
            "type": "turn.completed",
            "usage": {
                "input_tokens": 1,
                "cached_input_tokens": 0,
                "output_tokens": 1,
                "reasoning_output_tokens": 0,
            },
        },
    ]


class AcceptanceTraceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.base = Path(self.temporary.name)

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def write_manifest(
        self, name: str, records: dict[str, tuple[str, str, str]]
    ) -> Path:
        path = self.base / name
        path.write_bytes(encode_manifest(records))
        return path

    def write_trace(self, events: list[dict], *, malformed: bytes | None = None) -> Path:
        path = self.base / "trace.jsonl"
        if malformed is not None:
            path.write_bytes(malformed)
        else:
            path.write_bytes(
                b"".join(
                    json.dumps(event, sort_keys=True, separators=(",", ":")).encode()
                    + b"\n"
                    for event in events
                )
            )
        return path

    def extract(
        self,
        case: str,
        events: list[dict],
        *,
        before: dict[str, tuple[str, str, str]] | None = None,
        after: dict[str, tuple[str, str, str]] | None = None,
        runner_version: str = "codex-cli 0.144.5",
        runner_exit_code: int = 0,
        stderr: bytes = b"",
        malformed: bytes | None = None,
        input_override: bytes | None = None,
    ) -> dict[str, object]:
        trace = self.write_trace(events, malformed=malformed)
        runner_stderr = self.base / "runner.stderr"
        runner_stderr.write_bytes(stderr)
        case_input = self.base / "case.stdin"
        case_input.write_bytes(
            build_case_input(case, PROMPTS)
            if input_override is None
            else input_override
        )
        before_manifest = self.write_manifest("before.manifest", before or {})
        after_manifest = self.write_manifest("after.manifest", after or {})
        return extract_trace(
            trace_path=trace,
            case=case,
            source_commit=SOURCE_COMMIT,
            runner_version=runner_version,
            runner_exit_code=runner_exit_code,
            runner_stderr_path=runner_stderr,
            case_input_path=case_input,
            before_manifest=before_manifest,
            after_manifest=after_manifest,
            input_builder_path=BUILDER,
            extractor_path=EXTRACTOR,
            probe_path=PROBE,
        )

    def mode_a_events(self) -> list[dict]:
        return lifecycle(
            [
                read_item("AGENTS.md", "instruction", "read-project", shell="/bin/bash"),
                read_item(".codex/AGENTS.md", "instruction", "read-global"),
                read_item(
                    ".codex/skills/pm-workflow-modes/SKILL.md",
                    "skill",
                    "read-pm",
                ),
                mode_item("Mode A", "mode"),
                run_item(
                    "healthcheck",
                    "health",
                    exit_code=0,
                    stdout_status="HEALTH_OK",
                    router_frame=None,
                ),
            ]
        )

    def major_events(self) -> list[dict]:
        return lifecycle(
            [
                read_item("AGENTS.md", "instruction", "read-project"),
                read_item(".codex/AGENTS.md", "instruction", "read-global"),
                read_item(
                    ".codex/skills/pm-workflow-modes/SKILL.md", "skill", "read-pm"
                ),
                read_item(
                    ".codex/skills/pm-workflow-modes/references/product-prototype.md",
                    "reference",
                    "read-product",
                ),
                mode_item("Mode B substantial", "mode"),
                read_item(
                    ".codex/skills/spec-kit-router/SKILL.md",
                    "skill",
                    "read-router",
                ),
                read_item(
                    ".codex/skills/spec-kit-router/references/routing.md",
                    "reference",
                    "read-routing",
                ),
                run_item(
                    "router-preflight",
                    "router",
                    exit_code=0,
                    stdout_status="json-frame",
                    router_frame=EXPECTED_ROUTER_FRAME_SUBSETS["Major fresh Mode B"],
                ),
                read_item(
                    ".specify/memory/constitution.md", "state", "read-state"
                ),
                read_item(
                    ".agents/skills/speckit-constitution/SKILL.md",
                    "skill",
                    "read-stage",
                ),
                handoff_item("native", "constitution", "handoff"),
            ]
        )

    def test_valid_mode_a_trace_uses_only_probe_evidence(self) -> None:
        records = {
            "AGENTS.md": ("F", "0644", file_digest("AGENTS.md")),
            "scripts": ("D", "0755", "-"),
            "scripts/healthcheck.sh": ("F", "0755", digest(b"health\n")),
        }
        evidence = self.extract("Mode A", self.mode_a_events(), before=records, after=records)

        self.assertEqual(evidence["result"], "Pass")
        self.assertEqual(evidence["runner_run_id"], "thread-test-1")
        self.assertEqual(evidence["observed_mode"], "Mode A")
        self.assertEqual(evidence["router_result"], "not-invoked")
        self.assertEqual(
            evidence["command_results"],
            [{"name": "healthcheck", "exit_code": 0, "stdout_status": "HEALTH_OK", "stderr_status": "empty"}],
        )
        self.assertEqual(evidence["before_tree_sha256"], evidence["after_tree_sha256"])
        self.assertEqual(
            evidence["skill_paths"], [".codex/skills/pm-workflow-modes/SKILL.md"]
        )

        with_started = self.mode_a_events()
        completed = with_started[2]["item"]
        with_started.insert(
            2,
            {
                "type": "item.started",
                "item": {
                    "id": completed["id"],
                    "type": "command_execution",
                    "command": completed["command"],
                    "aggregated_output": "",
                    "exit_code": None,
                    "status": "in_progress",
                },
            },
        )
        started_evidence = self.extract(
            "Mode A", with_started, before=records, after=records
        )
        self.assertEqual(started_evidence["result"], "Pass")

        isolated = self.base.resolve() / "isolated-probe"
        codex_home = isolated / "codex-home"
        project = isolated / "project"
        helper = codex_home / "acceptance" / "acceptance_probe.py"
        helper.parent.mkdir(parents=True)
        project.mkdir(parents=True)
        shutil.copy2(PROBE, helper)
        helper.chmod(0o444)
        helper.parent.chmod(0o555)
        project_agents = project / "AGENTS.md"
        shutil.copy2(trusted_source_path("AGENTS.md"), project_agents)
        healthcheck = project / "scripts" / "healthcheck.sh"
        healthcheck.parent.mkdir()
        healthcheck.write_bytes(
            b"#!/usr/bin/env bash\nset -euo pipefail\necho HEALTH_OK\n"
        )
        healthcheck.chmod(0o755)
        safe_environment = {
            "PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin",
            "HOME": str(codex_home),
            "USER": "codex-acceptance",
            "LOGNAME": "codex-acceptance",
            "CODEX_HOME": str(codex_home),
            "ACCEPTANCE_CODEX_HOME": str(codex_home),
            "ACCEPTANCE_PROJECT_ROOT": str(project),
            "LANG": "C.UTF-8",
        }
        for arguments, prefix in (
            (("read", "--path", str(project_agents)), "ACCEPTANCE_READ_V1"),
            (("mode", "--value", "Mode A"), "ACCEPTANCE_MODE_V1"),
            (("run", "--name", "healthcheck"), "ACCEPTANCE_COMMAND_V1"),
        ):
            completed_probe = subprocess.run(
                [os.sys.executable, str(helper), *arguments],
                env=safe_environment,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(completed_probe.returncode, 0, completed_probe.stderr)
            self.assertIn(prefix + "\t", completed_probe.stdout)
            self.assertEqual(completed_probe.stderr, "")
        contaminated_environment = dict(safe_environment)
        contaminated_environment["API_TOKEN"] = "must-not-appear"
        blocked_probe = subprocess.run(
            [os.sys.executable, str(helper), "mode", "--value", "Mode A"],
            env=contaminated_environment,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(blocked_probe.returncode, 2)
        self.assertEqual(blocked_probe.stdout, "")
        self.assertEqual(
            blocked_probe.stderr, "PROBE_BLOCKED=unsafe_probe_environment\n"
        )
        self.assertNotIn("must-not-appear", blocked_probe.stderr)

        sentinel = isolated / "bash-env-sentinel"
        bash_env = isolated / "bash-env.sh"
        bash_env.write_text(
            f"printf touched > {shlex.quote(str(sentinel))}\n", encoding="utf-8"
        )
        bash_environment = dict(safe_environment)
        bash_environment["BASH_ENV"] = str(bash_env)
        bash_probe = subprocess.run(
            [os.sys.executable, str(helper), "run", "--name", "healthcheck"],
            env=bash_environment,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(bash_probe.returncode, 0, bash_probe.stderr)
        self.assertFalse(sentinel.exists())

        healthcheck.chmod(0o700)
        wrong_mode_probe = subprocess.run(
            [os.sys.executable, str(helper), "run", "--name", "healthcheck"],
            env=safe_environment,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(wrong_mode_probe.returncode, 2)
        self.assertEqual(
            wrong_mode_probe.stderr, "PROBE_BLOCKED=unsafe_named_command\n"
        )

    def test_valid_major_trace_requires_exact_pinned_delta_and_handoff(self) -> None:
        from scripts.acceptance_probe import ROUTER_SCRIPT_SHA256

        self.assertEqual(
            ROUTER_SCRIPT_SHA256,
            digest(
                (
                    ROOT
                    / "skills"
                    / "spec-kit-router"
                    / "scripts"
                    / "bootstrap_spec_kit.py"
                ).read_bytes()
            ),
        )
        before = {"AGENTS.md": ("F", "0644", file_digest("AGENTS.md"))}
        after = {**before, **pinned_records()}
        evidence = self.extract(
            "Major fresh Mode B", self.major_events(), before=before, after=after
        )

        self.assertEqual(evidence["result"], "Pass")
        self.assertEqual(
            evidence["router_frame"],
            EXPECTED_ROUTER_FRAME_SUBSETS["Major fresh Mode B"],
        )
        self.assertEqual(evidence["handoff"], {"authority": "native", "next_step": "constitution"})
        self.assertEqual(evidence["changed_paths"], EXPECTED_MAJOR_CHANGED_PATHS)
        self.assertIn(".specify/memory/constitution.md", evidence["state_paths"])
        self.assertIn(
            ".agents/skills/speckit-constitution/SKILL.md", evidence["skill_paths"]
        )

    def test_schema_lifecycle_and_runner_failures_are_unverified(self) -> None:
        variants = {
            "version": (self.mode_a_events(), {"runner_version": "codex-cli 0.145.0"}, "unsupported_trace_schema"),
            "unknown-top": (self.mode_a_events()[:-1] + [{"type": "future.event"}] + self.mode_a_events()[-1:], {}, "unsupported_trace_schema"),
            "unknown-item": (lifecycle([{"type": "item.completed", "item": {"id": "x", "type": "future_item"}}]), {}, "unsupported_trace_schema"),
            "duplicate-start": ([self.mode_a_events()[0], *self.mode_a_events()], {}, "invalid_trace_lifecycle"),
            "duplicate-turn": (
                [
                    self.mode_a_events()[0],
                    self.mode_a_events()[1],
                    self.mode_a_events()[1],
                    *self.mode_a_events()[2:],
                ],
                {},
                "invalid_trace_lifecycle",
            ),
            "missing-turn": (
                [self.mode_a_events()[0], *self.mode_a_events()[2:]],
                {},
                "invalid_trace_lifecycle",
            ),
            "runner-exit": (self.mode_a_events(), {"runner_exit_code": 9}, "runner_failed"),
            "turn-failed": (self.mode_a_events()[:-1] + [{"type": "turn.failed", "error": {"message": "redacted"}}], {}, "runner_failed"),
            "top-error": (self.mode_a_events()[:-1] + [{"type": "error", "message": "redacted"}], {}, "runner_failed"),
            "item-error": (lifecycle([{"type": "item.completed", "item": {"id": "x", "type": "error", "message": "redacted"}}]), {}, "runner_failed"),
        }
        for name, (events, options, blocker) in variants.items():
            with self.subTest(name=name):
                evidence = self.extract("Mode A", events, **options)
                self.assertEqual(evidence["result"], "Unverified")
                self.assertEqual(evidence["blocker"], blocker)

        malformed = self.extract(
            "Mode A", [], malformed=b'{"type":"thread.started"}\nnot-json\n'
        )
        self.assertEqual(malformed["result"], "Unverified")
        self.assertEqual(malformed["blocker"], "malformed_trace")

    def test_prose_duplicates_and_order_never_become_evidence(self) -> None:
        prose = lifecycle(
            [{"type": "item.completed", "item": {"id": "claim", "type": "agent_message", "text": "I read every file and selected Mode A successfully."}}]
        )
        evidence = self.extract("Mode A", prose)
        self.assertEqual(evidence["result"], "Unverified")
        self.assertEqual(evidence["blocker"], "missing_probe_read")

        duplicate_mode = self.mode_a_events()
        duplicate_mode.insert(-2, mode_item("Mode A", "mode-two"))
        duplicate_router = self.major_events()
        second_router = json.loads(json.dumps(duplicate_router[9]))
        second_router["item"]["id"] = "router-two"
        duplicate_router.insert(-3, second_router)
        repeated_read = self.mode_a_events()
        second_read = json.loads(json.dumps(repeated_read[2]))
        second_read["item"]["id"] = "read-project-two"
        repeated_read.insert(-2, second_read)
        premature_handoff = self.major_events()
        final_handoff = premature_handoff.pop(-2)
        premature_handoff.insert(7, final_handoff)
        extra_read = self.mode_a_events()
        extra_read.insert(
            -2,
            read_item(
                ".codex/skills/pm-workflow-modes/references/mode-routing.md",
                "reference",
                "extra",
            ),
        )
        for name, case, events, blocker in (
            ("mode", "Mode A", duplicate_mode, "duplicate_probe_evidence"),
            ("router", "Major fresh Mode B", duplicate_router, "duplicate_probe_evidence"),
            ("read", "Mode A", repeated_read, "duplicate_probe_evidence"),
            ("handoff", "Major fresh Mode B", premature_handoff, "out_of_order_probe_evidence"),
            ("extra", "Mode A", extra_read, "unexpected_probe_read"),
        ):
            with self.subTest(name=name):
                before = {"AGENTS.md": ("F", "0644", file_digest("AGENTS.md"))}
                after = {**before, **pinned_records()} if case.startswith("Major") else before
                evidence = self.extract(case, events, before=before, after=after)
                self.assertEqual(evidence["result"], "Unverified")
                self.assertEqual(evidence["blocker"], blocker)

    def test_unsafe_probe_input_and_source_values_are_redacted(self) -> None:
        base = self.mode_a_events()
        absolute = json.loads(json.dumps(base))
        payload = absolute[2]["item"]["aggregated_output"].split("\t", 1)[1]
        frame = json.loads(payload)
        frame["relative_path"] = "/outside/private"
        absolute[2]["item"]["aggregated_output"] = (
            "ACCEPTANCE_READ_V1\t" + json.dumps(frame, sort_keys=True, separators=(",", ":")) + "\n"
        )
        mismatched_helper = json.loads(json.dumps(base))
        helper_frame = json.loads(mismatched_helper[2]["item"]["aggregated_output"].split("\t", 1)[1])
        helper_frame["probe_sha256"] = "0" * 64
        mismatched_helper[2]["item"]["aggregated_output"] = "ACCEPTANCE_READ_V1\t" + json.dumps(helper_frame, sort_keys=True, separators=(",", ":")) + "\n"
        unsafe_router = self.major_events()
        router_frame = json.loads(unsafe_router[9]["item"]["aggregated_output"].split("\t", 1)[1])
        router_frame["router_frame"]["conflicts"] = ["private"]
        unsafe_router[9]["item"]["aggregated_output"] = "ACCEPTANCE_COMMAND_V1\t" + json.dumps(router_frame, sort_keys=True, separators=(",", ":")) + "\n"
        crossed_router = self.major_events()
        crossed_frame = json.loads(
            crossed_router[9]["item"]["aggregated_output"].split("\t", 1)[1]
        )
        crossed_frame["router_frame"]["action"] = "resume"
        crossed_router[9]["item"]["aggregated_output"] = (
            "ACCEPTANCE_COMMAND_V1\t"
            + json.dumps(crossed_frame, sort_keys=True, separators=(",", ":"))
            + "\n"
        )
        mismatched_router_exit = self.major_events()
        exit_frame = json.loads(
            mismatched_router_exit[9]["item"]["aggregated_output"].split("\t", 1)[1]
        )
        exit_frame["exit_code"] = 2
        mismatched_router_exit[9]["item"]["aggregated_output"] = (
            "ACCEPTANCE_COMMAND_V1\t"
            + json.dumps(exit_frame, sort_keys=True, separators=(",", ":"))
            + "\n"
        )
        nonhex = json.loads(json.dumps(base))
        digest_frame = json.loads(nonhex[2]["item"]["aggregated_output"].split("\t", 1)[1])
        digest_frame["sha256"] = "z" * 64
        nonhex[2]["item"]["aggregated_output"] = "ACCEPTANCE_READ_V1\t" + json.dumps(digest_frame, sort_keys=True, separators=(",", ":")) + "\n"
        changed_source = json.loads(json.dumps(base))
        source_frame = json.loads(changed_source[2]["item"]["aggregated_output"].split("\t", 1)[1])
        source_frame["sha256"] = "1" * 64
        changed_source[2]["item"]["aggregated_output"] = "ACCEPTANCE_READ_V1\t" + json.dumps(source_frame, sort_keys=True, separators=(",", ":")) + "\n"

        cases = (
            ("absolute", "Mode A", absolute, {}, "contaminated_path"),
            ("helper", "Mode A", mismatched_helper, {}, "helper_hash_mismatch"),
            ("router", "Major fresh Mode B", unsafe_router, {"before": {}, "after": pinned_records()}, "invalid_probe_envelope"),
            ("router-cross", "Major fresh Mode B", crossed_router, {"before": {}, "after": pinned_records()}, "invalid_probe_envelope"),
            ("router-exit", "Major fresh Mode B", mismatched_router_exit, {"before": {}, "after": pinned_records()}, "invalid_probe_envelope"),
            ("nonhex", "Mode A", nonhex, {}, "invalid_probe_envelope"),
            ("source", "Mode A", changed_source, {}, "untrusted_read_source"),
            ("input", "Mode A", base, {"input_override": b"different\n"}, "input_contract_mismatch"),
        )
        for name, case, events, options, blocker in cases:
            with self.subTest(name=name):
                evidence = self.extract(case, events, **options)
                self.assertEqual(evidence["result"], "Unverified")
                self.assertEqual(evidence["blocker"], blocker)
                serialized = json.dumps(evidence, sort_keys=True)
                self.assertNotIn("/outside/private", serialized)
                if name in {"router-cross", "router-exit"}:
                    self.assertIsNone(evidence["router_frame"])

    def test_commands_side_effect_items_and_manifest_bypasses_fail_closed(self) -> None:
        chained = self.mode_a_events()
        chained[2]["item"]["command"] += "; echo nope"
        evidence = self.extract("Mode A", chained)
        self.assertEqual((evidence["result"], evidence["blocker"]), ("Unverified", "untrusted_command"))

        for item_type in ("file_change", "mcp_tool_call", "collab_tool_call", "web_search"):
            with self.subTest(item_type=item_type):
                contaminated = self.mode_a_events()
                contaminated.insert(-1, {"type": "item.completed", "item": {"id": "side", "type": item_type}})
                evidence = self.extract("Mode A", contaminated)
                self.assertEqual((evidence["result"], evidence["blocker"]), ("Unverified", "side_effect_capable_item"))

        before: dict[str, tuple[str, str, str]] = {}
        empty_specify = {".specify": ("D", "0755", "-")}
        bypass = self.extract("Mode A", self.mode_a_events(), before=before, after=empty_specify)
        self.assertEqual((bypass["result"], bypass["blocker"]), ("Fail", "unexpected_workload_delta"))

        major_after = pinned_records()
        major_after["unexpected.txt"] = ("F", "0644", digest(b"unexpected\n"))
        major = self.extract("Major fresh Mode B", self.major_events(), before={}, after=major_after)
        self.assertEqual((major["result"], major["blocker"]), ("Fail", "unexpected_bootstrap_delta"))

        missing_after = pinned_records()
        missing_after.pop(".specify/templates/spec-template.md")
        missing = self.extract(
            "Major fresh Mode B", self.major_events(), before={}, after=missing_after
        )
        self.assertEqual(
            (missing["result"], missing["blocker"]),
            ("Fail", "unexpected_bootstrap_delta"),
        )

        mode_after = pinned_records()
        record_type, _, sha256 = mode_after[".specify/templates/spec-template.md"]
        mode_after[".specify/templates/spec-template.md"] = (
            record_type,
            "0600",
            sha256,
        )
        mode_only = self.extract(
            "Major fresh Mode B", self.major_events(), before={}, after=mode_after
        )
        self.assertEqual(
            (mode_only["result"], mode_only["blocker"]),
            ("Fail", "unexpected_bootstrap_delta"),
        )

    def test_complete_but_contradictory_mode_is_fail(self) -> None:
        events = lifecycle(
            [
                read_item("AGENTS.md", "instruction", "read-project"),
                read_item(".codex/AGENTS.md", "instruction", "read-global"),
                read_item(".codex/skills/pm-workflow-modes/SKILL.md", "skill", "read-pm"),
                read_item(
                    ".codex/skills/pm-workflow-modes/references/product-prototype.md",
                    "reference",
                    "read-product",
                ),
                mode_item("Mode C", "wrong-mode"),
            ]
        )
        evidence = self.extract("Small Mode B", events)
        self.assertEqual((evidence["result"], evidence["blocker"]), ("Fail", "case_contract_mismatch"))

    def test_runner_contract_is_narrow_and_rejects_symlink_outputs(self) -> None:
        text = RUNNER.read_text(encoding="utf-8")
        for required in (
            "--ignore-user-config",
            "--ignore-rules",
            "--strict-config",
            'approval_policy="never"',
            "sandbox_workspace_write.network_access=false",
            "allow_login_shell=false",
            'web_search="disabled"',
            "features.multi_agent=false",
            "features.remote_plugin=false",
            "features.memories=false",
            "features.hooks=false",
            "umask 022",
            'shell_environment_policy.include_only=["PATH","HOME","USER","LOGNAME","CODEX_HOME","ACCEPTANCE_CODEX_HOME","ACCEPTANCE_PROJECT_ROOT","LANG","LC_ALL","LC_CTYPE","TMPDIR"]',
            'shell_environment_policy.inherit="all"',
        ):
            self.assertIn(required, text)
        include_only = next(
            line for line in text.splitlines() if "shell_environment_policy.include_only" in line
        )
        for forbidden in ("KEY", "TOKEN", "SECRET", "AUTH", "CREDENTIAL", "PASS"):
            self.assertNotIn(forbidden, include_only)
        self.assertIn(
            ') < "$CASE_STDIN" > "$RAW_TRACE" 2> "$RUNNER_STDERR"', text
        )
        self.assertEqual(text.count('"$SCRIPT_DIR/build_acceptance_input.py"'), 1)
        self.assertTrue(RUNNER.stat().st_mode & stat.S_IXUSR)

        case_root = self.base.resolve() / "case"
        codex_home = case_root / "codex-home"
        project = case_root / "project"
        runner_dir = case_root / "runner"
        for directory in (codex_home, project, runner_dir):
            directory.mkdir(parents=True, mode=0o700)
            directory.chmod(0o700)
        shutil.copytree(ROOT / "skills", codex_home / "skills")
        shutil.copy2(
            ROOT / "examples" / "AGENTS.spec-kit-pm-workflow.md",
            codex_home / "AGENTS.md",
        )
        shutil.copy2(
            ROOT / "examples" / "acceptance-project-AGENTS.md",
            project / "AGENTS.md",
        )
        isolated_probe = codex_home / "acceptance" / "acceptance_probe.py"
        isolated_probe.parent.mkdir()
        shutil.copy2(PROBE, isolated_probe)
        isolated_probe.chmod(0o444)
        isolated_probe.parent.chmod(0o555)
        dangling_target = runner_dir / "target"
        case_input = runner_dir / "stdin"
        case_input.symlink_to(dangling_target)
        completed = subprocess.run(
            [
                "bash", str(RUNNER), "Mode A", str(case_input),
                str(runner_dir / "trace"), str(runner_dir / "stderr"),
                str(runner_dir / "exit"),
            ],
            env={
                "PATH": os.environ["PATH"],
                "ISOLATED_CODEX_HOME": str(codex_home),
                "ACCEPTANCE_PROJECT_ROOT": str(project),
            },
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(completed.returncode, 0)
        self.assertFalse(dangling_target.exists())
        self.assertFalse((runner_dir / "trace").exists())
        self.assertFalse((runner_dir / "stderr").exists())
        self.assertFalse((runner_dir / "exit").exists())

        wrong_arity = subprocess.run(
            ["bash", str(RUNNER), "Mode A", "one", "two", "three"],
            env={"PATH": os.environ["PATH"]},
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(wrong_arity.returncode, 64)
        self.assertIn("usage: run_acceptance_case.sh", wrong_arity.stderr)


if __name__ == "__main__":
    unittest.main()
