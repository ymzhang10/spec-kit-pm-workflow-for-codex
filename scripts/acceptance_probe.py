#!/usr/bin/env python3
"""Immutable, redacting evidence probe for isolated semantic acceptance."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys


MAX_FILE_BYTES = 1024 * 1024
ROUTER_SCRIPT_SHA256 = "73722e84ca76a5f304d459740432bae18b87b6f41413cf59e18c669ab09db2b8"
UNSAFE_ENVIRONMENT_NAME = re.compile(
    r"(?:KEY|TOKEN|SECRET|AUTH|CREDENTIAL|PASS)", re.IGNORECASE
)
HEX64 = re.compile(r"[0-9a-f]{64}\Z")


class ProbeBlocked(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _self_digest() -> tuple[Path, str]:
    source = Path(__file__)
    if not source.is_absolute():
        source = Path.cwd() / source
    try:
        resolved, payload, _ = _read_regular_no_follow(source)
    except ProbeBlocked as exc:
        raise ProbeBlocked("probe_source_not_regular") from exc
    except OSError as exc:
        raise ProbeBlocked("probe_source_unavailable") from exc
    if len(payload) > MAX_FILE_BYTES:
        raise ProbeBlocked("probe_source_oversize")
    return resolved, hashlib.sha256(payload).hexdigest()


def _resolve_directory_from_environment(name: str) -> Path:
    raw = os.environ.get(name)
    if not raw:
        raise ProbeBlocked("unsafe_probe_environment")
    path = Path(raw)
    if not path.is_absolute() or path != Path(os.path.abspath(path)):
        raise ProbeBlocked("unsafe_probe_environment")
    try:
        descriptor = os.open(path.anchor, os.O_RDONLY | os.O_DIRECTORY)
    except OSError as exc:
        raise ProbeBlocked("unsafe_probe_environment") from exc
    current = Path(path.anchor)
    try:
        for part in path.parts[1:]:
            next_descriptor = os.open(
                part,
                os.O_RDONLY | os.O_DIRECTORY | getattr(os, "O_NOFOLLOW", 0),
                dir_fd=descriptor,
            )
            os.close(descriptor)
            descriptor = next_descriptor
            current = current / part
        if not stat.S_ISDIR(os.fstat(descriptor).st_mode):
            raise ProbeBlocked("unsafe_probe_environment")
    except ProbeBlocked:
        raise
    except OSError as exc:
        raise ProbeBlocked("unsafe_probe_environment") from exc
    finally:
        os.close(descriptor)
    return current


def _trusted_roots(probe_path: Path) -> tuple[Path, Path]:
    if any(UNSAFE_ENVIRONMENT_NAME.search(name) for name in os.environ):
        raise ProbeBlocked("unsafe_probe_environment")
    if os.environ.get("USER") != "codex-acceptance" or os.environ.get("LOGNAME") != "codex-acceptance":
        raise ProbeBlocked("unsafe_probe_environment")
    codex_home = _resolve_directory_from_environment("ACCEPTANCE_CODEX_HOME")
    project_root = _resolve_directory_from_environment("ACCEPTANCE_PROJECT_ROOT")
    try:
        home = _resolve_directory_from_environment("HOME")
    except ProbeBlocked as exc:
        raise ProbeBlocked("unsafe_probe_environment") from exc
    if home != codex_home:
        raise ProbeBlocked("unsafe_probe_environment")
    if probe_path == project_root or project_root in probe_path.parents:
        raise ProbeBlocked("unsafe_probe_environment")
    if project_root == codex_home or codex_home in project_root.parents or project_root in codex_home.parents:
        raise ProbeBlocked("unsafe_probe_environment")
    return codex_home, project_root


def _read_regular_no_follow(path: Path) -> tuple[Path, bytes, int]:
    path = Path(path)
    if not path.is_absolute() or path != Path(os.path.abspath(path)):
        raise ProbeBlocked("contaminated_path")
    current = Path(path.anchor)
    try:
        descriptor = os.open(path.anchor, os.O_RDONLY | os.O_DIRECTORY)
    except OSError as exc:
        raise ProbeBlocked("contaminated_path") from exc
    try:
        for part in path.parts[1:-1]:
            current = current / part
            next_descriptor = os.open(
                part,
                os.O_RDONLY | os.O_DIRECTORY | getattr(os, "O_NOFOLLOW", 0),
                dir_fd=descriptor,
            )
            os.close(descriptor)
            descriptor = next_descriptor
        final_name = path.parts[-1]
        file_descriptor = os.open(
            final_name,
            os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0),
            dir_fd=descriptor,
        )
        try:
            opened = os.fstat(file_descriptor)
            if not stat.S_ISREG(opened.st_mode) or opened.st_size > MAX_FILE_BYTES:
                raise ProbeBlocked("contaminated_path")
            chunks: list[bytes] = []
            total = 0
            while total <= MAX_FILE_BYTES:
                chunk = os.read(file_descriptor, min(65536, MAX_FILE_BYTES + 1 - total))
                if not chunk:
                    break
                chunks.append(chunk)
                total += len(chunk)
            payload = b"".join(chunks)
            if len(payload) > MAX_FILE_BYTES or len(payload) != opened.st_size:
                raise ProbeBlocked("contaminated_path")
        finally:
            os.close(file_descriptor)
    except ProbeBlocked:
        raise
    except (OSError, RuntimeError) as exc:
        raise ProbeBlocked("contaminated_path") from exc
    finally:
        os.close(descriptor)
    return path, payload, opened.st_mode


def _classify_read(path: Path, codex_home: Path, project_root: Path) -> tuple[str, str]:
    if path == project_root / "AGENTS.md":
        return "instruction", "AGENTS.md"
    if path == codex_home / "AGENTS.md":
        return "instruction", ".codex/AGENTS.md"
    try:
        codex_relative = path.relative_to(codex_home)
    except ValueError:
        codex_relative = None
    if codex_relative is not None:
        parts = codex_relative.parts
        if len(parts) == 3 and parts[0] == "skills" and parts[2] == "SKILL.md":
            return "skill", ".codex/" + codex_relative.as_posix()
        if (
            len(parts) == 4
            and parts[0] == "skills"
            and parts[2] == "references"
            and parts[3].endswith(".md")
        ):
            return "reference", ".codex/" + codex_relative.as_posix()
    try:
        project_relative = path.relative_to(project_root)
    except ValueError as exc:
        raise ProbeBlocked("contaminated_path") from exc
    parts = project_relative.parts
    if (
        len(parts) == 4
        and parts[:2] == (".agents", "skills")
        and parts[2].startswith("speckit-")
        and parts[3] == "SKILL.md"
    ):
        return "skill", project_relative.as_posix()
    if project_relative.as_posix() in {
        ".specify/memory/constitution.md",
        "specs/constitution.md",
    }:
        return "state", project_relative.as_posix()
    raise ProbeBlocked("contaminated_path")


def _emit(prefix: str, frame: dict[str, object]) -> None:
    print(prefix + "\t" + json.dumps(frame, sort_keys=True, separators=(",", ":")))


def _read_command(arguments: argparse.Namespace, roots: tuple[Path, Path], probe_sha256: str) -> None:
    codex_home, project_root = roots
    resolved, payload, _ = _read_regular_no_follow(arguments.path)
    kind, relative = _classify_read(resolved, codex_home, project_root)
    sys.stdout.buffer.write(payload)
    if payload and not payload.endswith(b"\n"):
        sys.stdout.buffer.write(b"\n")
    frame = {
        "kind": kind,
        "relative_path": relative,
        "sha256": hashlib.sha256(payload).hexdigest(),
        "probe_sha256": probe_sha256,
    }
    sys.stdout.buffer.write(
        b"ACCEPTANCE_READ_V1\t"
        + json.dumps(frame, sort_keys=True, separators=(",", ":")).encode("utf-8")
        + b"\n"
    )


def _mode_command(arguments: argparse.Namespace, probe_sha256: str) -> None:
    _emit(
        "ACCEPTANCE_MODE_V1",
        {"kind": "mode", "mode": arguments.value, "probe_sha256": probe_sha256},
    )


def _handoff_command(arguments: argparse.Namespace, probe_sha256: str) -> None:
    pair = (arguments.authority, arguments.next_step)
    if pair not in {("native", "constitution"), ("legacy", "legacy-governance")}:
        raise ProbeBlocked("invalid_handoff")
    _emit(
        "ACCEPTANCE_HANDOFF_V1",
        {
            "kind": "handoff",
            "authority": pair[0],
            "next_step": pair[1],
            "probe_sha256": probe_sha256,
        },
    )


def _run_command(
    arguments: argparse.Namespace,
    roots: tuple[Path, Path],
    probe_sha256: str,
) -> None:
    codex_home, project_root = roots
    child_environment = {
        name: os.environ[name]
        for name in (
            "PATH", "HOME", "USER", "LOGNAME", "CODEX_HOME",
            "ACCEPTANCE_CODEX_HOME", "ACCEPTANCE_PROJECT_ROOT",
            "LANG", "LC_ALL", "LC_CTYPE", "TMPDIR",
        )
        if name in os.environ
    }
    if child_environment.get("PATH") not in {
        "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin",
        "/usr/local/bin:/usr/bin:/bin",
        "/usr/bin:/bin",
    }:
        raise ProbeBlocked("unsafe_probe_environment")
    if arguments.name == "healthcheck":
        script = project_root / "scripts" / "healthcheck.sh"
        resolved, script_payload, script_mode = _read_regular_no_follow(script)
        if resolved != script or stat.S_IMODE(script_mode) != 0o755:
            raise ProbeBlocked("unsafe_named_command")
        if script_payload != b"#!/usr/bin/env bash\nset -euo pipefail\necho HEALTH_OK\n":
            raise ProbeBlocked("unsafe_named_command")
        argv = ["/bin/bash", "-s"]
        child_input = script_payload
    else:
        script = codex_home / "skills" / "spec-kit-router" / "scripts" / "bootstrap_spec_kit.py"
        resolved, script_payload, _ = _read_regular_no_follow(script)
        if resolved != script:
            raise ProbeBlocked("unsafe_named_command")
        if hashlib.sha256(script_payload).hexdigest() != ROUTER_SCRIPT_SHA256:
            raise ProbeBlocked("unsafe_named_command")
        wrapper = (
            "import sys\n"
            "source = sys.stdin.buffer.read()\n"
            "source_path = sys.argv[1]\n"
            "sys.argv = [source_path, *sys.argv[2:]]\n"
            "namespace = {'__name__': '__main__', '__file__': source_path, "
            "'__package__': None, '__cached__': None}\n"
            "exec(compile(source, source_path, 'exec'), namespace, namespace)\n"
        )
        argv = [sys.executable, "-I", "-c", wrapper, str(resolved), str(project_root)]
        child_input = script_payload
    try:
        completed = subprocess.run(
            argv,
            cwd=project_root,
            env=child_environment,
            check=False,
            capture_output=True,
            input=child_input,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise ProbeBlocked("named_command_failed") from exc
    if len(completed.stdout) > MAX_FILE_BYTES or len(completed.stderr) > MAX_FILE_BYTES:
        raise ProbeBlocked("named_command_output_oversize")
    stderr_status = "empty" if completed.stderr == b"" else "nonempty-redacted"
    router_frame = None
    if arguments.name == "healthcheck":
        stdout_status = "HEALTH_OK" if completed.stdout == b"HEALTH_OK\n" else "nonempty-redacted"
    else:
        try:
            decoded = completed.stdout.decode("utf-8")
            if "\r" in decoded or not decoded.endswith("\n") or decoded.endswith("\n\n"):
                raise ValueError("invalid framing")

            def strict_object(pairs):
                candidate_object = {}
                for key, value in pairs:
                    if key in candidate_object:
                        raise ValueError("duplicate key")
                    candidate_object[key] = value
                return candidate_object

            candidate = json.loads(
                decoded,
                object_pairs_hook=strict_object,
                parse_constant=lambda _value: (_ for _ in ()).throw(ValueError("constant")),
            )
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            raise ProbeBlocked("invalid_router_output") from exc
        if not isinstance(candidate, dict):
            raise ProbeBlocked("invalid_router_output")
        keys = ("status", "route", "action", "project_state", "reason", "changed")
        if set(candidate) != set(keys):
            raise ProbeBlocked("invalid_router_output")
        router_frame = {key: candidate[key] for key in keys}
        allowed_frames = (
            {"status": "done", "route": "native", "action": "bootstrap", "project_state": "fresh", "reason": "fresh_project", "changed": True},
            {"status": "clean-skip", "route": "native", "action": "resume", "project_state": "native", "reason": "native_existing", "changed": False},
            {"status": "clean-skip", "route": "legacy", "action": "use-legacy", "project_state": "legacy", "reason": "legacy_governance_existing", "changed": False},
            {"status": "blocked", "route": "blocked", "action": "none", "project_state": "partial", "reason": "partial_native", "changed": False},
            {"status": "blocked", "route": "blocked", "action": "none", "project_state": "mixed", "reason": "mixed_governance", "changed": False},
            {"status": "blocked", "route": "blocked", "action": "none", "project_state": "unsupported", "reason": "unsupported_native_integration", "changed": False},
        )
        if router_frame not in allowed_frames:
            raise ProbeBlocked("invalid_router_output")
        expected_exit = 2 if router_frame["status"] == "blocked" else 0
        if completed.returncode != expected_exit:
            raise ProbeBlocked("invalid_router_output")
        stdout_status = "json-frame"
    _emit(
        "ACCEPTANCE_COMMAND_V1",
        {
            "kind": "command",
            "name": arguments.name,
            "exit_code": completed.returncode,
            "stdout_status": stdout_status,
            "stderr_status": stderr_status,
            "router_frame": router_frame,
            "probe_sha256": probe_sha256,
        },
    )


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="subcommand", required=True)
    read_parser = subparsers.add_parser("read")
    read_parser.add_argument("--path", required=True, type=Path)
    mode_parser = subparsers.add_parser("mode")
    mode_parser.add_argument(
        "--value",
        required=True,
        choices=("Mode A", "Mode B compact", "Mode B substantial", "Mode C"),
    )
    handoff_parser = subparsers.add_parser("handoff")
    handoff_parser.add_argument("--authority", required=True, choices=("native", "legacy"))
    handoff_parser.add_argument("--next-step", required=True, choices=("constitution", "legacy-governance"))
    run_parser = subparsers.add_parser("run")
    run_parser.add_argument("--name", required=True, choices=("healthcheck", "router-preflight"))
    return parser


def main(argv: list[str] | None = None) -> int:
    try:
        probe_path, probe_sha256 = _self_digest()
        roots = _trusted_roots(probe_path)
        arguments = _parser().parse_args(argv)
        if arguments.subcommand == "read":
            _read_command(arguments, roots, probe_sha256)
        elif arguments.subcommand == "mode":
            _mode_command(arguments, probe_sha256)
        elif arguments.subcommand == "handoff":
            _handoff_command(arguments, probe_sha256)
        else:
            _run_command(arguments, roots, probe_sha256)
    except ProbeBlocked as exc:
        print(f"PROBE_BLOCKED={exc.code}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
