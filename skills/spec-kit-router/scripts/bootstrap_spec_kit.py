#!/usr/bin/env python3
"""Safely bootstrap a pinned, local GitHub Spec Kit bundle into a project."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import sys
import tempfile
from typing import Any, Iterable


RESULT_SCHEMA_VERSION = 1
MANIFEST_SCHEMA_VERSION = 2
SPEC_KIT_VERSION = "0.13.0"
SOURCE_REPOSITORY = "https://github.com/github/spec-kit"
SOURCE_TAG = "v0.13.0"
SOURCE_TAG_OBJECT = "7c95192e6b1a164f5294cc9f2e3851b28d3ba171"
SOURCE_COMMIT = "9a30db484b0876cb7e5a391cf735d59bd968e985"
GENERATED_PILOT_COMMIT = "46b0234b0b62950fd898341021719babbfff01f1"
EXPECTED_AGENTS_TREE = "8fc7befbbfe8b661af58a1c18c62cceec67511bc"
EXPECTED_SPECIFY_TREE = "e8b868e51cc9823bbbea597e6faf37249d8526a5"
EXPECTED_MODE_CONTRACT = "git-storage-and-runtime-install-v1"
EXPECTED_GENERATION_COMMAND = [
    "uvx",
    "--from",
    ".",
    "specify",
    "init",
    "--here",
    "--integration",
    "codex",
    "--integration-options=--skills",
    "--script",
    "sh",
    "--ignore-agent-tools",
]
EXPECTED_BUNDLE_DIGEST = "sha256:f7dbd5e2fe5f16781d2fd9a8cb4d9dbd64fec19af9c02e939f6240020c0e61c1"
EXPECTED_LICENSE_SHA256 = "2510b446bc1f0cf9702453075d20cd88631e20e5642658edb7325d9c1eb534f7"
SKILL_ROOT = Path(__file__).resolve().parents[1]
BUNDLE_ROOT = SKILL_ROOT / "assets" / f"spec-kit-{SPEC_KIT_VERSION}"
PROJECT_ASSETS = BUNDLE_ROOT / "project"
MANIFEST_PATH = BUNDLE_ROOT / "manifest.json"
LICENSE_PATH = BUNDLE_ROOT / "LICENSE"
LOCK_NAME = ".spec-kit-router-bootstrap.lock"
STAGE_PREFIX = ".spec-kit-router-stage-"

CORE_SKILLS = (
    "speckit-constitution",
    "speckit-specify",
    "speckit-clarify",
    "speckit-plan",
    "speckit-checklist",
    "speckit-tasks",
    "speckit-analyze",
    "speckit-implement",
    "speckit-converge",
    "speckit-taskstoissues",
)

CORE_SPECIFY_FILES = (
    ".specify/init-options.json",
    ".specify/integration.json",
    ".specify/integrations/codex.manifest.json",
    ".specify/integrations/speckit.manifest.json",
    ".specify/memory/.constitution-template.json",
    ".specify/memory/constitution.md",
    ".specify/scripts/bash/check-prerequisites.sh",
    ".specify/scripts/bash/common.sh",
    ".specify/scripts/bash/create-new-feature.sh",
    ".specify/scripts/bash/setup-plan.sh",
    ".specify/scripts/bash/setup-tasks.sh",
    ".specify/templates/checklist-template.md",
    ".specify/templates/constitution-template.md",
    ".specify/templates/plan-template.md",
    ".specify/templates/spec-template.md",
    ".specify/templates/tasks-template.md",
    ".specify/workflows/speckit/workflow.yml",
    ".specify/workflows/workflow-registry.json",
)

REQUIRED_NATIVE_PATHS = CORE_SPECIFY_FILES + tuple(
    f".agents/skills/{skill}/SKILL.md" for skill in CORE_SKILLS
)
EXECUTABLE_NATIVE_PATHS = tuple(
    path for path in CORE_SPECIFY_FILES if path.startswith(".specify/scripts/bash/")
)


class JsonArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise ValueError(message)


class BootstrapBlocked(Exception):
    def __init__(
        self,
        reason: str,
        *,
        conflicts: Iterable[str] = (),
        warnings: Iterable[str] = (),
        errors: Iterable[str] = (),
        changed: bool = False,
        project_state: str | None = None,
    ) -> None:
        super().__init__(reason)
        self.reason = reason
        self.conflicts = sorted(set(conflicts))
        self.warnings = list(warnings)
        self.errors = list(errors)
        self.changed = changed
        self.project_state = project_state


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def lexists(path: Path) -> bool:
    return os.path.lexists(path)


def relative_path(project_root: Path, path: Path) -> str:
    return path.relative_to(project_root).as_posix()


def load_manifest_metadata() -> dict[str, Any]:
    try:
        data = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def validate_bundle() -> tuple[dict[str, Any], list[dict[str, Any]]]:
    try:
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise BootstrapBlocked(
            "asset_integrity_failed", errors=[f"manifest_unreadable:{type(exc).__name__}"]
        ) from exc

    expected_metadata = {
        "schema_version": MANIFEST_SCHEMA_VERSION,
        "name": "github/spec-kit",
        "version": SPEC_KIT_VERSION,
        "source_repository": SOURCE_REPOSITORY,
        "source_tag": SOURCE_TAG,
        "source_tag_object": SOURCE_TAG_OBJECT,
        "source_commit": SOURCE_COMMIT,
        "generated_pilot_commit": GENERATED_PILOT_COMMIT,
        "generation_command": EXPECTED_GENERATION_COMMAND,
        "agents_tree": EXPECTED_AGENTS_TREE,
        "specify_tree": EXPECTED_SPECIFY_TREE,
        "mode_contract": EXPECTED_MODE_CONTRACT,
    }
    for key, expected in expected_metadata.items():
        if manifest.get(key) != expected:
            raise BootstrapBlocked(
                "asset_integrity_failed", errors=[f"manifest_metadata_mismatch:{key}"]
            )

    entries = manifest.get("files")
    if not isinstance(entries, list) or not entries:
        raise BootstrapBlocked(
            "asset_integrity_failed", errors=["manifest_files_missing"]
        )

    normalized: list[dict[str, Any]] = []
    paths: set[str] = set()
    digest_lines: list[str] = []
    for raw_entry in entries:
        if not isinstance(raw_entry, dict):
            raise BootstrapBlocked(
                "asset_integrity_failed", errors=["manifest_entry_not_object"]
            )
        path_value = raw_entry.get("path")
        if not isinstance(path_value, str):
            raise BootstrapBlocked(
                "asset_integrity_failed", errors=["manifest_path_missing"]
            )
        pure = PurePosixPath(path_value)
        if (
            pure.is_absolute()
            or "\\" in path_value
            or any(part in {"", ".", ".."} for part in pure.parts)
            or not pure.parts
            or pure.parts[0] not in {".agents", ".specify"}
        ):
            raise BootstrapBlocked("asset_path_escape", conflicts=[path_value])
        normalized_path = pure.as_posix()
        if normalized_path in paths:
            raise BootstrapBlocked(
                "asset_integrity_failed", errors=[f"duplicate_manifest_path:{normalized_path}"]
            )
        paths.add(normalized_path)

        mode_value = raw_entry.get("mode")
        install_mode_value = raw_entry.get("install_mode")
        size_value = raw_entry.get("size")
        hash_value = raw_entry.get("sha256")
        if (
            not isinstance(mode_value, str)
            or mode_value not in {"0644", "0755"}
            or not isinstance(install_mode_value, str)
            or install_mode_value not in {"0600", "0644", "0755"}
            or not isinstance(size_value, int)
            or size_value < 0
            or not isinstance(hash_value, str)
            or len(hash_value) != 64
        ):
            raise BootstrapBlocked(
                "asset_integrity_failed", errors=[f"invalid_manifest_entry:{normalized_path}"]
            )

        asset_path = PROJECT_ASSETS.joinpath(*pure.parts)
        if asset_path.is_symlink() or not asset_path.is_file():
            raise BootstrapBlocked(
                "asset_integrity_failed", errors=[f"asset_missing_or_symlink:{normalized_path}"]
            )
        info = asset_path.stat()
        if stat.S_IMODE(info.st_mode) != int(mode_value, 8):
            raise BootstrapBlocked(
                "asset_integrity_failed", errors=[f"asset_mode_mismatch:{normalized_path}"]
            )
        if info.st_size != size_value or sha256_file(asset_path) != hash_value:
            raise BootstrapBlocked(
                "asset_integrity_failed", errors=[f"asset_hash_mismatch:{normalized_path}"]
            )

        normalized_entry = {
            "path": normalized_path,
            "mode": mode_value,
            "install_mode": install_mode_value,
            "size": size_value,
            "sha256": hash_value,
        }
        normalized.append(normalized_entry)
        digest_lines.append(
            f"{mode_value} {install_mode_value} {hash_value} {normalized_path}\n"
        )

    actual_paths: set[str] = set()
    if not PROJECT_ASSETS.is_dir():
        raise BootstrapBlocked(
            "asset_integrity_failed", errors=["asset_project_root_missing"]
        )
    for path in PROJECT_ASSETS.rglob("*"):
        if path.is_symlink():
            raise BootstrapBlocked(
                "asset_integrity_failed",
                errors=[f"asset_symlink:{path.relative_to(PROJECT_ASSETS).as_posix()}"],
            )
        if path.is_file():
            actual_paths.add(path.relative_to(PROJECT_ASSETS).as_posix())
    if actual_paths != paths:
        unexpected = sorted(actual_paths - paths)
        missing = sorted(paths - actual_paths)
        details = [f"unexpected_asset:{path}" for path in unexpected]
        details.extend(f"missing_asset:{path}" for path in missing)
        raise BootstrapBlocked("asset_integrity_failed", errors=details)

    bundle_digest = hashlib.sha256("".join(sorted(digest_lines)).encode()).hexdigest()
    if (
        manifest.get("bundle_digest") != f"sha256:{bundle_digest}"
        or manifest.get("bundle_digest") != EXPECTED_BUNDLE_DIGEST
    ):
        raise BootstrapBlocked(
            "asset_integrity_failed", errors=["bundle_digest_mismatch"]
        )
    expected_license_hash = manifest.get("license_sha256")
    if (
        not isinstance(expected_license_hash, str)
        or expected_license_hash != EXPECTED_LICENSE_SHA256
        or LICENSE_PATH.is_symlink()
        or not LICENSE_PATH.is_file()
        or sha256_file(LICENSE_PATH) != expected_license_hash
    ):
        raise BootstrapBlocked(
            "asset_integrity_failed", errors=["license_hash_mismatch"]
        )

    return manifest, sorted(normalized, key=lambda item: item["path"])


def resolve_project_root(raw_path: str) -> Path:
    candidate = Path(raw_path).expanduser()
    try:
        resolved = candidate.resolve(strict=True)
    except OSError as exc:
        raise BootstrapBlocked(
            "invalid_project_root", errors=[f"project_root_unavailable:{type(exc).__name__}"]
        ) from exc
    if not resolved.is_dir():
        raise BootstrapBlocked(
            "invalid_project_root", conflicts=[str(resolved)], errors=["project_root_not_directory"]
        )
    return resolved


def git_kind(project_root: Path) -> str:
    marker = project_root / ".git"
    if marker.is_dir():
        return "repo"
    if marker.is_file():
        return "worktree"
    return "none"


def iter_existing_components(project_root: Path, relative: PurePosixPath) -> Iterable[Path]:
    current = project_root
    for part in relative.parts:
        current = current / part
        if lexists(current):
            yield current
        else:
            break


def assert_safe_destinations(
    project_root: Path, entries: Iterable[dict[str, Any]] | None = None
) -> None:
    guarded = {
        PurePosixPath(".specify"),
        PurePosixPath(".agents"),
        PurePosixPath(".agents/skills"),
        PurePosixPath("specs"),
        PurePosixPath("specs/constitution.md"),
    }
    for skill in CORE_SKILLS:
        guarded.add(PurePosixPath(f".agents/skills/{skill}"))
        guarded.add(PurePosixPath(f".agents/skills/{skill}/SKILL.md"))
    guarded.update(PurePosixPath(path) for path in REQUIRED_NATIVE_PATHS)
    if entries is not None:
        guarded.update(PurePosixPath(entry["path"]) for entry in entries)

    unsafe: set[str] = set()
    for relative in guarded:
        for path in iter_existing_components(project_root, relative):
            if path.is_symlink():
                unsafe.add(relative_path(project_root, path))
    if unsafe:
        raise BootstrapBlocked("unsafe_symlink", conflicts=unsafe)


def native_skill_paths(project_root: Path) -> list[Path]:
    skills_root = project_root / ".agents" / "skills"
    if not skills_root.is_dir():
        return []
    return sorted(path for path in skills_root.iterdir() if path.name.startswith("speckit-"))


def is_complete_native(project_root: Path) -> bool:
    if not all((project_root / path).is_file() for path in REQUIRED_NATIVE_PATHS):
        return False
    return all(
        os.access(project_root / path, os.X_OK) for path in EXECUTABLE_NATIVE_PATHS
    )


def metadata_declares_unsupported_integration(
    options: dict[str, Any], integration: dict[str, Any]
) -> bool:
    return (
        ("ai" in options and options["ai"] != "codex")
        or (
            "default_integration" in integration
            and integration["default_integration"] != "codex"
        )
    )


def has_explicit_unsupported_native_integration(project_root: Path) -> bool:
    options_path = project_root / ".specify" / "init-options.json"
    integration_path = project_root / ".specify" / "integration.json"
    if not options_path.is_file() or not integration_path.is_file():
        return False
    try:
        options = json.loads(options_path.read_text(encoding="utf-8"))
        integration = json.loads(integration_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    if not isinstance(options, dict) or not isinstance(integration, dict):
        return False
    return metadata_declares_unsupported_integration(options, integration)


def validate_native_integration(project_root: Path) -> None:
    try:
        options = json.loads(
            (project_root / ".specify" / "init-options.json").read_text(encoding="utf-8")
        )
        integration = json.loads(
            (project_root / ".specify" / "integration.json").read_text(encoding="utf-8")
        )
    except (OSError, json.JSONDecodeError) as exc:
        raise BootstrapBlocked(
            "partial_native", errors=[f"native_metadata_invalid:{type(exc).__name__}"]
        ) from exc
    if not isinstance(options, dict) or not isinstance(integration, dict):
        raise BootstrapBlocked(
            "partial_native", errors=["native_metadata_not_object"]
        )
    if metadata_declares_unsupported_integration(options, integration):
        raise BootstrapBlocked("unsupported_native_integration")
    if (
        options.get("ai") != "codex"
        or options.get("ai_skills") is not True
        or integration.get("default_integration") != "codex"
    ):
        raise BootstrapBlocked(
            "partial_native", errors=["native_metadata_incomplete"]
        )


def partial_native_details(project_root: Path) -> tuple[list[str], list[str]]:
    existing = sorted(
        path for path in REQUIRED_NATIVE_PATHS if (project_root / path).is_file()
    )
    missing = sorted(
        path for path in REQUIRED_NATIVE_PATHS if not (project_root / path).is_file()
    )
    non_executable = sorted(
        path
        for path in EXECUTABLE_NATIVE_PATHS
        if (project_root / path).is_file()
        and not os.access(project_root / path, os.X_OK)
    )
    errors = [f"missing_native_path:{path}" for path in missing]
    errors.extend(f"non_executable_native_path:{path}" for path in non_executable)
    return existing, sorted(errors)


def existing_native_markers(project_root: Path) -> list[str]:
    markers: list[str] = []
    if lexists(project_root / ".specify"):
        markers.append(".specify")
    markers.extend(relative_path(project_root, path) for path in native_skill_paths(project_root))
    return sorted(set(markers))


def classify_project(project_root: Path) -> str:
    assert_safe_destinations(project_root)
    legacy = (project_root / "specs" / "constitution.md").is_file()
    native_indicator = bool(existing_native_markers(project_root))

    if legacy and native_indicator:
        return "mixed"
    if legacy:
        return "legacy"
    if not native_indicator:
        agents = project_root / ".agents"
        skills = agents / "skills"
        if lexists(agents) and not agents.is_dir():
            raise BootstrapBlocked("target_conflict", conflicts=[".agents"])
        if lexists(skills) and not skills.is_dir():
            raise BootstrapBlocked("target_conflict", conflicts=[".agents/skills"])
        return "fresh"
    if has_explicit_unsupported_native_integration(project_root):
        raise BootstrapBlocked("unsupported_native_integration")
    if not is_complete_native(project_root):
        return "partial"
    validate_native_integration(project_root)
    return "native"


def list_preserved_paths(project_root: Path) -> list[str]:
    skills_root = project_root / ".agents" / "skills"
    if not skills_root.is_dir():
        return []
    return sorted(
        path.relative_to(project_root).as_posix()
        for path in skills_root.iterdir()
        if not path.name.startswith("speckit-")
    )


def result_template(
    project_root: Path | None,
    *,
    dry_run: bool,
    manifest: dict[str, Any] | None = None,
) -> dict[str, Any]:
    metadata = manifest or {}
    return {
        "schema_version": RESULT_SCHEMA_VERSION,
        "status": "blocked",
        "route": "blocked",
        "action": "none",
        "reason": "unknown_error",
        "project_state": "unknown",
        "project_root": str(project_root) if project_root is not None else "",
        "dry_run": dry_run,
        "changed": False,
        "speckit_version": SPEC_KIT_VERSION,
        "source_commit": SOURCE_COMMIT,
        "bundle_digest": EXPECTED_BUNDLE_DIGEST,
        "git_kind": git_kind(project_root) if project_root is not None else "unknown",
        "created_paths": [],
        "planned_paths": [],
        "preserved_paths": [],
        "conflicts": [],
        "warnings": [],
        "errors": [],
        "next_step": "resolve-blocker",
    }


def apply_state_result(
    result: dict[str, Any], state: str, project_root: Path
) -> int | None:
    result["project_state"] = state
    if state == "native":
        result.update(
            status="clean-skip",
            route="native",
            action="resume",
            reason="native_existing",
            next_step="resume-native-flow",
        )
        return 0
    if state == "legacy":
        result.update(
            status="clean-skip",
            route="legacy",
            action="use-legacy",
            reason="legacy_governance_existing",
            next_step="pm-workflow-modes",
        )
        return 0
    if state == "mixed":
        conflicts = existing_native_markers(project_root)
        conflicts.append("specs/constitution.md")
        result.update(reason="mixed_governance", conflicts=sorted(set(conflicts)))
        return 2
    if state == "partial":
        conflicts, errors = partial_native_details(project_root)
        result.update(
            reason="partial_native",
            conflicts=conflicts,
            errors=errors,
        )
        return 2
    return None


def remove_stale_lock(lock_path: Path) -> bool:
    descriptor: int | None = None
    try:
        flags = os.O_RDONLY
        if hasattr(os, "O_NOFOLLOW"):
            flags |= os.O_NOFOLLOW
        descriptor = os.open(lock_path, flags)
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode) or info.st_size > 32:
            return False
        raw_pid = os.read(descriptor, 32).decode("ascii").strip()
        pid = int(raw_pid)
        if pid <= 0:
            return False
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            pass
        except PermissionError:
            return False
        else:
            return False
        current = lock_path.lstat()
        if current.st_dev != info.st_dev or current.st_ino != info.st_ino:
            return False
        lock_path.unlink()
        return True
    except (OSError, UnicodeDecodeError, ValueError):
        return False
    finally:
        if descriptor is not None:
            os.close(descriptor)


def acquire_lock(project_root: Path) -> tuple[int, Path, list[str]]:
    lock_path = project_root / LOCK_NAME
    warnings: list[str] = []
    for attempt in range(2):
        try:
            descriptor = os.open(
                lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600
            )
            break
        except FileExistsError as exc:
            if attempt == 0 and remove_stale_lock(lock_path):
                warnings.append("recovered_stale_lock")
                continue
            raise BootstrapBlocked("bootstrap_locked", conflicts=[LOCK_NAME]) from exc
    try:
        os.write(descriptor, f"{os.getpid()}\n".encode())
    except Exception:
        os.close(descriptor)
        lock_path.unlink(missing_ok=True)
        raise
    return descriptor, lock_path, warnings


def release_lock(descriptor: int | None, lock_path: Path | None) -> list[str]:
    warnings: list[str] = []
    if descriptor is not None:
        try:
            os.close(descriptor)
        except Exception as exc:
            warnings.append(f"lock_close_failed:{type(exc).__name__}")
    if lock_path is not None:
        try:
            lock_path.unlink(missing_ok=True)
        except Exception as exc:
            warnings.append(f"lock_cleanup_failed:{type(exc).__name__}")
    return warnings


def cleanup_stage(stage_root: Path | None) -> list[str]:
    if stage_root is None:
        return []
    try:
        shutil.rmtree(stage_root)
    except Exception as exc:
        return [f"stage_cleanup_failed:{type(exc).__name__}"]
    return []


def copy_bundle_to_stage(stage_root: Path, entries: list[dict[str, Any]]) -> None:
    for entry in entries:
        relative = PurePosixPath(entry["path"])
        source = PROJECT_ASSETS.joinpath(*relative.parts)
        target = stage_root.joinpath(*relative.parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target, follow_symlinks=False)
        target.chmod(int(entry["install_mode"], 8))


def verify_tree(root: Path, entries: list[dict[str, Any]]) -> None:
    for entry in entries:
        path = root.joinpath(*PurePosixPath(entry["path"]).parts)
        if path.is_symlink() or not path.is_file():
            raise BootstrapBlocked(
                "write_failed", errors=[f"installed_asset_missing:{entry['path']}"]
            )
        if (
            stat.S_IMODE(path.stat().st_mode) != int(entry["install_mode"], 8)
            or path.stat().st_size != entry["size"]
            or sha256_file(path) != entry["sha256"]
        ):
            raise BootstrapBlocked(
                "write_failed", errors=[f"installed_asset_mismatch:{entry['path']}"]
            )


def rollback_install(
    project_root: Path,
    created: list[tuple[Path, int]],
    preserved_directory_times: list[tuple[Path, int, int]],
) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    conflicts: list[str] = []
    for path, expected_inode in reversed(created):
        relative = relative_path(project_root, path)
        if not lexists(path):
            continue
        try:
            info = path.lstat()
            if path.is_symlink() or info.st_ino != expected_inode:
                conflicts.append(relative)
                errors.append(f"rollback_ownership_changed:{relative}")
                continue
            if path.is_dir():
                shutil.rmtree(path)
            else:
                path.unlink()
        except OSError as exc:
            conflicts.append(relative)
            errors.append(f"rollback_remove_failed:{relative}:{type(exc).__name__}")
        if lexists(path):
            conflicts.append(relative)
            residual = f"rollback_residual:{relative}"
            if residual not in errors:
                errors.append(residual)
    for path, access_time_ns, modified_time_ns in reversed(preserved_directory_times):
        if path.is_dir() and not path.is_symlink():
            try:
                os.utime(
                    path,
                    ns=(access_time_ns, modified_time_ns),
                    follow_symlinks=False,
                )
            except OSError as exc:
                relative = relative_path(project_root, path)
                errors.append(f"rollback_timestamp_failed:{relative}:{type(exc).__name__}")
    return errors, sorted(set(conflicts))


def raise_if_rollback_failed(
    project_root: Path,
    created: list[tuple[Path, int]],
    preserved_directory_times: list[tuple[Path, int, int]],
    original: BaseException,
) -> None:
    errors, conflicts = rollback_install(
        project_root, created, preserved_directory_times
    )
    if errors:
        original_reason = (
            original.reason
            if isinstance(original, BootstrapBlocked)
            else type(original).__name__
        )
        raise BootstrapBlocked(
            "rollback_failed",
            conflicts=conflicts,
            errors=[f"original_failure:{original_reason}", *errors],
            changed=True,
            project_state="partial",
        ) from original


def exclusive_move_directory(
    project_root: Path,
    source: Path,
    target: Path,
    created: list[tuple[Path, int]],
) -> None:
    relative = relative_path(project_root, target)
    try:
        target.mkdir(mode=stat.S_IMODE(source.stat().st_mode))
    except FileExistsError as exc:
        reason = "unsafe_symlink" if target.is_symlink() else "target_conflict"
        raise BootstrapBlocked(reason, conflicts=[relative]) from exc
    except OSError as exc:
        raise BootstrapBlocked(
            "write_failed", errors=[f"destination_reservation_failed:{relative}:{type(exc).__name__}"]
        ) from exc

    reservation_inode = target.lstat().st_ino
    try:
        source.rename(target)
    except Exception as exc:
        cleanup_errors: list[str] = []
        try:
            info = target.lstat()
            if target.is_symlink() or info.st_ino != reservation_inode:
                cleanup_errors.append(f"reservation_ownership_changed:{relative}")
            else:
                target.rmdir()
        except OSError as cleanup_exc:
            cleanup_errors.append(
                f"reservation_cleanup_failed:{relative}:{type(cleanup_exc).__name__}"
            )
        if cleanup_errors or lexists(target):
            raise BootstrapBlocked(
                "rollback_failed",
                conflicts=[relative],
                errors=cleanup_errors or [f"reservation_residual:{relative}"],
                changed=True,
                project_state="partial",
            ) from exc
        raise
    created.append((target, target.lstat().st_ino))


def install_stage(
    project_root: Path, stage_root: Path
) -> tuple[list[tuple[Path, int]], list[tuple[Path, int, int]]]:
    created: list[tuple[Path, int]] = []
    preserved_directory_times: list[tuple[Path, int, int]] = []
    try:
        staged_specify = stage_root / ".specify"
        target_specify = project_root / ".specify"
        exclusive_move_directory(
            project_root, staged_specify, target_specify, created
        )

        staged_agents = stage_root / ".agents"
        target_agents = project_root / ".agents"
        if not lexists(target_agents):
            exclusive_move_directory(
                project_root, staged_agents, target_agents, created
            )
        else:
            if target_agents.is_symlink():
                raise BootstrapBlocked("unsafe_symlink", conflicts=[".agents"])
            if not target_agents.is_dir():
                raise BootstrapBlocked("target_conflict", conflicts=[".agents"])
            target_skills = target_agents / "skills"
            if not lexists(target_skills):
                info = target_agents.stat()
                preserved_directory_times.append(
                    (target_agents, info.st_atime_ns, info.st_mtime_ns)
                )
                exclusive_move_directory(
                    project_root,
                    staged_agents / "skills",
                    target_skills,
                    created,
                )
            elif target_skills.is_symlink():
                raise BootstrapBlocked("unsafe_symlink", conflicts=[".agents/skills"])
            elif not target_skills.is_dir():
                raise BootstrapBlocked("target_conflict", conflicts=[".agents/skills"])
            else:
                info = target_skills.stat()
                preserved_directory_times.append(
                    (target_skills, info.st_atime_ns, info.st_mtime_ns)
                )
                for skill_dir in sorted((staged_agents / "skills").iterdir()):
                    target = target_skills / skill_dir.name
                    exclusive_move_directory(
                        project_root, skill_dir, target, created
                    )
        return created, preserved_directory_times
    except Exception as exc:
        raise_if_rollback_failed(
            project_root, created, preserved_directory_times, exc
        )
        raise


def bootstrap(project_root: Path, *, dry_run: bool) -> tuple[dict[str, Any], int]:
    metadata = load_manifest_metadata()
    result = result_template(project_root, dry_run=dry_run, manifest=metadata)
    result["preserved_paths"] = list_preserved_paths(project_root)

    state = classify_project(project_root)
    terminal = apply_state_result(result, state, project_root)
    if terminal is not None:
        return result, terminal

    manifest, entries = validate_bundle()
    result["bundle_digest"] = manifest["bundle_digest"]
    assert_safe_destinations(project_root, entries)
    planned_paths = [entry["path"] for entry in entries]
    result.update(
        project_state="fresh",
        route="native",
        action="bootstrap",
        reason="fresh_project",
        planned_paths=planned_paths,
        next_step="speckit-constitution",
    )
    if dry_run:
        result["status"] = "done"
        return result, 0

    lock_descriptor: int | None = None
    lock_path: Path | None = None
    stage_root: Path | None = None
    created_targets: list[tuple[Path, int]] = []
    preserved_directory_times: list[tuple[Path, int, int]] = []
    pending_error: BootstrapBlocked | None = None
    try:
        lock_descriptor, lock_path, lock_warnings = acquire_lock(project_root)
        result["warnings"].extend(lock_warnings)
        assert_safe_destinations(project_root, entries)
        current_state = classify_project(project_root)
        terminal = apply_state_result(result, current_state, project_root)
        if terminal is not None:
            return result, terminal

        stage_root = Path(tempfile.mkdtemp(prefix=STAGE_PREFIX, dir=project_root))
        copy_bundle_to_stage(stage_root, entries)
        verify_tree(stage_root, entries)
        created_targets, preserved_directory_times = install_stage(
            project_root, stage_root
        )
        verify_tree(project_root, entries)

        result.update(
            status="done",
            changed=True,
            created_paths=planned_paths,
            next_step="speckit-constitution",
        )
        return result, 0
    except BootstrapBlocked as exc:
        try:
            raise_if_rollback_failed(
                project_root, created_targets, preserved_directory_times, exc
            )
        except BootstrapBlocked as rollback_exc:
            pending_error = rollback_exc
            raise
        pending_error = exc
        raise
    except Exception as exc:
        try:
            raise_if_rollback_failed(
                project_root, created_targets, preserved_directory_times, exc
            )
        except BootstrapBlocked as rollback_exc:
            pending_error = rollback_exc
            raise
        pending_error = BootstrapBlocked(
            "write_failed", errors=[f"bootstrap_write_failed:{type(exc).__name__}"]
        )
        raise pending_error from exc
    finally:
        cleanup_warnings = cleanup_stage(stage_root)
        cleanup_warnings.extend(release_lock(lock_descriptor, lock_path))

        residuals: list[str] = []
        if stage_root is not None and lexists(stage_root):
            residuals.append(relative_path(project_root, stage_root))
        if lock_path is not None and lexists(lock_path):
            residuals.append(relative_path(project_root, lock_path))

        if pending_error is None:
            result["warnings"].extend(cleanup_warnings)
            result["conflicts"] = sorted(set(result["conflicts"] + residuals))
        else:
            pending_error.warnings.extend(cleanup_warnings)
            pending_error.conflicts = sorted(
                set(pending_error.conflicts + residuals)
            )
            if residuals:
                pending_error.changed = True
                pending_error.project_state = "partial"


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = JsonArgumentParser(
        description="Bootstrap pinned native GitHub Spec Kit assets without network access."
    )
    parser.add_argument("project_root")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args(argv)


def emit(result: dict[str, Any]) -> None:
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, separators=(",", ":")))


def main(argv: list[str] | None = None) -> int:
    raw_args = list(sys.argv[1:] if argv is None else argv)
    dry_run = "--dry-run" in raw_args
    metadata = load_manifest_metadata()
    project_root: Path | None = None
    try:
        args = parse_args(raw_args)
        dry_run = args.dry_run
        project_root = resolve_project_root(args.project_root)
        result, exit_code = bootstrap(project_root, dry_run=dry_run)
    except (BootstrapBlocked, ValueError) as exc:
        result = result_template(project_root, dry_run=dry_run, manifest=metadata)
        if isinstance(exc, BootstrapBlocked):
            result["reason"] = exc.reason
            result["conflicts"] = exc.conflicts
            result["warnings"] = exc.warnings
            result["errors"] = exc.errors
            result["changed"] = exc.changed
            if exc.project_state is not None:
                result["project_state"] = exc.project_state
            elif exc.reason == "unsupported_native_integration":
                result["project_state"] = "unsupported"
            elif exc.reason in {"partial_native", "target_conflict"}:
                result["project_state"] = "partial"
            elif exc.reason == "mixed_governance":
                result["project_state"] = "mixed"
        else:
            result["reason"] = "invalid_arguments"
            result["errors"] = [str(exc)]
        exit_code = 2
    except Exception as exc:
        result = result_template(project_root, dry_run=dry_run, manifest=metadata)
        result["reason"] = "unexpected_error"
        result["errors"] = [f"unexpected:{type(exc).__name__}"]
        exit_code = 2
    emit(result)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
