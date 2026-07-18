#!/usr/bin/env python3
"""Validate deterministic structure and traceability for governed Mode B specs."""

from __future__ import annotations

import argparse
import errno
import json
import os
import re
import sys
import tempfile
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path


FEATURE_SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
WORK_TYPE_RE = re.compile(r"^- Change type:\s*(\S(?:.*\S)?)\s*$")
USER_STORY_RE = re.compile(r"^###\s+(US-\d{3})\b.*$")
REQUIREMENT_RE = re.compile(r"^-\s+(FR-\d{3})\s+\[(US-\d{3})\]\s+.+$")
CRITERION_RE = re.compile(r"^-\s+(SC-\d{3})\s+\[(US-\d{3})\]\s+.+$")
CLARIFICATION_RE = re.compile(
    r"^-\s+(Q-\d{3})\s+\[(OPEN|RESOLVED|DEFERRED)\]\s+.+$"
)
TASK_RE = re.compile(
    r"^-\s+\[[ xX]\]\s+"
    r"(?P<task>T\d{3})\s+"
    r"(?P<tags>(?:\[(?:US|FR|SC)-\d{3}\]\s+)+)"
    r"\[(?P<kind>IMPLEMENT|TEST|VERIFY)\]\s+"
    r"`(?P<evidence>[^`]*)`\s*$"
)
TAG_RE = re.compile(r"\[((?:US|FR|SC)-\d{3})\]")
CONSTITUTION_HEADING_RE = re.compile(r"^##\s+Constitution Check\s*$")
SECTION_HEADING_RE = re.compile(r"^#{1,2}\s+.+$")
CHECKLIST_RE = re.compile(r"^-\s+\[([ xX])\]\s+(\S+).*$")
SUPPORTED_WORK_TYPES = {"software", "prototype", "process", "document"}
REQUIRED_FEATURE_FILES = (
    "spec.md",
    "clarifications.md",
    "plan.md",
    "tasks.md",
    "analysis.md",
)


class _JsonArgumentParser(argparse.ArgumentParser):
    def error(self, _message: str) -> None:
        raise ValueError("invalid command-line arguments")


@dataclass(frozen=True)
class TaskRecord:
    identifier: str
    references: tuple[str, ...]
    kind: str
    evidence: str


@dataclass(frozen=True)
class ValidationResult:
    outcome: str
    gate: str
    feature: str
    work_type: str | None
    checks: tuple[str, ...]
    errors: tuple[str, ...]
    warnings: tuple[str, ...]

    def payload(self) -> dict[str, object]:
        return asdict(self)


def _safe_feature_root(project_root: Path, feature: str) -> tuple[Path, Path]:
    if FEATURE_SLUG.fullmatch(feature) is None:
        raise ValueError("feature must be a lowercase kebab-case slug")
    resolved_root = project_root.expanduser().resolve()
    if not resolved_root.is_dir():
        raise ValueError("project root must be an existing directory")
    feature_root = (resolved_root / "specs" / feature).resolve()
    try:
        feature_root.relative_to(resolved_root)
    except ValueError as error:
        raise ValueError("feature path escapes project root") from error
    return resolved_root, feature_root


def _read_required_files(
    project_root: Path, feature_root: Path
) -> tuple[dict[str, str], list[str]]:
    paths = {
        "constitution.md": project_root / "specs" / "constitution.md",
        **{name: feature_root / name for name in REQUIRED_FEATURE_FILES},
    }
    texts: dict[str, str] = {}
    errors: list[str] = []
    for name, path in paths.items():
        relative = path.relative_to(project_root).as_posix()
        if not path.is_file():
            errors.append(f"missing required file: {relative}")
            continue
        try:
            resolved_path = path.resolve(strict=True)
            try:
                resolved_path.relative_to(project_root)
            except ValueError:
                errors.append(f"required file escapes project root: {relative}")
                continue
            texts[name] = path.read_text(encoding="utf-8")
        except OSError as error:
            errors.append(
                f"cannot read required file {relative}: "
                f"{_public_error_message(error)}"
            )
    return texts, errors


def _duplicates(identifiers: list[str], label: str) -> list[str]:
    return [
        f"duplicate {label} ID: {identifier}"
        for identifier, count in sorted(Counter(identifiers).items())
        if count > 1
    ]


def _parse_spec(
    text: str,
) -> tuple[
    str | None,
    list[str],
    list[tuple[str, str]],
    list[tuple[str, str]],
    list[str],
]:
    work_types: list[str] = []
    stories: list[str] = []
    requirements: list[tuple[str, str]] = []
    criteria: list[tuple[str, str]] = []
    errors: list[str] = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        if match := WORK_TYPE_RE.fullmatch(line):
            work_types.append(match.group(1).strip().lower())
        elif re.match(r"^-\s+Change type:", line):
            errors.append(f"malformed Change type row at spec.md:{line_number}")
        elif match := USER_STORY_RE.fullmatch(line):
            stories.append(match.group(1))
        elif re.match(r"^###\s+US-", line):
            errors.append(f"malformed US row at spec.md:{line_number}")
        elif match := REQUIREMENT_RE.fullmatch(line):
            requirements.append((match.group(1), match.group(2)))
        elif re.match(r"^-\s+FR-", line):
            errors.append(f"malformed FR row at spec.md:{line_number}")
        elif match := CRITERION_RE.fullmatch(line):
            criteria.append((match.group(1), match.group(2)))
        elif re.match(r"^-\s+SC-", line):
            errors.append(f"malformed SC row at spec.md:{line_number}")
    if len(work_types) > 1:
        errors.append("duplicate Change type declaration")
    work_type = work_types[0] if work_types else None
    return work_type, stories, requirements, criteria, errors


def _parse_clarifications(
    text: str,
) -> tuple[list[tuple[str, str]], list[str]]:
    clarifications: list[tuple[str, str]] = []
    errors: list[str] = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        if match := CLARIFICATION_RE.fullmatch(line):
            clarifications.append((match.group(1), match.group(2)))
        elif re.match(r"^-\s+Q-", line):
            errors.append(f"malformed Q row at clarifications.md:{line_number}")
    return clarifications, errors


def _parse_constitution_check(text: str) -> tuple[list[tuple[str, str]], list[str]]:
    items: list[tuple[str, str]] = []
    errors: list[str] = []
    section_count = 0
    in_section = False
    for line_number, line in enumerate(text.splitlines(), start=1):
        if CONSTITUTION_HEADING_RE.fullmatch(line):
            section_count += 1
            in_section = True
            continue
        if in_section and SECTION_HEADING_RE.fullmatch(line):
            in_section = False
        if not in_section:
            continue
        if match := CHECKLIST_RE.fullmatch(line):
            items.append((match.group(1), match.group(2)))
        elif re.match(r"^-\s+\[", line):
            errors.append(
                f"malformed Constitution Check item at plan.md:{line_number}"
            )
    if section_count == 0:
        errors.append("plan.md is missing Constitution Check section")
    elif section_count > 1:
        errors.append("plan.md has duplicate Constitution Check sections")
    if section_count and not items:
        errors.append("Constitution Check has no checklist items")
    for mark, identifier in items:
        if mark == " ":
            errors.append(f"unchecked Constitution Check: {identifier}")
    return items, errors


def _parse_tasks(text: str) -> tuple[list[TaskRecord], list[str]]:
    tasks: list[TaskRecord] = []
    errors: list[str] = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        if not re.match(r"^-\s+\[[ xX]\]\s+T\d{3}\b", line):
            continue
        match = TASK_RE.fullmatch(line)
        if match is None:
            errors.append(f"malformed task row at tasks.md:{line_number}")
            continue
        tasks.append(
            TaskRecord(
                identifier=match.group("task"),
                references=tuple(TAG_RE.findall(match.group("tags"))),
                kind=match.group("kind"),
                evidence=match.group("evidence").strip(),
            )
        )
    return tasks, errors


def _has_task(tasks: list[TaskRecord], identifier: str, kinds: set[str] | None = None) -> bool:
    return any(
        identifier in task.references and (kinds is None or task.kind in kinds)
        for task in tasks
    )


def validate(project_root: Path, feature: str, gate: str) -> ValidationResult:
    """Validate deterministic artifact structure for one feature."""

    if gate not in {"draft", "plan", "implement"}:
        raise ValueError("gate must be draft, plan, or implement")
    resolved_root, feature_root = _safe_feature_root(project_root, feature)
    texts, errors = _read_required_files(resolved_root, feature_root)
    checks = ["required-files"]

    spec_text = texts.get("spec.md", "")
    work_type, stories, requirements, criteria, spec_parse_errors = _parse_spec(
        spec_text
    )
    clarifications, clarification_parse_errors = _parse_clarifications(
        texts.get("clarifications.md", "")
    )
    tasks, task_parse_errors = _parse_tasks(texts.get("tasks.md", ""))
    errors.extend(spec_parse_errors)
    errors.extend(clarification_parse_errors)
    errors.extend(task_parse_errors)

    if spec_text and work_type is None:
        errors.append("spec.md is missing Change type")
    elif work_type is not None and work_type not in SUPPORTED_WORK_TYPES:
        errors.append("unsupported work type")

    if "spec.md" in texts:
        if not stories:
            errors.append("spec.md declares no user stories")
        if not requirements:
            errors.append("spec.md declares no functional requirements")
        if not criteria:
            errors.append("spec.md declares no success criteria")

    for name, text in texts.items():
        if "{{" in text or "}}" in text:
            errors.append(f"unresolved template marker in {name}")

    requirement_ids = [identifier for identifier, _ in requirements]
    criterion_ids = [identifier for identifier, _ in criteria]
    story_ids = stories
    clarification_ids = [identifier for identifier, _ in clarifications]
    task_ids = [task.identifier for task in tasks]
    errors.extend(_duplicates(story_ids, "US"))
    errors.extend(_duplicates(requirement_ids, "FR"))
    errors.extend(_duplicates(criterion_ids, "SC"))
    errors.extend(_duplicates(clarification_ids, "Q"))
    errors.extend(_duplicates(task_ids, "task"))
    checks.append("identifier-uniqueness")

    declared_stories = set(story_ids)
    declared_requirements = set(requirement_ids)
    declared_criteria = set(criterion_ids)
    requirement_owners: dict[str, str] = {}
    criterion_owners: dict[str, str] = {}
    for identifier, story in requirements:
        requirement_owners.setdefault(identifier, story)
        if story not in declared_stories:
            errors.append(f"{identifier} references unknown {story}")
    for identifier, story in criteria:
        criterion_owners.setdefault(identifier, story)
        if story not in declared_stories:
            errors.append(f"{identifier} references unknown {story}")
    for task in tasks:
        task_stories = [
            reference
            for reference in task.references
            if reference.startswith("US-")
        ]
        if len(task_stories) != 1:
            errors.append(f"{task.identifier} must reference exactly one US")
        for reference in task.references:
            if reference.startswith("US-") and reference not in declared_stories:
                errors.append(f"{task.identifier} references unknown {reference}")
            elif reference.startswith("FR-") and reference not in declared_requirements:
                errors.append(f"{task.identifier} references unknown {reference}")
            elif reference.startswith("SC-") and reference not in declared_criteria:
                errors.append(f"{task.identifier} references unknown {reference}")
        if len(task_stories) == 1:
            task_story = task_stories[0]
            for reference in task.references:
                if reference in requirement_owners:
                    owner = requirement_owners[reference]
                    if owner != task_story:
                        errors.append(
                            f"{task.identifier} maps {reference} to {task_story} "
                            f"but {reference} belongs to {owner}"
                        )
                elif reference in criterion_owners:
                    owner = criterion_owners[reference]
                    if owner != task_story:
                        errors.append(
                            f"{task.identifier} maps {reference} to {task_story} "
                            f"but {reference} belongs to {owner}"
                        )
    checks.append("reference-integrity")

    if gate in {"plan", "implement"}:
        for identifier in requirement_ids:
            if not _has_task(tasks, identifier):
                errors.append(f"{identifier} has no task mapping")
        checks.append("requirement-task-coverage")

        _, constitution_errors = _parse_constitution_check(
            texts.get("plan.md", "")
        )
        errors.extend(constitution_errors)
        checks.append("constitution-check")

        for task in tasks:
            if not task.evidence:
                errors.append(
                    f"{task.identifier} has empty {task.kind} evidence reference"
                )
        checks.append("task-evidence-references")

    if gate == "implement":
        for identifier, status in clarifications:
            if status == "OPEN":
                errors.append(f"open clarification: {identifier}")
        checks.append("clarification-readiness")

        if work_type in {"software", "prototype"}:
            for identifier in requirement_ids:
                if not _has_task(tasks, identifier, {"TEST"}):
                    errors.append(
                        f"{identifier} requires a TEST task for {work_type}"
                    )
        elif work_type in {"process", "document"}:
            for identifier in requirement_ids:
                if not _has_task(tasks, identifier, {"VERIFY"}):
                    errors.append(
                        f"{identifier} requires a VERIFY task for {work_type}"
                    )

        for identifier in criterion_ids:
            if not _has_task(tasks, identifier, {"TEST", "VERIFY"}):
                errors.append(
                    f"{identifier} has no TEST or VERIFY evidence mapping"
                )
        checks.append("implementation-evidence-coverage")

    warnings = (
        "semantic consistency requires Agent review; structural validation is not completion proof",
    )
    return ValidationResult(
        outcome="blocked" if errors else "done",
        gate=gate,
        feature=feature,
        work_type=work_type,
        checks=tuple(checks),
        errors=tuple(errors),
        warnings=warnings,
    )


def write_analysis(path: Path, result: ValidationResult) -> None:
    """Atomically write a human-readable structural analysis report."""

    path.parent.mkdir(parents=True, exist_ok=True)
    error_lines = "\n".join(f"- {error}" for error in result.errors) or "- None"
    warning_lines = "\n".join(f"- {warning}" for warning in result.warnings)
    content = (
        "# Structural Coverage Analysis\n\n"
        f"- Feature: {result.feature}\n"
        f"- Gate: {result.gate}\n"
        f"- Work type: {result.work_type or 'unknown'}\n"
        f"- Outcome: {result.outcome}\n\n"
        "## Deterministic Errors\n\n"
        f"{error_lines}\n\n"
        "## Limits and Warnings\n\n"
        f"{warning_lines}\n"
    )
    temporary_name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            temporary_name = handle.name
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_name, path)
        temporary_name = None
    finally:
        if temporary_name is not None:
            Path(temporary_name).unlink(missing_ok=True)


def _parser() -> _JsonArgumentParser:
    parser = _JsonArgumentParser(add_help=False)
    parser.add_argument("--project-root", default=".")
    parser.add_argument("--feature")
    parser.add_argument("--gate", default="draft")
    parser.add_argument("--write-analysis", action="store_true")
    parser.add_argument("--help", action="store_true")
    return parser


def _option_hint(arguments: list[str], name: str) -> str:
    prefix = f"{name}="
    for index, argument in enumerate(arguments):
        if argument.startswith(prefix):
            return argument[len(prefix) :]
        if argument == name and index + 1 < len(arguments):
            return arguments[index + 1]
    return ""


def _safe_feature_hint(arguments: list[str]) -> str:
    feature = _option_hint(arguments, "--feature")
    if not feature:
        return ""
    return feature if FEATURE_SLUG.fullmatch(feature) else "<invalid>"


def _safe_gate_hint(arguments: list[str]) -> str:
    gate = _option_hint(arguments, "--gate") or "draft"
    return gate if gate in {"draft", "plan", "implement"} else "draft"


def _public_error_message(error: Exception) -> str:
    if isinstance(error, OSError):
        code = errno.errorcode.get(error.errno or 0, "UNKNOWN")
        return f"filesystem error ({code})"
    if isinstance(error, ValueError):
        return str(error)
    return "unexpected validation error"


def _blocked_result(feature: str, gate: str, error: Exception) -> ValidationResult:
    return ValidationResult(
        outcome="blocked",
        gate=gate or "draft",
        feature=feature,
        work_type=None,
        checks=(),
        errors=(_public_error_message(error),),
        warnings=(
            "semantic consistency requires Agent review; structural validation is not completion proof",
        ),
    )


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    feature_hint = _safe_feature_hint(arguments)
    gate_hint = _safe_gate_hint(arguments)
    try:
        options = _parser().parse_args(arguments)
        if options.help:
            result = _blocked_result(feature_hint, gate_hint, ValueError("help requested"))
        elif options.feature is None:
            raise ValueError("--feature is required")
        else:
            result = validate(Path(options.project_root), options.feature, options.gate)
            if options.write_analysis:
                _, feature_root = _safe_feature_root(
                    Path(options.project_root), options.feature
                )
                write_analysis(feature_root / "analysis.md", result)
    except Exception as error:
        result = _blocked_result(feature_hint, gate_hint, error)

    print(json.dumps(result.payload(), ensure_ascii=False, sort_keys=True))
    return 0 if result.outcome == "done" else 2


if __name__ == "__main__":
    raise SystemExit(main())
