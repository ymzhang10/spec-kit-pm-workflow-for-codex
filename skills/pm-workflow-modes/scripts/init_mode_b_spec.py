#!/usr/bin/env python3
"""Safely scaffold governed Mode B specification files."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_ROOT = SKILL_ROOT / "assets" / "mode-b-spec"
FEATURE_FILES = (
    "spec.md",
    "clarifications.md",
    "plan.md",
    "tasks.md",
    "analysis.md",
)
FEATURE_SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")


class _JsonArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise ValueError(message)


def validate_feature_slug(value: str) -> str:
    """Return a safe lower-kebab-case feature slug or raise ``ValueError``."""

    if not isinstance(value, str) or FEATURE_SLUG.fullmatch(value) is None:
        raise ValueError("feature must be a lowercase kebab-case slug")
    return value


def _render_template(template_path: Path, feature: str, work_type: str) -> str:
    template = template_path.read_text(encoding="utf-8")
    return template.replace("{{FEATURE}}", feature).replace("{{WORK_TYPE}}", work_type)


def _target(
    project_root: Path,
    relative_path: Path,
    template_name: str,
    feature: str,
    work_type: str,
    group: str,
) -> dict[str, object]:
    target_path = project_root / relative_path
    resolved_target = target_path.resolve()
    try:
        resolved_target.relative_to(project_root)
    except ValueError as error:
        raise ValueError(
            f"target escapes project root: {relative_path.as_posix()}"
        ) from error

    template_path = TEMPLATE_ROOT / template_name
    if not template_path.is_file():
        raise ValueError(f"missing template: {template_name}")
    return {
        "group": group,
        "path": target_path,
        "relative_path": relative_path.as_posix(),
        "content": _render_template(template_path, feature, work_type),
    }


def build_plan(project_root: Path, feature: str, work_type: str) -> dict[str, object]:
    """Build a write plan without creating directories or files."""

    feature = validate_feature_slug(feature)
    if not isinstance(work_type, str) or not work_type.strip():
        raise ValueError("work type must be a non-empty string")

    resolved_root = project_root.expanduser().resolve()
    if not resolved_root.is_dir():
        raise ValueError("project root must be an existing directory")

    targets = [
        _target(
            resolved_root,
            Path("specs") / "constitution.md",
            "constitution.md",
            feature,
            work_type,
            "constitution",
        )
    ]
    targets.extend(
        _target(
            resolved_root,
            Path("specs") / feature / file_name,
            file_name,
            feature,
            work_type,
            "feature",
        )
        for file_name in FEATURE_FILES
    )
    return {
        "project_root": resolved_root,
        "feature": feature,
        "work_type": work_type,
        "targets": targets,
    }


def _is_occupied(path: Path) -> bool:
    return path.exists() or path.is_symlink()


def _invalid_parent(target: Path, project_root: Path) -> Path | None:
    parent = target.parent
    while parent != project_root:
        if _is_occupied(parent) and not parent.is_dir():
            return parent
        parent = parent.parent
    return None


def _preflight(plan: dict[str, object]) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    project_root = plan["project_root"]
    targets = plan["targets"]
    if not isinstance(project_root, Path) or not isinstance(targets, list):
        raise ValueError("invalid scaffold plan")

    existing: list[dict[str, object]] = []
    missing: list[dict[str, object]] = []
    for target in targets:
        if not isinstance(target, dict) or not isinstance(target.get("path"), Path):
            raise ValueError("invalid scaffold target")
        target_path = target["path"]
        resolved_target = target_path.resolve()
        try:
            resolved_target.relative_to(project_root)
        except ValueError as error:
            raise ValueError(
                f"target escapes project root: {target['relative_path']}"
            ) from error

        invalid_parent = _invalid_parent(target_path, project_root)
        if invalid_parent is not None:
            raise ValueError(f"target parent is not a directory: {invalid_parent}")
        if _is_occupied(target_path):
            if not target_path.is_file():
                raise ValueError(
                    f"target exists but is not a file: {target['relative_path']}"
                )
            existing.append(target)
        else:
            missing.append(target)

    feature_targets = [target for target in targets if target["group"] == "feature"]
    existing_feature_count = sum(target in existing for target in feature_targets)
    if 0 < existing_feature_count < len(feature_targets):
        raise ValueError("partial pre-existing feature scaffold")
    return existing, missing


def _result(
    *,
    outcome: str,
    feature: str,
    dry_run: bool,
    written: list[str] | None = None,
    preserved: list[str] | None = None,
    error: str | None = None,
) -> dict[str, object]:
    result: dict[str, object] = {
        "outcome": outcome,
        "feature": feature,
        "dry_run": dry_run,
        "written": written or [],
        "preserved": preserved or [],
    }
    if error is not None:
        result["error"] = error
    return result


def apply_plan(plan: dict[str, object], dry_run: bool) -> dict[str, object]:
    """Preflight and apply a plan without overwriting any existing target."""

    feature = str(plan.get("feature", ""))
    try:
        existing, missing = _preflight(plan)
    except (OSError, TypeError, ValueError) as error:
        preserved = [
            str(target["relative_path"])
            for target in plan.get("targets", [])
            if isinstance(target, dict)
            and isinstance(target.get("path"), Path)
            and _is_occupied(target["path"])
            and target["path"].is_file()
        ]
        return _result(
            outcome="blocked",
            feature=feature,
            dry_run=dry_run,
            preserved=preserved,
            error=str(error),
        )

    preserved = [str(target["relative_path"]) for target in existing]
    if not missing:
        return _result(
            outcome="clean-skip",
            feature=feature,
            dry_run=dry_run,
            preserved=preserved,
        )
    if dry_run:
        return _result(
            outcome="done",
            feature=feature,
            dry_run=True,
            preserved=preserved,
        )

    written: list[str] = []
    try:
        for target in missing:
            target_path = target["path"]
            if not isinstance(target_path, Path):
                raise ValueError("invalid scaffold target path")
            target_path.parent.mkdir(parents=True, exist_ok=True)
            with target_path.open("x", encoding="utf-8", newline="\n") as handle:
                handle.write(str(target["content"]))
            written.append(str(target["relative_path"]))
    except (OSError, TypeError, ValueError) as error:
        return _result(
            outcome="blocked",
            feature=feature,
            dry_run=False,
            written=written,
            preserved=preserved,
            error=str(error),
        )
    return _result(
        outcome="done",
        feature=feature,
        dry_run=False,
        written=written,
        preserved=preserved,
    )


def _parser() -> _JsonArgumentParser:
    parser = _JsonArgumentParser(add_help=False)
    parser.add_argument("--project-root", default=".")
    parser.add_argument("--feature")
    parser.add_argument("--work-type", default="software")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--help", action="store_true")
    return parser


def _feature_hint(arguments: list[str]) -> str:
    prefix = "--feature="
    for argument in arguments:
        if argument.startswith(prefix):
            return argument[len(prefix) :]
    try:
        feature_index = arguments.index("--feature") + 1
        return arguments[feature_index]
    except (IndexError, ValueError):
        return ""


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    feature_hint = _feature_hint(arguments)
    dry_run_hint = "--dry-run" in arguments
    try:
        options = _parser().parse_args(arguments)
        if options.help:
            result = _result(
                outcome="clean-skip",
                feature=feature_hint,
                dry_run=dry_run_hint,
            )
            result["usage"] = (
                "init_mode_b_spec.py --feature SLUG [--project-root PATH] "
                "[--work-type TYPE] [--dry-run]"
            )
        elif options.feature is None:
            raise ValueError("--feature is required")
        else:
            plan = build_plan(
                Path(options.project_root), options.feature, options.work_type
            )
            result = apply_plan(plan, options.dry_run)
    except Exception as error:
        result = _result(
            outcome="blocked",
            feature=feature_hint,
            dry_run=dry_run_hint,
            error=str(error),
        )

    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 2 if result["outcome"] == "blocked" else 0


if __name__ == "__main__":
    raise SystemExit(main())
