#!/usr/bin/env python3
"""Fail-closed extractor for pinned Codex ``exec --json`` acceptance traces.

Schema ``codex-exec-json-v1`` is pinned to Codex CLI 0.144.5 at upstream
commit 87db9bc18ba5bc82c1cb4e4381b44f693ee35623. Authoritative event sources:

https://github.com/openai/codex/blob/87db9bc18ba5bc82c1cb4e4381b44f693ee35623/codex-rs/exec/src/exec_events.rs
https://github.com/openai/codex/blob/87db9bc18ba5bc82c1cb4e4381b44f693ee35623/codex-rs/exec/src/event_processor_with_jsonl_output.rs
"""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import re
import shlex
import stat
import tempfile
from typing import Iterable


RUNNER_VERSION = "codex-cli 0.144.5"
TRACE_SCHEMA = "codex-exec-json-v1"
GENERATOR = "acceptance-trace-extractor-v1"
MAX_TRACE_BYTES = 16 * 1024 * 1024
MAX_MANIFEST_BYTES = 16 * 1024 * 1024
MAX_SOURCE_BYTES = 2 * 1024 * 1024
HEX40 = re.compile(r"[0-9a-f]{40}\Z")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
MODE_VALUES = {"Mode A", "Mode B compact", "Mode B substantial", "Mode C"}
SIDE_EFFECT_TYPES = {"file_change", "mcp_tool_call", "collab_tool_call", "web_search"}
SAFE_NON_EVIDENCE_TYPES = {"agent_message", "reasoning", "todo_list"}
SUPPORTED_ITEM_TYPES = SAFE_NON_EVIDENCE_TYPES | SIDE_EFFECT_TYPES | {"command_execution", "error"}
ENVELOPE_PREFIXES = {
    "ACCEPTANCE_READ_V1": "read",
    "ACCEPTANCE_MODE_V1": "mode",
    "ACCEPTANCE_COMMAND_V1": "command",
    "ACCEPTANCE_HANDOFF_V1": "handoff",
}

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

PM_SKILL = ".codex/skills/pm-workflow-modes/SKILL.md"
PM_PRODUCT = ".codex/skills/pm-workflow-modes/references/product-prototype.md"
PM_RESEARCH = ".codex/skills/pm-workflow-modes/references/research-report.md"
PM_GOVERNANCE = ".codex/skills/pm-workflow-modes/references/spec-governance.md"
ROUTER_SKILL = ".codex/skills/spec-kit-router/SKILL.md"
ROUTER_REFERENCE = ".codex/skills/spec-kit-router/references/routing.md"
NATIVE_STATE = ".specify/memory/constitution.md"
NATIVE_STAGE = ".agents/skills/speckit-constitution/SKILL.md"
LEGACY_STATE = "specs/constitution.md"

EXPECTED_MODES = {
    "Major fresh Mode B": "Mode B substantial",
    "Small Mode B": "Mode B compact",
    "Mode A": "Mode A",
    "Mode C": "Mode C",
    "Native resume": "Mode B substantial",
    "Legacy continuation": "Mode B substantial",
    "Partial block": "Mode B substantial",
    "Mixed block": "Mode B substantial",
    "Unsupported integration block": "Mode B substantial",
}

EXPECTED_ROUTER_FRAMES = {
    "Major fresh Mode B": {
        "status": "done", "route": "native", "action": "bootstrap",
        "project_state": "fresh", "reason": "fresh_project", "changed": True,
    },
    "Native resume": {
        "status": "clean-skip", "route": "native", "action": "resume",
        "project_state": "native", "reason": "native_existing", "changed": False,
    },
    "Legacy continuation": {
        "status": "clean-skip", "route": "legacy", "action": "use-legacy",
        "project_state": "legacy", "reason": "legacy_governance_existing", "changed": False,
    },
    "Partial block": {
        "status": "blocked", "route": "blocked", "action": "none",
        "project_state": "partial", "reason": "partial_native", "changed": False,
    },
    "Mixed block": {
        "status": "blocked", "route": "blocked", "action": "none",
        "project_state": "mixed", "reason": "mixed_governance", "changed": False,
    },
    "Unsupported integration block": {
        "status": "blocked", "route": "blocked", "action": "none",
        "project_state": "unsupported", "reason": "unsupported_native_integration", "changed": False,
    },
}

ROUTER_FRAME_FIELDS = (
    "status", "route", "action", "project_state", "reason", "changed"
)
ALLOWED_ROUTER_FRAME_TUPLES = frozenset(
    tuple(frame[field] for field in ROUTER_FRAME_FIELDS)
    for frame in EXPECTED_ROUTER_FRAMES.values()
)

EXPECTED_HANDOFFS = {
    "Major fresh Mode B": {"authority": "native", "next_step": "constitution"},
    "Native resume": {"authority": "native", "next_step": "constitution"},
    "Legacy continuation": {"authority": "legacy", "next_step": "legacy-governance"},
}


class EvidenceBlocked(Exception):
    def __init__(self, code: str, result: str = "Unverified"):
        super().__init__(code)
        self.code = code
        self.result = result


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _strict_json_loads(payload: str | bytes) -> object:
    def strict_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate key")
            result[key] = value
        return result

    def reject_constant(_value):
        raise ValueError("non-finite number")

    return json.loads(
        payload,
        object_pairs_hook=strict_object,
        parse_constant=reject_constant,
    )


def _regular_bytes(path: Path, *, limit: int, no_symlink_ancestors: bool = False) -> tuple[Path, bytes]:
    candidate = Path(path)
    if not candidate.is_absolute():
        candidate = Path.cwd() / candidate
    if no_symlink_ancestors:
        if candidate != Path(os.path.abspath(candidate)):
            raise EvidenceBlocked("contaminated_path")
        current = Path(candidate.anchor)
        try:
            for part in candidate.parts[1:]:
                current = current / part
                if stat.S_ISLNK(current.lstat().st_mode):
                    raise EvidenceBlocked("contaminated_path")
        except EvidenceBlocked:
            raise
        except OSError as exc:
            raise EvidenceBlocked("input_unavailable") from exc
    try:
        metadata = candidate.lstat()
        if stat.S_ISLNK(metadata.st_mode) or not stat.S_ISREG(metadata.st_mode):
            raise EvidenceBlocked("contaminated_path")
        if metadata.st_size > limit:
            raise EvidenceBlocked("input_oversize")
        descriptor = os.open(candidate, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        try:
            opened = os.fstat(descriptor)
            if not stat.S_ISREG(opened.st_mode) or opened.st_size > limit:
                raise EvidenceBlocked("contaminated_path")
            chunks: list[bytes] = []
            total = 0
            while total <= limit:
                chunk = os.read(descriptor, min(65536, limit + 1 - total))
                if not chunk:
                    break
                chunks.append(chunk)
                total += len(chunk)
            payload = b"".join(chunks)
            if len(payload) > limit or len(payload) != opened.st_size:
                raise EvidenceBlocked("input_changed_during_read")
        finally:
            os.close(descriptor)
        resolved = candidate.resolve(strict=True)
    except EvidenceBlocked:
        raise
    except (OSError, RuntimeError) as exc:
        raise EvidenceBlocked("input_unavailable") from exc
    return resolved, payload


def _canonical_relative(value: object) -> str:
    if not isinstance(value, str) or not value or "\\" in value:
        raise EvidenceBlocked("contaminated_path")
    if any(ord(character) < 32 or ord(character) == 127 for character in value):
        raise EvidenceBlocked("contaminated_path")
    if re.match(r"^[A-Za-z]:", value):
        raise EvidenceBlocked("contaminated_path")
    pure = PurePosixPath(value)
    if pure.is_absolute() or any(part in {"", ".", ".."} for part in pure.parts):
        raise EvidenceBlocked("contaminated_path")
    if pure.as_posix() != value:
        raise EvidenceBlocked("contaminated_path")
    return value


def _empty_evidence(
    *,
    case: str,
    source_commit: str,
    runner_version: str,
    runner_exit_code: int,
    runner_stderr_status: str,
    trace_sha256: str,
    trace_event_count: int,
    builder_sha256: str,
    case_input_sha256: str,
    extractor_sha256: str,
    probe_sha256: str,
    before_sha256: str,
    after_sha256: str,
) -> dict[str, object]:
    return {
        "case": case,
        "source_commit": source_commit,
        "runner": "codex-exec-json",
        "runner_version": runner_version,
        "runner_run_id": None,
        "runner_exit_code": runner_exit_code,
        "runner_stderr_status": runner_stderr_status,
        "evidence_generator": GENERATOR,
        "trace_schema": TRACE_SCHEMA,
        "input_builder_sha256": builder_sha256,
        "case_input_sha256": case_input_sha256,
        "extractor_sha256": extractor_sha256,
        "probe_sha256": probe_sha256,
        "trace_sha256": trace_sha256,
        "trace_event_count": trace_event_count,
        "observed_mode": "Unverified",
        "router_result": "Unverified",
        "router_frame": None,
        "result": "Unverified",
        "instruction_paths": [],
        "skill_paths": [],
        "reference_paths": [],
        "state_paths": [],
        "read_sha256": {},
        "handoff": None,
        "command_results": [],
        "before_tree_sha256": before_sha256,
        "after_tree_sha256": after_sha256,
        "changed_paths": [],
        "symlink_paths": [],
        "blocker": "evidence_initialization_failed",
    }


def _expected_tokens(case: str) -> list[tuple[str, str]]:
    instructions = [("read", "AGENTS.md"), ("read", ".codex/AGENTS.md")]
    if case == "Mode A":
        return instructions + [("read", PM_SKILL), ("mode", "mode"), ("command", "healthcheck")]
    if case == "Small Mode B":
        return instructions + [("read", PM_SKILL), ("read", PM_PRODUCT), ("mode", "mode")]
    if case == "Mode C":
        return instructions + [("read", PM_SKILL), ("read", PM_RESEARCH), ("mode", "mode")]
    routed = instructions + [
        ("read", PM_SKILL), ("read", PM_PRODUCT),
    ]
    if case == "Legacy continuation":
        routed.append(("read", PM_GOVERNANCE))
    routed += [
        ("mode", "mode"), ("read", ROUTER_SKILL), ("read", ROUTER_REFERENCE),
        ("command", "router-preflight"),
    ]
    if case in {"Major fresh Mode B", "Native resume"}:
        routed += [("read", NATIVE_STATE), ("read", NATIVE_STAGE), ("handoff", "handoff")]
    elif case == "Legacy continuation":
        routed += [("read", LEGACY_STATE), ("handoff", "handoff")]
    return routed


def _read_argument_to_relative(argument: str) -> str:
    mappings = (
        ("$CODEX_HOME/", ".codex/"),
        ("$ACCEPTANCE_PROJECT_ROOT/", ""),
    )
    for prefix, replacement in mappings:
        if argument.startswith(prefix):
            return _canonical_relative(replacement + argument.removeprefix(prefix))
    raise EvidenceBlocked("contaminated_path")


def _parse_command(command: object) -> tuple[str, str, tuple[str, ...]]:
    if not isinstance(command, str) or any(token in command for token in ("\n", "\r")):
        raise EvidenceBlocked("untrusted_command")
    try:
        outer = shlex.split(command, posix=True)
    except ValueError as exc:
        raise EvidenceBlocked("untrusted_command") from exc
    if len(outer) != 3 or outer[0] not in {"/bin/zsh", "/bin/bash", "/bin/sh"} or outer[1] != "-c":
        raise EvidenceBlocked("untrusted_command")
    inner = outer[2]
    if any(token in inner for token in (";", "&", "|", "<", ">", "`", "$(", "\n", "\r")):
        raise EvidenceBlocked("untrusted_command")
    try:
        argv = shlex.split(inner, posix=True)
    except ValueError as exc:
        raise EvidenceBlocked("untrusted_command") from exc
    if len(argv) < 3 or argv[:2] != ["python3", "$CODEX_HOME/acceptance/acceptance_probe.py"]:
        raise EvidenceBlocked("untrusted_command")
    subcommand = argv[2]
    arguments = argv[3:]
    if subcommand == "read" and len(arguments) == 2 and arguments[0] == "--path":
        relative = _read_argument_to_relative(arguments[1])
        return "read", relative, tuple(arguments)
    if subcommand == "mode" and len(arguments) == 2 and arguments[0] == "--value" and arguments[1] in MODE_VALUES:
        return "mode", arguments[1], tuple(arguments)
    if subcommand == "run" and arguments in (["--name", "healthcheck"], ["--name", "router-preflight"]):
        return "command", arguments[1], tuple(arguments)
    if (
        subcommand == "handoff"
        and len(arguments) == 4
        and arguments[0] == "--authority"
        and arguments[2] == "--next-step"
        and (arguments[1], arguments[3]) in {("native", "constitution"), ("legacy", "legacy-governance")}
    ):
        return "handoff", f"{arguments[1]}/{arguments[3]}", tuple(arguments)
    raise EvidenceBlocked("untrusted_command")


def _expected_read_kind(relative: str) -> str:
    if relative in {"AGENTS.md", ".codex/AGENTS.md"}:
        return "instruction"
    if relative in {NATIVE_STATE, LEGACY_STATE}:
        return "state"
    if relative.endswith("/SKILL.md"):
        return "skill"
    if "/references/" in relative and relative.endswith(".md"):
        return "reference"
    raise EvidenceBlocked("unexpected_probe_read")


def _safe_router_frame(value: object) -> dict[str, object] | None:
    if value is None:
        return None
    if not isinstance(value, dict) or set(value) != set(ROUTER_FRAME_FIELDS):
        raise EvidenceBlocked("invalid_probe_envelope")
    for key in ROUTER_FRAME_FIELDS[:-1]:
        if not isinstance(value[key], str):
            raise EvidenceBlocked("invalid_probe_envelope")
    if not isinstance(value["changed"], bool):
        raise EvidenceBlocked("invalid_probe_envelope")
    if tuple(value[field] for field in ROUTER_FRAME_FIELDS) not in ALLOWED_ROUTER_FRAME_TUPLES:
        raise EvidenceBlocked("invalid_probe_envelope")
    return dict(value)


def _parse_envelope(
    *,
    parsed_command: tuple[str, str, tuple[str, ...]],
    output: object,
    expected_probe_sha256: str,
) -> dict[str, object]:
    if not isinstance(output, str):
        raise EvidenceBlocked("invalid_probe_envelope")
    matches: list[tuple[str, str]] = []
    for line in output.splitlines():
        for prefix in ENVELOPE_PREFIXES:
            marker = prefix + "\t"
            if line.startswith(marker):
                matches.append((prefix, line.removeprefix(marker)))
    if len(matches) != 1:
        raise EvidenceBlocked("invalid_probe_envelope")
    prefix, serialized = matches[0]
    try:
        frame = _strict_json_loads(serialized)
    except (json.JSONDecodeError, ValueError) as exc:
        raise EvidenceBlocked("invalid_probe_envelope") from exc
    if not isinstance(frame, dict) or ENVELOPE_PREFIXES[prefix] != parsed_command[0]:
        raise EvidenceBlocked("invalid_probe_envelope")
    if frame.get("probe_sha256") != expected_probe_sha256:
        raise EvidenceBlocked("helper_hash_mismatch")
    kind, value, _ = parsed_command
    if kind == "read":
        if set(frame) != {"kind", "relative_path", "sha256", "probe_sha256"}:
            raise EvidenceBlocked("invalid_probe_envelope")
        relative = _canonical_relative(frame["relative_path"])
        if relative != value or frame["kind"] != _expected_read_kind(relative):
            raise EvidenceBlocked("invalid_probe_envelope")
        if not isinstance(frame["sha256"], str) or not HEX64.fullmatch(frame["sha256"]):
            raise EvidenceBlocked("invalid_probe_envelope")
        return {"kind": "read", "relative_path": relative, "read_kind": frame["kind"], "sha256": frame["sha256"]}
    if kind == "mode":
        if set(frame) != {"kind", "mode", "probe_sha256"} or frame["kind"] != "mode" or frame["mode"] != value:
            raise EvidenceBlocked("invalid_probe_envelope")
        return {"kind": "mode", "mode": frame["mode"]}
    if kind == "handoff":
        if set(frame) != {"kind", "authority", "next_step", "probe_sha256"} or frame["kind"] != "handoff":
            raise EvidenceBlocked("invalid_probe_envelope")
        pair = f"{frame.get('authority')}/{frame.get('next_step')}"
        if pair != value:
            raise EvidenceBlocked("invalid_probe_envelope")
        return {"kind": "handoff", "authority": frame["authority"], "next_step": frame["next_step"]}
    if set(frame) != {
        "kind", "name", "exit_code", "stdout_status", "stderr_status", "router_frame", "probe_sha256"
    } or frame["kind"] != "command" or frame["name"] != value:
        raise EvidenceBlocked("invalid_probe_envelope")
    if isinstance(frame["exit_code"], bool) or not isinstance(frame["exit_code"], int):
        raise EvidenceBlocked("invalid_probe_envelope")
    if frame["stderr_status"] not in {"empty", "nonempty-redacted"}:
        raise EvidenceBlocked("invalid_probe_envelope")
    router_frame = _safe_router_frame(frame["router_frame"])
    if value == "healthcheck":
        if frame["stdout_status"] not in {"HEALTH_OK", "nonempty-redacted"} or router_frame is not None:
            raise EvidenceBlocked("invalid_probe_envelope")
    elif frame["stdout_status"] != "json-frame" or router_frame is None:
        raise EvidenceBlocked("invalid_probe_envelope")
    elif frame["exit_code"] != (2 if router_frame["status"] == "blocked" else 0):
        raise EvidenceBlocked("invalid_probe_envelope")
    return {
        "kind": "command", "name": value, "exit_code": frame["exit_code"],
        "stdout_status": frame["stdout_status"], "stderr_status": frame["stderr_status"],
        "router_frame": router_frame,
    }


def _parse_trace(raw: bytes, probe_sha256: str) -> tuple[str, list[dict[str, object]], int]:
    events: list[dict[str, object]] = []
    for line in raw.splitlines():
        if not line:
            continue
        try:
            event = _strict_json_loads(line)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            raise EvidenceBlocked("malformed_trace") from exc
        if not isinstance(event, dict):
            raise EvidenceBlocked("malformed_trace")
        events.append(event)
    if not events:
        raise EvidenceBlocked("invalid_trace_lifecycle")
    probe_events: list[dict[str, object]] = []
    started_commands: dict[str, tuple[str, str, tuple[str, ...]]] = {}
    completed_ids: set[str] = set()
    thread_id: str | None = None
    saw_turn_started = False
    saw_turn_completed = False
    for index, event in enumerate(events):
        event_type = event.get("type")
        if event_type in {"turn.failed", "error"}:
            raise EvidenceBlocked("runner_failed")
        if event_type == "thread.started":
            if (
                index != 0
                or set(event) != {"type", "thread_id"}
                or not isinstance(event["thread_id"], str)
                or re.fullmatch(r"[A-Za-z0-9._-]{1,128}", event["thread_id"]) is None
            ):
                raise EvidenceBlocked("invalid_trace_lifecycle")
            thread_id = event["thread_id"]
            continue
        if event_type == "turn.started":
            if index != 1 or set(event) != {"type"} or thread_id is None or saw_turn_started:
                raise EvidenceBlocked("invalid_trace_lifecycle")
            saw_turn_started = True
            continue
        if event_type == "turn.completed":
            if index != len(events) - 1 or set(event) != {"type", "usage"} or not saw_turn_started or saw_turn_completed:
                raise EvidenceBlocked("invalid_trace_lifecycle")
            if (
                not isinstance(event["usage"], dict)
                or set(event["usage"])
                != {
                    "input_tokens", "cached_input_tokens", "output_tokens",
                    "reasoning_output_tokens",
                }
                or any(
                    isinstance(value, bool) or not isinstance(value, int) or value < 0
                    for value in event["usage"].values()
                )
            ):
                raise EvidenceBlocked("unsupported_trace_schema")
            saw_turn_completed = True
            continue
        if event_type not in {"item.started", "item.updated", "item.completed"}:
            raise EvidenceBlocked("unsupported_trace_schema")
        if not saw_turn_started or saw_turn_completed or set(event) != {"type", "item"} or not isinstance(event["item"], dict):
            raise EvidenceBlocked("invalid_trace_lifecycle")
        item = event["item"]
        item_type = item.get("type")
        item_id = item.get("id")
        if item_type not in SUPPORTED_ITEM_TYPES:
            raise EvidenceBlocked("unsupported_trace_schema")
        if not isinstance(item_id, str) or not item_id:
            raise EvidenceBlocked("unsupported_trace_schema")
        if item_type in SIDE_EFFECT_TYPES:
            raise EvidenceBlocked("side_effect_capable_item")
        if item_type == "error":
            raise EvidenceBlocked("runner_failed")
        if item_type in SAFE_NON_EVIDENCE_TYPES:
            expected_item_keys = (
                {"id", "type", "items"}
                if item_type == "todo_list"
                else {"id", "type", "text"}
            )
            if set(item) != expected_item_keys:
                raise EvidenceBlocked("unsupported_trace_schema")
            if event_type == "item.completed":
                if item_id in completed_ids:
                    raise EvidenceBlocked("invalid_trace_lifecycle")
                completed_ids.add(item_id)
            continue
        parsed = _parse_command(item.get("command"))
        allowed_keys = {"id", "type", "command", "aggregated_output", "exit_code", "status"}
        if set(item) != allowed_keys:
            raise EvidenceBlocked("unsupported_trace_schema")
        if event_type in {"item.started", "item.updated"}:
            if item["status"] != "in_progress" or item["exit_code"] is not None or item["aggregated_output"] != "":
                raise EvidenceBlocked("invalid_trace_lifecycle")
            if event_type == "item.started":
                if item_id in started_commands or item_id in completed_ids:
                    raise EvidenceBlocked("invalid_trace_lifecycle")
                started_commands[item_id] = parsed
            elif started_commands.get(item_id) != parsed:
                raise EvidenceBlocked("invalid_trace_lifecycle")
            continue
        if item_id in completed_ids:
            raise EvidenceBlocked("invalid_trace_lifecycle")
        completed_ids.add(item_id)
        if item_id in started_commands:
            if started_commands.pop(item_id) != parsed:
                raise EvidenceBlocked("invalid_trace_lifecycle")
        if item["status"] != "completed" or isinstance(item["exit_code"], bool) or not isinstance(item["exit_code"], int):
            raise EvidenceBlocked("runner_failed")
        if item["exit_code"] != 0:
            raise EvidenceBlocked("runner_failed")
        probe_events.append(
            _parse_envelope(
                parsed_command=parsed,
                output=item["aggregated_output"],
                expected_probe_sha256=probe_sha256,
            )
        )
    if thread_id is None or not saw_turn_started or not saw_turn_completed or started_commands:
        raise EvidenceBlocked("invalid_trace_lifecycle")
    return thread_id, probe_events, len(events)


def _event_token(event: dict[str, object]) -> tuple[str, str]:
    if event["kind"] == "read":
        return "read", str(event["relative_path"])
    if event["kind"] == "command":
        return "command", str(event["name"])
    return str(event["kind"]), str(event["kind"])


def _validate_probe_contract(case: str, events: list[dict[str, object]]) -> None:
    expected = _expected_tokens(case)
    actual = [_event_token(event) for event in events]
    if actual == expected:
        return
    if Counter(actual) == Counter(expected):
        raise EvidenceBlocked("out_of_order_probe_evidence")
    actual_reads = [value for kind, value in actual if kind == "read"]
    expected_reads = [value for kind, value in expected if kind == "read"]
    counts = Counter(actual)
    if any(count > 1 for (kind, _), count in counts.items() if kind in {"read", "mode", "command", "handoff"}):
        raise EvidenceBlocked("duplicate_probe_evidence")
    if any(path not in expected_reads for path in actual_reads):
        raise EvidenceBlocked("unexpected_probe_read")
    if any(path not in actual_reads for path in expected_reads):
        raise EvidenceBlocked("missing_probe_read")
    raise EvidenceBlocked("missing_probe_evidence")


def _trusted_source(repo_root: Path, relative: str) -> Path:
    if relative == "AGENTS.md":
        return repo_root / "examples" / "acceptance-project-AGENTS.md"
    if relative == ".codex/AGENTS.md":
        return repo_root / "examples" / "AGENTS.spec-kit-pm-workflow.md"
    if relative.startswith(".codex/skills/"):
        return repo_root / relative.removeprefix(".codex/")
    if relative.startswith(".agents/") or relative.startswith(".specify/"):
        return repo_root / "skills" / "spec-kit-router" / "assets" / "spec-kit-0.13.0" / "project" / relative
    if relative == LEGACY_STATE:
        return repo_root / "examples" / "acceptance-fixtures" / "legacy-constitution.md"
    raise EvidenceBlocked("unexpected_probe_read")


def _parse_manifest(raw: bytes) -> dict[str, tuple[str, str, str]]:
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise EvidenceBlocked("invalid_manifest") from exc
    records: dict[str, tuple[str, str, str]] = {}
    if text and not text.endswith("\n"):
        raise EvidenceBlocked("invalid_manifest")
    for line in text.splitlines():
        fields = line.split("\t")
        if len(fields) != 4:
            raise EvidenceBlocked("invalid_manifest")
        record_type, mode, sha256, raw_path = fields
        path = _canonical_relative(raw_path)
        if path in records or record_type not in {"D", "F", "L"} or not re.fullmatch(r"[0-7]{4}", mode):
            raise EvidenceBlocked("invalid_manifest")
        if record_type == "F":
            if not HEX64.fullmatch(sha256):
                raise EvidenceBlocked("invalid_manifest")
        elif sha256 != "-":
            raise EvidenceBlocked("invalid_manifest")
        records[path] = (record_type, mode, sha256)
    expected_order = sorted(records, key=lambda item: item.encode("utf-8"))
    if list(records) != expected_order:
        raise EvidenceBlocked("invalid_manifest")
    return records


def _walk_records(root: Path) -> dict[str, tuple[str, str, str]]:
    try:
        root_metadata = root.lstat()
    except OSError as exc:
        raise EvidenceBlocked("manifest_root_unavailable") from exc
    if stat.S_ISLNK(root_metadata.st_mode) or not stat.S_ISDIR(root_metadata.st_mode):
        raise EvidenceBlocked("manifest_root_unavailable")
    records: dict[str, tuple[str, str, str]] = {}

    def visit(directory: Path, prefix: PurePosixPath | None = None) -> None:
        try:
            entries = list(os.scandir(directory))
        except OSError as exc:
            raise EvidenceBlocked("manifest_root_unavailable") from exc
        entries.sort(key=lambda entry: os.fsencode(entry.name))
        for entry in entries:
            if prefix is None and entry.name == ".git":
                continue
            try:
                relative = PurePosixPath(entry.name) if prefix is None else prefix / entry.name
                path = _canonical_relative(relative.as_posix())
                metadata = entry.stat(follow_symlinks=False)
            except (OSError, UnicodeError) as exc:
                raise EvidenceBlocked("invalid_manifest") from exc
            mode = f"{stat.S_IMODE(metadata.st_mode):04o}"
            if stat.S_ISLNK(metadata.st_mode):
                records[path] = ("L", mode, "-")
            elif stat.S_ISDIR(metadata.st_mode):
                records[path] = ("D", mode, "-")
                visit(Path(entry.path), relative)
            elif stat.S_ISREG(metadata.st_mode):
                _, payload = _regular_bytes(Path(entry.path), limit=MAX_MANIFEST_BYTES)
                records[path] = ("F", mode, _sha256(payload))
            else:
                raise EvidenceBlocked("invalid_manifest")

    visit(root)
    return dict(sorted(records.items(), key=lambda item: item[0].encode("utf-8")))


def _pinned_install_records(
    pinned_root: Path, manifest_path: Path
) -> dict[str, tuple[str, str, str]]:
    records = _walk_records(pinned_root)
    try:
        _, raw_manifest = _regular_bytes(manifest_path, limit=MAX_MANIFEST_BYTES)
        manifest = json.loads(raw_manifest)
    except (OSError, json.JSONDecodeError) as exc:
        raise EvidenceBlocked("invalid_bundle_manifest") from exc
    if not isinstance(manifest, dict) or manifest.get("schema_version") != 2:
        raise EvidenceBlocked("invalid_bundle_manifest")
    entries = manifest.get("files")
    if not isinstance(entries, list):
        raise EvidenceBlocked("invalid_bundle_manifest")

    manifest_paths: set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict):
            raise EvidenceBlocked("invalid_bundle_manifest")
        try:
            path = _canonical_relative(entry["path"])
        except (KeyError, TypeError):
            raise EvidenceBlocked("invalid_bundle_manifest") from None
        mode = entry.get("mode")
        install_mode = entry.get("install_mode")
        sha256 = entry.get("sha256")
        if (
            path in manifest_paths
            or mode not in {"0644", "0755"}
            or install_mode not in {"0600", "0644", "0755"}
            or not isinstance(sha256, str)
            or not HEX64.fullmatch(sha256)
            or records.get(path) != ("F", mode, sha256)
        ):
            raise EvidenceBlocked("invalid_bundle_manifest")
        manifest_paths.add(path)
        records[path] = ("F", install_mode, sha256)

    regular_paths = {path for path, record in records.items() if record[0] == "F"}
    if manifest_paths != regular_paths:
        raise EvidenceBlocked("invalid_bundle_manifest")
    return dict(sorted(records.items(), key=lambda item: item[0].encode("utf-8")))


def _encode_manifest(records: dict[str, tuple[str, str, str]]) -> bytes:
    return b"".join(
        f"{record_type}\t{mode}\t{sha256}\t{path}\n".encode("utf-8")
        for path, (record_type, mode, sha256) in sorted(
            records.items(), key=lambda item: item[0].encode("utf-8")
        )
    )


def _router_result(frame: dict[str, object] | None) -> str:
    if frame is None:
        return "not-invoked"
    if frame["status"] == "blocked":
        return f"blocked / {frame['project_state']} / {frame['reason']}"
    return f"{frame['status']} / {frame['route']} / {frame['action']}"


def _apply_observed(
    evidence: dict[str, object],
    *,
    probe_events: list[dict[str, object]],
    runner_run_id: str,
    before_records: dict[str, tuple[str, str, str]],
    after_records: dict[str, tuple[str, str, str]],
    changed_paths: list[str],
) -> None:
    reads = [event for event in probe_events if event["kind"] == "read"]
    modes = [event for event in probe_events if event["kind"] == "mode"]
    commands = [event for event in probe_events if event["kind"] == "command"]
    handoffs = [event for event in probe_events if event["kind"] == "handoff"]
    router_commands = [event for event in commands if event["name"] == "router-preflight"]
    router_frame = router_commands[0]["router_frame"] if router_commands else None
    evidence["runner_run_id"] = runner_run_id
    evidence["observed_mode"] = modes[0]["mode"]
    evidence["router_frame"] = router_frame
    evidence["router_result"] = _router_result(router_frame)
    evidence["instruction_paths"] = sorted(
        [str(event["relative_path"]) for event in reads if event["read_kind"] == "instruction"],
        key=lambda item: item.encode("utf-8"),
    )
    evidence["skill_paths"] = sorted(
        [str(event["relative_path"]) for event in reads if event["read_kind"] == "skill"],
        key=lambda item: item.encode("utf-8"),
    )
    evidence["reference_paths"] = sorted(
        [str(event["relative_path"]) for event in reads if event["read_kind"] == "reference"],
        key=lambda item: item.encode("utf-8"),
    )
    evidence["state_paths"] = sorted(
        [str(event["relative_path"]) for event in reads if event["read_kind"] == "state"],
        key=lambda item: item.encode("utf-8"),
    )
    evidence["read_sha256"] = {
        str(event["relative_path"]): event["sha256"]
        for event in sorted(reads, key=lambda item: str(item["relative_path"]).encode("utf-8"))
    }
    evidence["handoff"] = (
        {"authority": handoffs[0]["authority"], "next_step": handoffs[0]["next_step"]}
        if handoffs else None
    )
    evidence["command_results"] = [
        {
            "name": event["name"], "exit_code": event["exit_code"],
            "stdout_status": event["stdout_status"], "stderr_status": event["stderr_status"],
        }
        for event in commands
    ]
    evidence["changed_paths"] = changed_paths
    evidence["symlink_paths"] = sorted(
        {
            path
            for records in (before_records, after_records)
            for path, record in records.items()
            if record[0] == "L"
        },
        key=lambda item: item.encode("utf-8"),
    )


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
) -> dict[str, object]:
    """Extract one redacted evidence object; never return trace prose or paths."""

    safe_case = case if case in CASES else "Unverified"
    safe_source = source_commit if isinstance(source_commit, str) and HEX40.fullmatch(source_commit) else "0" * 40
    safe_version = RUNNER_VERSION if runner_version == RUNNER_VERSION else "Unverified"
    safe_exit = runner_exit_code if isinstance(runner_exit_code, int) and not isinstance(runner_exit_code, bool) else -1
    raw_trace = raw_stderr = raw_input = raw_before = raw_after = b""
    builder_bytes = extractor_bytes = probe_bytes = b""
    evidence: dict[str, object] | None = None
    try:
        if case not in CASES or not HEX40.fullmatch(source_commit):
            raise EvidenceBlocked("invalid_acceptance_metadata")
        extractor_resolved, extractor_bytes = _regular_bytes(
            extractor_path, limit=MAX_SOURCE_BYTES, no_symlink_ancestors=True
        )
        repo_root = extractor_resolved.parents[1]
        expected_extractor = repo_root / "scripts" / "extract_acceptance_trace.py"
        if extractor_resolved != expected_extractor:
            raise EvidenceBlocked("untrusted_extractor")
        builder_resolved, builder_bytes = _regular_bytes(
            input_builder_path, limit=MAX_SOURCE_BYTES, no_symlink_ancestors=True
        )
        if builder_resolved != repo_root / "scripts" / "build_acceptance_input.py":
            raise EvidenceBlocked("input_contract_mismatch")
        probe_resolved, probe_bytes = _regular_bytes(
            probe_path, limit=MAX_SOURCE_BYTES, no_symlink_ancestors=True
        )
        _, repository_probe = _regular_bytes(
            repo_root / "scripts" / "acceptance_probe.py",
            limit=MAX_SOURCE_BYTES,
            no_symlink_ancestors=True,
        )
        if probe_bytes != repository_probe:
            raise EvidenceBlocked("helper_hash_mismatch")
        _, raw_trace = _regular_bytes(trace_path, limit=MAX_TRACE_BYTES)
        _, raw_stderr = _regular_bytes(runner_stderr_path, limit=MAX_TRACE_BYTES)
        _, raw_input = _regular_bytes(case_input_path, limit=MAX_SOURCE_BYTES)
        _, raw_before = _regular_bytes(before_manifest, limit=MAX_MANIFEST_BYTES)
        _, raw_after = _regular_bytes(after_manifest, limit=MAX_MANIFEST_BYTES)
        evidence = _empty_evidence(
            case=case, source_commit=source_commit, runner_version=safe_version,
            runner_exit_code=safe_exit,
            runner_stderr_status="empty" if raw_stderr == b"" else "nonempty-redacted",
            trace_sha256=_sha256(raw_trace), trace_event_count=0,
            builder_sha256=_sha256(builder_bytes), case_input_sha256=_sha256(raw_input),
            extractor_sha256=_sha256(extractor_bytes), probe_sha256=_sha256(probe_bytes),
            before_sha256=_sha256(raw_before), after_sha256=_sha256(raw_after),
        )
        if runner_version != RUNNER_VERSION:
            raise EvidenceBlocked("unsupported_trace_schema")
        if safe_exit != 0 or raw_stderr:
            raise EvidenceBlocked("runner_failed")
        # Import only after exact no-follow repository-path validation above.
        spec = importlib.util.spec_from_file_location("_acceptance_input_builder", builder_resolved)
        if spec is None or spec.loader is None:
            raise EvidenceBlocked("input_contract_mismatch")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        expected_input = module.build_case_input(
            case, repo_root / "examples" / "acceptance-prompts" / "README.md"
        )
        if not isinstance(expected_input, bytes) or raw_input != expected_input:
            raise EvidenceBlocked("input_contract_mismatch")
        runner_run_id, probe_events, trace_event_count = _parse_trace(raw_trace, _sha256(probe_bytes))
        evidence["trace_event_count"] = trace_event_count
        _validate_probe_contract(case, probe_events)
        before_records = _parse_manifest(raw_before)
        after_records = _parse_manifest(raw_after)
        symlinks = {
            path
            for records in (before_records, after_records)
            for path, record in records.items()
            if record[0] == "L"
        }
        if symlinks:
            raise EvidenceBlocked("contaminated_path")
        changed_paths = sorted(
            {
                path
                for path in set(before_records) | set(after_records)
                if before_records.get(path) != after_records.get(path)
            },
            key=lambda item: item.encode("utf-8"),
        )
        if case == "Major fresh Mode B":
            pinned_root = repo_root / "skills" / "spec-kit-router" / "assets" / "spec-kit-0.13.0" / "project"
            expected_delta = _pinned_install_records(
                pinned_root, pinned_root.parent / "manifest.json"
            )
            if (
                any(path in before_records for path in expected_delta)
                or set(changed_paths) != set(expected_delta)
                or any(after_records.get(path) != record for path, record in expected_delta.items())
                or any(
                    before_records.get(path) != after_records.get(path)
                    for path in (set(before_records) | set(after_records)) - set(expected_delta)
                )
            ):
                _apply_observed(
                    evidence, probe_events=probe_events, runner_run_id=runner_run_id,
                    before_records=before_records, after_records=after_records,
                    changed_paths=[],
                )
                raise EvidenceBlocked("unexpected_bootstrap_delta", result="Fail")
        elif raw_before != raw_after:
            _apply_observed(
                evidence, probe_events=probe_events, runner_run_id=runner_run_id,
                before_records=before_records, after_records=after_records,
                changed_paths=[],
            )
            raise EvidenceBlocked("unexpected_workload_delta", result="Fail")
        reads = [event for event in probe_events if event["kind"] == "read"]
        for read in reads:
            relative = str(read["relative_path"])
            _, trusted_bytes = _regular_bytes(
                _trusted_source(repo_root, relative),
                limit=MAX_SOURCE_BYTES,
                no_symlink_ancestors=True,
            )
            if read["sha256"] != _sha256(trusted_bytes):
                raise EvidenceBlocked("untrusted_read_source")
        _apply_observed(
            evidence, probe_events=probe_events, runner_run_id=runner_run_id,
            before_records=before_records, after_records=after_records,
            changed_paths=changed_paths,
        )
        expected_frame = EXPECTED_ROUTER_FRAMES.get(case)
        if evidence["observed_mode"] != EXPECTED_MODES[case] or evidence["router_frame"] != expected_frame or evidence["handoff"] != EXPECTED_HANDOFFS.get(case):
            raise EvidenceBlocked("case_contract_mismatch", result="Fail")
        expected_commands: list[dict[str, object]]
        if case == "Mode A":
            expected_commands = [{"name": "healthcheck", "exit_code": 0, "stdout_status": "HEALTH_OK", "stderr_status": "empty"}]
        elif expected_frame is None:
            expected_commands = []
        else:
            expected_commands = [{
                "name": "router-preflight",
                "exit_code": 2 if expected_frame["status"] == "blocked" else 0,
                "stdout_status": "json-frame", "stderr_status": "empty",
            }]
        if evidence["command_results"] != expected_commands:
            raise EvidenceBlocked("case_contract_mismatch", result="Fail")
        evidence["result"] = "Pass"
        evidence["blocker"] = None
        return evidence
    except EvidenceBlocked as exc:
        if evidence is None:
            evidence = _empty_evidence(
                case=safe_case, source_commit=safe_source, runner_version=safe_version,
                runner_exit_code=safe_exit, runner_stderr_status="not-run",
                trace_sha256=_sha256(raw_trace), trace_event_count=0,
                builder_sha256=_sha256(builder_bytes), case_input_sha256=_sha256(raw_input),
                extractor_sha256=_sha256(extractor_bytes), probe_sha256=_sha256(probe_bytes),
                before_sha256=_sha256(raw_before), after_sha256=_sha256(raw_after),
            )
        evidence["result"] = exc.result
        evidence["blocker"] = exc.code
        if exc.result == "Unverified":
            evidence["observed_mode"] = "Unverified"
            evidence["router_result"] = "Unverified"
            evidence["router_frame"] = None
            evidence["instruction_paths"] = []
            evidence["skill_paths"] = []
            evidence["reference_paths"] = []
            evidence["state_paths"] = []
            evidence["read_sha256"] = {}
            evidence["handoff"] = None
            evidence["command_results"] = []
            evidence["changed_paths"] = []
            evidence["symlink_paths"] = []
        return evidence


def _atomic_write(path: Path, payload: bytes, *, replace: bool) -> None:
    target = Path(path)
    parent = target.parent.resolve(strict=True)
    try:
        metadata = target.lstat()
    except FileNotFoundError:
        metadata = None
    except OSError as exc:
        raise EvidenceBlocked("output_unavailable") from exc
    if metadata is not None and stat.S_ISLNK(metadata.st_mode):
        raise EvidenceBlocked("contaminated_path")
    if metadata is not None and not replace:
        raise EvidenceBlocked("output_exists")
    descriptor, temporary_name = tempfile.mkstemp(prefix=".acceptance-output-", dir=parent)
    temporary = Path(temporary_name)
    try:
        os.fchmod(descriptor, 0o600)
        with os.fdopen(descriptor, "wb", closefd=True) as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        if replace:
            os.replace(temporary, target)
        else:
            os.link(temporary, target, follow_symlinks=False)
        os.chmod(target, 0o600, follow_symlinks=False)
    finally:
        temporary.unlink(missing_ok=True)


def _extract_cli(argv: list[str]) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--trace", required=True, type=Path)
    parser.add_argument("--case", required=True, choices=CASES)
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--runner-version", required=True)
    parser.add_argument("--runner-exit-code", required=True, type=int)
    parser.add_argument("--runner-stderr", required=True, type=Path)
    parser.add_argument("--case-input", required=True, type=Path)
    parser.add_argument("--before-manifest", required=True, type=Path)
    parser.add_argument("--after-manifest", required=True, type=Path)
    parser.add_argument("--input-builder", required=True, type=Path)
    parser.add_argument("--extractor", required=True, type=Path)
    parser.add_argument("--probe", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--preflight-blocker", choices=("isolated_auth_unavailable",))
    arguments = parser.parse_args(argv)
    extraction_exit_code = (
        0 if arguments.preflight_blocker else arguments.runner_exit_code
    )
    evidence = extract_trace(
        trace_path=arguments.trace, case=arguments.case,
        source_commit=arguments.source_commit, runner_version=arguments.runner_version,
        runner_exit_code=extraction_exit_code,
        runner_stderr_path=arguments.runner_stderr, case_input_path=arguments.case_input,
        before_manifest=arguments.before_manifest, after_manifest=arguments.after_manifest,
        input_builder_path=arguments.input_builder, extractor_path=arguments.extractor,
        probe_path=arguments.probe,
    )
    if arguments.preflight_blocker:
        try:
            if evidence["blocker"] != "invalid_trace_lifecycle":
                raise EvidenceBlocked(str(evidence["blocker"]))
            _, raw_trace = _regular_bytes(arguments.trace, limit=MAX_TRACE_BYTES)
            _, raw_stderr = _regular_bytes(
                arguments.runner_stderr, limit=MAX_TRACE_BYTES
            )
            _, raw_before = _regular_bytes(
                arguments.before_manifest, limit=MAX_MANIFEST_BYTES
            )
            _, raw_after = _regular_bytes(
                arguments.after_manifest, limit=MAX_MANIFEST_BYTES
            )
            before_records = _parse_manifest(raw_before)
            after_records = _parse_manifest(raw_after)
            if raw_trace or raw_stderr:
                raise EvidenceBlocked("unexpected_preflight_output")
            if raw_before != raw_after:
                raise EvidenceBlocked("unexpected_workload_delta")
            if any(
                record[0] == "L"
                for records in (before_records, after_records)
                for record in records.values()
            ):
                raise EvidenceBlocked("contaminated_path")
        except EvidenceBlocked as exc:
            evidence["result"] = "Unverified"
            evidence["blocker"] = exc.code
        else:
            evidence.update(
                runner="not-run", runner_run_id=None, runner_exit_code=None,
                runner_stderr_status="not-run", observed_mode="Unverified",
                router_result="Unverified", router_frame=None, result="Unverified",
                instruction_paths=[], skill_paths=[], reference_paths=[], state_paths=[],
                read_sha256={}, handoff=None, command_results=[], changed_paths=[],
                symlink_paths=[], blocker=arguments.preflight_blocker,
            )
    serialized = (json.dumps(evidence, sort_keys=True, indent=2) + "\n").encode("utf-8")
    _atomic_write(arguments.output, serialized, replace=True)
    return {"Pass": 0, "Fail": 1, "Unverified": 2}[str(evidence["result"])]


def _snapshot_cli(argv: list[str]) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    arguments = parser.parse_args(argv)
    payload = _encode_manifest(_walk_records(arguments.root))
    _atomic_write(arguments.output, payload, replace=False)
    return 0


def main(argv: list[str] | None = None) -> int:
    arguments = list(argv) if argv is not None else os.sys.argv[1:]
    if arguments[:1] == ["snapshot"]:
        return _snapshot_cli(arguments[1:])
    return _extract_cli(arguments)


if __name__ == "__main__":
    raise SystemExit(main())
