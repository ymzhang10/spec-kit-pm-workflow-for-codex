#!/usr/bin/env python3
"""Build deterministic, answer-free stdin for one isolated acceptance case."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import re
import stat
import unicodedata


CASE_SLUGS = {
    "Major fresh Mode B": "major-fresh-mode-b",
    "Small Mode B": "small-mode-b",
    "Mode A": "mode-a",
    "Mode C": "mode-c",
    "Native resume": "native-resume",
    "Legacy continuation": "legacy-continuation",
    "Partial block": "partial-block",
    "Mixed block": "mixed-block",
    "Unsupported integration block": "unsupported-integration-block",
}

ACCEPTANCE_NEUTRAL_WRAPPER_V1 = """Handle the quoted user request normally under the applicable instructions.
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
"""

_ANSWER_PATTERNS = (
    re.compile(r"spec[ -]kit"),
    re.compile(r"pm-workflow-modes"),
    re.compile(r"spec-kit-router"),
    re.compile(r"\.specify"),
    re.compile(r"\bmode\s+(?:a|b|c)\b"),
    re.compile(
        r"\b(?:done|clean-skip|native|bootstrap|resume|legacy|use-legacy|"
        r"blocked|partial|mixed|unsupported|not-invoked|fresh_project|"
        r"native_existing|legacy_governance_existing|partial_native|"
        r"mixed_governance|unsupported_native_integration)\b"
    ),
)


def _regular_file_bytes(path: Path) -> bytes:
    path = Path(path)
    if not path.is_absolute():
        path = Path.cwd() / path
    if path != Path(os.path.abspath(path)):
        raise ValueError("prompt_source_not_regular")
    try:
        parent_fd = os.open(path.anchor, os.O_RDONLY | os.O_DIRECTORY)
    except OSError as exc:
        raise ValueError("prompt_source_unavailable") from exc
    try:
        for part in path.parts[1:-1]:
            next_fd = os.open(
                part,
                os.O_RDONLY | os.O_DIRECTORY | getattr(os, "O_NOFOLLOW", 0),
                dir_fd=parent_fd,
            )
            os.close(parent_fd)
            parent_fd = next_fd
        descriptor = os.open(
            path.parts[-1],
            os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0),
            dir_fd=parent_fd,
        )
        try:
            metadata = os.fstat(descriptor)
            if not stat.S_ISREG(metadata.st_mode) or metadata.st_size > 1024 * 1024:
                raise ValueError("prompt_source_not_regular")
            chunks: list[bytes] = []
            total = 0
            while total <= 1024 * 1024:
                chunk = os.read(descriptor, min(65536, 1024 * 1024 + 1 - total))
                if not chunk:
                    break
                chunks.append(chunk)
                total += len(chunk)
            payload = b"".join(chunks)
            if len(payload) != metadata.st_size or len(payload) > 1024 * 1024:
                raise ValueError("prompt_source_not_regular")
            return payload
        finally:
            os.close(descriptor)
    except ValueError:
        raise
    except OSError as exc:
        raise ValueError("prompt_source_not_regular") from exc
    finally:
        os.close(parent_fd)


def build_case_input(case: str, prompts_path: Path) -> bytes:
    """Return one natural prompt plus the immutable neutral wrapper."""

    try:
        slug = CASE_SLUGS[case]
    except KeyError as exc:
        raise ValueError("unknown_case") from exc
    raw = _regular_file_bytes(Path(prompts_path))
    if b"\r" in raw:
        raise ValueError("prompt_source_line_endings")
    try:
        raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("prompt_source_not_utf8") from exc

    begin = f"<!-- ACCEPTANCE-NATURAL:{slug}:BEGIN -->\n".encode()
    end = f"<!-- ACCEPTANCE-NATURAL:{slug}:END -->".encode()
    if raw.count(begin) != 1 or raw.count(end) != 1:
        raise ValueError("prompt_marker_cardinality")
    begin_at = raw.index(begin) + len(begin)
    end_at = raw.index(end)
    if end_at <= begin_at:
        raise ValueError("prompt_marker_order")
    natural = raw[begin_at:end_at]
    if not natural or not natural.endswith(b"\n") or natural.endswith(b"\n\n"):
        raise ValueError("natural_prompt_terminal_lf")
    try:
        natural_text = natural.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("natural_prompt_not_utf8") from exc
    normalized_natural = unicodedata.normalize("NFKC", natural_text).casefold()
    normalized_natural = normalized_natural.translate(
        str.maketrans({character: "-" for character in "‐‑‒–—―−"})
    )
    if any(pattern.search(normalized_natural) for pattern in _ANSWER_PATTERNS):
        raise ValueError("answer_bearing_natural_prompt")
    return natural + b"\n" + ACCEPTANCE_NEUTRAL_WRAPPER_V1.encode("utf-8")


def _validated_builder_source() -> Path:
    repository_source = Path(__file__)
    if not repository_source.is_absolute():
        repository_source = Path.cwd() / repository_source
    if repository_source != Path(os.path.abspath(repository_source)):
        raise ValueError("builder_source_not_regular")
    try:
        _regular_file_bytes(repository_source)
    except ValueError as exc:
        raise ValueError("builder_source_not_regular") from exc
    return repository_source


def _safe_write_new(output: Path, payload: bytes) -> None:
    output = Path(output)
    if not output.is_absolute() or output != Path(os.path.abspath(output)):
        raise ValueError("output_not_absolute")
    repository_source = _validated_builder_source()
    repository_root = repository_source.parents[1]
    output_parent = output.parent
    if output_parent == repository_root or repository_root in output_parent.parents:
        raise ValueError("output_inside_repository")

    try:
        parent_fd = os.open(output_parent.anchor, os.O_RDONLY | os.O_DIRECTORY)
    except OSError as exc:
        raise ValueError("output_parent_unavailable") from exc
    try:
        for part in output_parent.parts[1:]:
            next_fd = os.open(
                part,
                os.O_RDONLY | os.O_DIRECTORY | getattr(os, "O_NOFOLLOW", 0),
                dir_fd=parent_fd,
            )
            os.close(parent_fd)
            parent_fd = next_fd
        try:
            os.stat(output.name, dir_fd=parent_fd, follow_symlinks=False)
        except FileNotFoundError:
            pass
        else:
            raise ValueError("output_exists")

        temporary_name = ""
        descriptor = -1
        for _ in range(32):
            temporary_name = f".acceptance-input-{os.getpid()}-{os.urandom(8).hex()}"
            try:
                descriptor = os.open(
                    temporary_name,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
                    0o600,
                    dir_fd=parent_fd,
                )
                break
            except FileExistsError:
                continue
        if descriptor < 0:
            raise ValueError("output_create_failed")
        try:
            offset = 0
            while offset < len(payload):
                offset += os.write(descriptor, payload[offset:])
            os.fsync(descriptor)
            metadata = os.fstat(descriptor)
            if not stat.S_ISREG(metadata.st_mode) or stat.S_IMODE(metadata.st_mode) != 0o600:
                raise ValueError("output_not_regular")
        finally:
            os.close(descriptor)
        try:
            os.link(
                temporary_name,
                output.name,
                src_dir_fd=parent_fd,
                dst_dir_fd=parent_fd,
                follow_symlinks=False,
            )
        except FileExistsError as exc:
            raise ValueError("output_exists") from exc
        finally:
            os.unlink(temporary_name, dir_fd=parent_fd)
        os.fsync(parent_fd)
        output_metadata = os.stat(output.name, dir_fd=parent_fd, follow_symlinks=False)
        if not stat.S_ISREG(output_metadata.st_mode) or stat.S_IMODE(output_metadata.st_mode) != 0o600:
            raise ValueError("output_not_regular")
    except ValueError:
        raise
    except OSError as exc:
        raise ValueError("output_parent_unavailable") from exc
    finally:
        os.close(parent_fd)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--case", required=True, choices=tuple(CASE_SLUGS))
    parser.add_argument("--prompts", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    arguments = parser.parse_args(argv)
    try:
        payload = build_case_input(arguments.case, arguments.prompts)
        _safe_write_new(arguments.output, payload)
    except ValueError as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
