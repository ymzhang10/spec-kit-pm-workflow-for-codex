#!/usr/bin/env python3
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path
import re
import stat
import subprocess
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
GIT_PLUMBING_TIMEOUT_SECONDS = 5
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
            rb"@"
            rb"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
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
GIT_STATE_ENVIRONMENT_KEYS = {
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_CEILING_DIRECTORIES",
    "GIT_COMMON_DIR",
    "GIT_CONFIG_GLOBAL",
    "GIT_CONFIG_NOSYSTEM",
    "GIT_CONFIG_PARAMETERS",
    "GIT_CONFIG_SYSTEM",
    "GIT_DIR",
    "GIT_DISCOVERY_ACROSS_FILESYSTEM",
    "GIT_EXEC_PATH",
    "GIT_INDEX_FILE",
    "GIT_NAMESPACE",
    "GIT_OBJECT_DIRECTORY",
    "GIT_PREFIX",
    "GIT_QUARANTINE_PATH",
    "GIT_SUPER_PREFIX",
    "GIT_WORK_TREE",
}


@dataclass(frozen=True, order=True)
class Finding:
    code: str
    path: str
    detail: str


@dataclass(frozen=True)
class GitEntry:
    mode: str
    object_id: str


@dataclass(frozen=True)
class GitView:
    confirmed_root: bool
    tracked: frozenset[str]
    index_modes: dict[str, str]
    ignored_untracked: frozenset[str]
    outgoing_findings: tuple[Finding, ...]


def _relative(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()


def _safe_relative(relative: str, forbidden_markers: tuple[str, ...]) -> str:
    if any(0xD800 <= ord(character) <= 0xDFFF for character in relative):
        return "[redacted-non-utf8-path]"
    encoded = relative.encode("utf-8", errors="surrogateescape")
    if any(marker and marker in relative for marker in forbidden_markers):
        return "[redacted-private-path]"
    if any(pattern.search(encoded) for _, pattern in FORBIDDEN_PATTERNS):
        return "[redacted-private-path]"
    return relative


def _git_environment() -> dict[str, str]:
    environment = dict(os.environ)
    for key in tuple(environment):
        if (
            key in GIT_STATE_ENVIRONMENT_KEYS
            or key.startswith("GIT_TRACE")
            or key == "GIT_CONFIG_COUNT"
            or key.startswith("GIT_CONFIG_KEY_")
            or key.startswith("GIT_CONFIG_VALUE_")
        ):
            environment.pop(key, None)
    environment["GIT_CONFIG_NOSYSTEM"] = "1"
    environment["GIT_CONFIG_GLOBAL"] = os.devnull
    environment["GIT_NO_LAZY_FETCH"] = "1"
    environment["GIT_NO_REPLACE_OBJECTS"] = "1"
    environment["GIT_OPTIONAL_LOCKS"] = "0"
    environment["GIT_TERMINAL_PROMPT"] = "0"
    environment["LC_ALL"] = "C"
    return environment


def _git_bytes(root: Path, *arguments: str) -> tuple[int, bytes] | None:
    try:
        completed = subprocess.run(
            [
                "git",
                "-C",
                str(root),
                "-c",
                "core.fsmonitor=false",
                "-c",
                "core.untrackedCache=false",
                *arguments,
            ],
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env=_git_environment(),
            timeout=GIT_PLUMBING_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return completed.returncode, completed.stdout


def _git_paths(root: Path, *arguments: str) -> frozenset[str] | None:
    result = _git_bytes(root, "ls-files", "-z", *arguments)
    if result is None or result[0] != 0:
        return None
    return frozenset(
        item.decode("utf-8", errors="surrogateescape")
        for item in result[1].split(b"\0")
        if item
    )


def _git_index_entries(root: Path) -> dict[str, GitEntry] | None:
    result = _git_bytes(root, "ls-files", "--stage", "-z")
    if result is None or result[0] != 0:
        return None

    entries: dict[str, GitEntry] = {}
    try:
        for record in result[1].split(b"\0"):
            if not record:
                continue
            header, raw_path = record.split(b"\t", 1)
            raw_mode, raw_object_id, raw_stage = header.split(b" ")
            if (
                raw_stage != b"0"
                or not raw_mode.isdigit()
                or not re.fullmatch(rb"[0-9a-f]{40,64}", raw_object_id)
            ):
                return None
            path = raw_path.decode("utf-8", errors="surrogateescape")
            if path in entries:
                return None
            entries[path] = GitEntry(
                raw_mode.decode("ascii"), raw_object_id.decode("ascii")
            )
    except (UnicodeDecodeError, ValueError):
        return None
    return entries


def _git_index_flags(root: Path) -> tuple[frozenset[str], bool] | None:
    result = _git_bytes(root, "ls-files", "-v", "-z")
    if result is None or result[0] != 0:
        return None
    paths: set[str] = set()
    flags_allowed = True
    try:
        for record in result[1].split(b"\0"):
            if not record:
                continue
            if len(record) < 3 or record[1:2] != b" ":
                return None
            path = record[2:].decode("utf-8", errors="surrogateescape")
            if path in paths:
                return None
            paths.add(path)
            if record[:1] != b"H":
                flags_allowed = False
    except UnicodeDecodeError:
        return None
    return frozenset(paths), flags_allowed


def _git_head_entries(root: Path) -> dict[str, GitEntry] | None:
    result = _git_bytes(root, "ls-tree", "-r", "-z", "--full-tree", "HEAD")
    if result is None or result[0] != 0:
        return None
    entries: dict[str, GitEntry] = {}
    try:
        for record in result[1].split(b"\0"):
            if not record:
                continue
            header, raw_path = record.split(b"\t", 1)
            raw_mode, raw_type, raw_object_id = header.split(b" ")
            if (
                raw_type != b"blob"
                or not raw_mode.isdigit()
                or not re.fullmatch(rb"[0-9a-f]{40,64}", raw_object_id)
            ):
                return None
            path = raw_path.decode("utf-8", errors="surrogateescape")
            if path in entries:
                return None
            entries[path] = GitEntry(
                raw_mode.decode("ascii"), raw_object_id.decode("ascii")
            )
    except (UnicodeDecodeError, ValueError):
        return None
    return entries


def _fixed_git_finding(code: str, detail: str) -> Finding:
    return Finding(code, "", detail)


def _blocked_git_view(
    code: str, detail: str, *, unconfirmed_metadata: bool = False
) -> GitView:
    findings = [_fixed_git_finding(code, detail)]
    if unconfirmed_metadata:
        findings.append(
            _fixed_git_finding(
                "forbidden_git_metadata",
                "Unconfirmed Git metadata is not publishable",
            )
        )
    return GitView(
        confirmed_root=False,
        tracked=frozenset(),
        index_modes={},
        ignored_untracked=frozenset(),
        outgoing_findings=tuple(sorted(set(findings))),
    )


def _snapshot_path_findings(
    relative: str, forbidden_markers: tuple[str, ...]
) -> list[Finding]:
    findings: list[Finding] = []
    fixed_path = "[redacted-git-snapshot]"
    encoded = relative.encode("utf-8", errors="surrogateescape")
    if any(marker and marker in relative for marker in forbidden_markers):
        findings.append(
            Finding(
                "forbidden_private_marker",
                fixed_path,
                "private marker occurs in a Git snapshot path",
            )
        )
    for pattern_name, pattern in FORBIDDEN_PATTERNS:
        if pattern.search(encoded):
            findings.append(
                Finding(
                    "forbidden_content",
                    fixed_path,
                    f"matched forbidden pattern in Git snapshot path: {pattern_name}",
                )
            )
    parts = Path(relative).parts
    name = parts[-1] if parts else ""
    generated = (
        bool(parts and parts[0] in FORBIDDEN_TOP_LEVEL)
        or bool(set(parts) & FORBIDDEN_GENERATED_PARTS)
        or ".git" in parts
        or name in FORBIDDEN_GENERATED_NAMES
        or Path(name).suffix in FORBIDDEN_GENERATED_SUFFIXES
        or name.startswith(FORBIDDEN_GENERATED_PREFIXES)
        or name.endswith("~")
        or name.lower().endswith((".bak", ".backup"))
        or ".backup-" in name.lower()
    )
    if generated:
        findings.append(
            Finding(
                "forbidden_generated_path",
                fixed_path,
                "generated or local-only Git snapshot path is not publishable",
            )
        )
    return findings


def _snapshot_content_findings(
    data: bytes, forbidden_markers: tuple[str, ...]
) -> list[Finding]:
    findings: list[Finding] = []
    fixed_path = "[redacted-git-snapshot]"
    if re.search(rb"[ \t]+\r?$", data, flags=re.MULTILINE):
        findings.append(
            Finding(
                "trailing_whitespace",
                fixed_path,
                "Git snapshot text line has trailing whitespace",
            )
        )
    for marker in forbidden_markers:
        if marker and marker.encode("utf-8") in data:
            findings.append(
                Finding(
                    "forbidden_private_marker",
                    fixed_path,
                    "matched caller-supplied private marker in Git snapshot",
                )
            )
    for pattern_name, pattern in FORBIDDEN_PATTERNS:
        if pattern.search(data):
            findings.append(
                Finding(
                    "forbidden_content",
                    fixed_path,
                    f"matched forbidden pattern in Git snapshot: {pattern_name}",
                )
            )
    return findings


def _raw_git_blob(
    root: Path, object_id: str, max_file_bytes: int
) -> tuple[bytes | None, list[Finding]]:
    failure = _fixed_git_finding(
        "git_outgoing_check_failed",
        "Git outgoing-state verification could not be completed",
    )
    size_result = _git_bytes(root, "cat-file", "-s", object_id)
    if size_result is None or size_result[0] != 0:
        return None, [failure]
    try:
        size = int(size_result[1].strip())
    except ValueError:
        return None, [failure]
    if size < 0:
        return None, [failure]
    if size > max_file_bytes:
        return None, [
            Finding(
                "oversized_public_file",
                "[redacted-git-snapshot]",
                f"Git snapshot file exceeds {max_file_bytes} bytes",
            )
        ]
    content_result = _git_bytes(root, "cat-file", "blob", object_id)
    if (
        content_result is None
        or content_result[0] != 0
        or len(content_result[1]) != size
    ):
        return None, [failure]
    return content_result[1], []


def _confirmed_git_view(
    root: Path,
    forbidden_markers: tuple[str, ...],
    max_file_bytes: int,
) -> GitView:
    findings: list[Finding] = []
    index_entries = _git_index_entries(root)
    head_entries = _git_head_entries(root)
    index_flags = _git_index_flags(root)
    ignored_untracked = _git_paths(
        root, "--others", "--ignored", "--exclude-standard"
    )
    if (
        index_entries is None
        or head_entries is None
        or index_flags is None
        or ignored_untracked is None
    ):
        return _blocked_git_view(
            "git_outgoing_check_failed",
            "Git outgoing-state verification could not be completed",
        )

    allowed_modes = {"100644", "100755"}
    if any(entry.mode not in allowed_modes for entry in index_entries.values()):
        findings.append(
            _fixed_git_finding(
                "git_unsupported_index_entry",
                "Git index contains a non-regular public entry",
            )
        )
    if any(entry.mode not in allowed_modes for entry in head_entries.values()):
        findings.append(
            _fixed_git_finding(
                "git_unsupported_head_entry",
                "Git HEAD contains a non-regular public entry",
            )
        )
    if index_entries != head_entries:
        findings.append(
            _fixed_git_finding(
                "git_index_differs_from_head",
                "Git index must exactly match the raw HEAD tree",
            )
        )
    if index_flags is not None:
        flag_paths, flags_allowed = index_flags
        if flag_paths != frozenset(index_entries):
            findings.append(
                _fixed_git_finding(
                    "git_outgoing_check_failed",
                    "Git outgoing-state verification could not be completed",
                )
            )
        if not flags_allowed:
            findings.append(
                _fixed_git_finding(
                    "git_index_flag_not_allowed",
                    "Git index contains a hidden or special entry flag",
                )
            )

    all_entries = list(index_entries.items()) + list(head_entries.items())
    for path, _entry in all_entries:
        findings.extend(_snapshot_path_findings(path, forbidden_markers))

    blob_data: dict[str, bytes | None] = {}
    for _path, entry in all_entries:
        if entry.mode not in allowed_modes or entry.object_id in blob_data:
            continue
        data, blob_findings = _raw_git_blob(root, entry.object_id, max_file_bytes)
        blob_data[entry.object_id] = data
        findings.extend(blob_findings)
        if data is not None:
            findings.extend(_snapshot_content_findings(data, forbidden_markers))

    mismatch = _fixed_git_finding(
        "git_worktree_differs_from_index",
        "Tracked worktree files must exactly match raw index blobs and modes",
    )
    for path, entry in index_entries.items():
        expected = blob_data.get(entry.object_id)
        if entry.mode not in allowed_modes or expected is None:
            continue
        try:
            observed, observed_mode = _read_limited_with_mode(
                root, path, max_file_bytes
            )
        except (OSError, RuntimeError, ValueError):
            findings.append(mismatch)
            continue
        expected_mode = 0o755 if entry.mode == "100755" else 0o644
        if observed_mode != expected_mode or observed != expected:
            findings.append(mismatch)

    return GitView(
        confirmed_root=True,
        tracked=frozenset(index_entries),
        index_modes={path: entry.mode for path, entry in index_entries.items()},
        ignored_untracked=ignored_untracked,
        outgoing_findings=tuple(sorted(set(findings))),
    )


def _git_view(
    root: Path,
    forbidden_markers: tuple[str, ...],
    max_file_bytes: int,
) -> GitView | None:
    metadata_present = (root / ".git").exists() or (root / ".git").is_symlink()
    inside_result = _git_bytes(root, "rev-parse", "--is-inside-work-tree")
    bare_result = _git_bytes(root, "rev-parse", "--is-bare-repository")
    if inside_result is None or bare_result is None:
        return _blocked_git_view(
            "git_outgoing_check_failed",
            "Git repository classification could not be completed",
            unconfirmed_metadata=metadata_present,
        )
    if inside_result[0] < 0 or bare_result[0] < 0:
        return _blocked_git_view(
            "git_outgoing_check_failed",
            "Git repository classification could not be completed",
            unconfirmed_metadata=metadata_present,
        )
    if bare_result[0] == 0 and bare_result[1].strip() == b"true":
        return _blocked_git_view(
            "git_repository_root_invalid",
            "Bare Git repositories are not public working-tree roots",
        )
    if inside_result[0] != 0:
        if metadata_present or bare_result[0] == 0:
            return _blocked_git_view(
                "git_outgoing_check_failed",
                "Git repository classification could not be completed",
                unconfirmed_metadata=metadata_present,
            )
        return None
    if inside_result[1].strip() != b"true":
        return _blocked_git_view(
            "git_repository_root_invalid",
            "Git repository root must be a non-bare working tree",
        )

    top_result = _git_bytes(root, "rev-parse", "--show-toplevel")
    if top_result is None or top_result[0] != 0:
        return _blocked_git_view(
            "git_outgoing_check_failed",
            "Git repository classification could not be completed",
            unconfirmed_metadata=metadata_present,
        )
    try:
        top_text = top_result[1].rstrip(b"\r\n").decode(
            "utf-8", errors="surrogateescape"
        )
        top = Path(top_text).resolve(strict=True)
    except (OSError, RuntimeError, ValueError):
        return _blocked_git_view(
            "git_outgoing_check_failed",
            "Git repository classification could not be completed",
            unconfirmed_metadata=metadata_present,
        )
    if top != root:
        return _blocked_git_view(
            "git_repository_root_invalid",
            "Validation root must be the exact Git working-tree root",
        )
    return _confirmed_git_view(root, forbidden_markers, max_file_bytes)


def _is_ignored_untracked(relative: str, git_view: GitView | None) -> bool:
    if git_view is None or not git_view.confirmed_root:
        return False
    if relative in git_view.tracked:
        return False
    if relative in git_view.ignored_untracked:
        return True
    prefix = relative.rstrip("/") + "/"
    if any(item.startswith(prefix) for item in git_view.tracked):
        return False
    return any(item.startswith(prefix) for item in git_view.ignored_untracked)


def _walk(root: Path, confirmed_git_root: bool) -> Iterable[Path]:
    for path in sorted(root.rglob("*"), key=lambda item: item.as_posix()):
        relative = path.relative_to(root)
        if confirmed_git_root and relative.parts and relative.parts[0] == ".git":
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


def _configured_path(root: Path, relative: str) -> tuple[Path, str] | None:
    try:
        candidate_fragment = Path(relative)
        if not relative or candidate_fragment.is_absolute():
            return None
        normalized_fragment = Path(os.path.normpath(relative))
        if not normalized_fragment.parts or ".." in normalized_fragment.parts:
            return None
        lexical_candidate = root / normalized_fragment
        if lexical_candidate.is_symlink():
            try:
                lexical_candidate.resolve(strict=True)
            except (OSError, RuntimeError):
                return None
            return None
        candidate = lexical_candidate.resolve(strict=False)
        candidate.relative_to(root)
    except (OSError, RuntimeError, ValueError):
        return None
    return candidate, normalized_fragment.as_posix()


def _read_limited_with_mode(
    root: Path, relative: str, max_file_bytes: int
) -> tuple[bytes, int]:
    if max_file_bytes < 0:
        raise ValueError("invalid size limit")
    parts = Path(relative).parts
    if not parts or any(part in {"", ".", ".."} for part in parts):
        raise ValueError("invalid repository-relative path")
    nofollow = getattr(os, "O_NOFOLLOW", 0)
    nonblock = getattr(os, "O_NONBLOCK", 0)
    directory = getattr(os, "O_DIRECTORY", 0)
    root_fd = os.open(root, os.O_RDONLY | directory)
    directory_fds: list[int] = []
    file_fd: int | None = None
    try:
        parent_fd = root_fd
        for part in parts[:-1]:
            child_fd = os.open(
                part,
                os.O_RDONLY | directory | nofollow,
                dir_fd=parent_fd,
            )
            directory_fds.append(child_fd)
            parent_fd = child_fd
        file_fd = os.open(
            parts[-1],
            os.O_RDONLY | nofollow | nonblock,
            dir_fd=parent_fd,
        )
        metadata = os.fstat(file_fd)
        if not stat.S_ISREG(metadata.st_mode):
            raise OSError("not a regular file")
        chunks: list[bytes] = []
        remaining = max_file_bytes + 1
        while remaining > 0:
            chunk = os.read(file_fd, min(64 * 1024, remaining))
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        return b"".join(chunks), stat.S_IMODE(metadata.st_mode)
    finally:
        if file_fd is not None:
            os.close(file_fd)
        for opened_fd in reversed(directory_fds):
            os.close(opened_fd)
        os.close(root_fd)


def _read_limited(root: Path, relative: str, max_file_bytes: int) -> bytes | None:
    data, _mode = _read_limited_with_mode(root, relative, max_file_bytes)
    return data


def _path_pattern_findings(
    raw_relative: str,
    safe_relative: str,
    forbidden_markers: tuple[str, ...],
) -> list[Finding]:
    findings: list[Finding] = []
    encoded_relative = raw_relative.encode("utf-8", errors="surrogateescape")
    if any(marker and marker in raw_relative for marker in forbidden_markers):
        findings.append(
            Finding(
                "forbidden_private_marker",
                safe_relative,
                "private marker occurs in a repository path",
            )
        )
    for pattern_name, pattern in FORBIDDEN_PATTERNS:
        if pattern.search(encoded_relative):
            findings.append(
                Finding(
                    "forbidden_content",
                    safe_relative,
                    f"matched forbidden pattern in repository path: {pattern_name}",
                )
            )
    return findings


def validate_repository(
    root: Path,
    required_paths: tuple[str, ...] = REQUIRED_PATHS,
    executable_paths: tuple[str, ...] = EXECUTABLE_PATHS,
    forbidden_markers: tuple[str, ...] = (),
    max_file_bytes: int = MAX_PUBLIC_FILE_BYTES,
) -> list[Finding]:
    try:
        root = root.resolve(strict=True)
    except (OSError, RuntimeError, ValueError):
        return [
            Finding(
                "invalid_repository_root",
                "[redacted-root]",
                "repository root is unavailable",
            )
        ]
    if not root.is_dir():
        return [
            Finding(
                "invalid_repository_root",
                "[redacted-root]",
                "repository root is not a directory",
            )
        ]
    if (
        not isinstance(max_file_bytes, int)
        or isinstance(max_file_bytes, bool)
        or max_file_bytes < 0
    ):
        return [
            Finding(
                "invalid_max_file_bytes",
                "",
                "maximum public file size must be a non-negative integer",
            )
        ]

    findings: list[Finding] = []
    git_view = _git_view(root, forbidden_markers, max_file_bytes)
    if git_view is not None:
        findings.extend(git_view.outgoing_findings)
        if not git_view.confirmed_root:
            return sorted(set(findings))

    for relative in required_paths:
        configured = _configured_path(root, relative)
        if configured is None:
            findings.append(
                Finding(
                    "invalid_configured_path",
                    "[redacted-invalid-path]",
                    "required path must remain within the repository",
                )
            )
            continue
        path, normalized_relative = configured
        safe_relative = _safe_relative(relative, forbidden_markers)
        if (
            git_view is not None
            and git_view.confirmed_root
            and normalized_relative not in git_view.tracked
        ):
            findings.append(
                Finding(
                    "required_path_not_tracked",
                    safe_relative,
                    "required public file must be tracked in the Git index",
                )
            )
        if not path.is_file():
            findings.append(
                Finding(
                    "missing_required_path",
                    safe_relative,
                    "required public file is missing",
                )
            )

    for path in _walk(root, git_view is not None and git_view.confirmed_root):
        raw_relative = _relative(root, path)
        if _is_ignored_untracked(raw_relative, git_view):
            continue
        relative = _safe_relative(raw_relative, forbidden_markers)
        relative_parts = path.relative_to(root).parts
        parts = set(relative_parts)
        findings.extend(
            _path_pattern_findings(raw_relative, relative, forbidden_markers)
        )
        private_top_level = bool(
            relative_parts and relative_parts[0] in FORBIDDEN_TOP_LEVEL
        )
        git_metadata = ".git" in relative_parts
        if git_metadata:
            findings.append(
                Finding(
                    "forbidden_git_metadata",
                    "[redacted-git-metadata]",
                    "unconfirmed or nested Git metadata is not publishable",
                )
            )
            continue
        generated_or_private = (
            private_top_level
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
                    "[redacted-local-path]" if private_top_level else relative,
                    "generated or local-only path is not publishable",
                )
            )
            continue
        try:
            metadata = path.lstat()
        except (OSError, RuntimeError, ValueError) as error:
            findings.append(
                Finding(
                    "file_inspection_error",
                    relative,
                    f"path metadata could not be inspected: {type(error).__name__}",
                )
            )
            continue
        if stat.S_ISLNK(metadata.st_mode):
            findings.append(
                Finding("symlink_not_allowed", relative, "repository symlinks are blocked")
            )
            continue
        if stat.S_ISDIR(metadata.st_mode):
            continue
        if not stat.S_ISREG(metadata.st_mode):
            findings.append(
                Finding(
                    "unsupported_path_type",
                    relative,
                    "only regular files and directories are publishable",
                )
            )
            continue
        observed_size = metadata.st_size
        if observed_size > max_file_bytes:
            findings.append(
                Finding(
                    "oversized_public_file",
                    relative,
                    f"public file exceeds {max_file_bytes} bytes",
                )
            )
            continue
        try:
            data = _read_limited(root, raw_relative, max_file_bytes)
        except (OSError, RuntimeError, ValueError) as error:
            findings.append(
                Finding(
                    "file_inspection_error",
                    relative,
                    f"file bytes could not be inspected: {type(error).__name__}",
                )
            )
            continue
        if data is None:
            findings.append(
                Finding(
                    "file_inspection_error",
                    relative,
                    "file bytes could not be inspected safely",
                )
            )
            continue
        if len(data) > max_file_bytes:
            findings.append(
                Finding(
                    "oversized_public_file",
                    relative,
                    f"public file exceeds {max_file_bytes} bytes",
                )
            )
            continue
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
                try:
                    lexical_candidate = path.parent / relative_target
                    if lexical_candidate.is_symlink():
                        candidate = lexical_candidate.resolve(strict=True)
                    else:
                        candidate = lexical_candidate.resolve(strict=False)
                    candidate.relative_to(root)
                except (OSError, RuntimeError):
                    findings.append(
                        Finding(
                            "relative_link_unresolved",
                            relative,
                            "relative Markdown target could not be resolved safely",
                        )
                    )
                    continue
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
        configured = _configured_path(root, relative)
        if configured is None:
            findings.append(
                Finding(
                    "invalid_configured_path",
                    "[redacted-invalid-path]",
                    "executable path must remain within the repository",
                )
            )
            continue
        path, normalized_relative = configured
        safe_relative = _safe_relative(relative, forbidden_markers)
        if (
            git_view is not None
            and git_view.confirmed_root
            and normalized_relative not in git_view.tracked
        ):
            findings.append(
                Finding(
                    "executable_path_not_tracked",
                    safe_relative,
                    "required executable must be tracked in the Git index",
                )
            )
        elif (
            git_view is not None
            and git_view.confirmed_root
            and git_view.index_modes.get(normalized_relative) != "100755"
        ):
            findings.append(
                Finding(
                    "wrong_executable_index_mode",
                    safe_relative,
                    "required executable index mode must be 100755",
                )
            )
        if not path.is_file():
            findings.append(
                Finding(
                    "missing_executable_path",
                    safe_relative,
                    "required executable file is missing",
                )
            )
            continue
        try:
            mode = stat.S_IMODE(path.stat().st_mode)
        except (OSError, RuntimeError) as error:
            findings.append(
                Finding(
                    "file_inspection_error",
                    safe_relative,
                    f"executable mode could not be inspected: {type(error).__name__}",
                )
            )
            continue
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
        root = Path(args.root).expanduser()
        findings = validate_repository(
            root,
            forbidden_markers=tuple(marker for marker in args.forbid_marker if marker),
        )
    except (OSError, RuntimeError, TypeError, ValueError) as error:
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
    print(json.dumps(payload, ensure_ascii=True, sort_keys=True))
    return 2 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
