from pathlib import Path
import json
import os
import shlex
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from scripts.validate_public_repo import validate_repository


ROOT = Path(__file__).resolve().parents[1]


def run_git(root: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(root), *arguments],
        check=True,
        capture_output=True,
        text=True,
    )


def initialize_git_repository(root: Path) -> None:
    subprocess.run(
        ["git", "init", "-q", str(root)],
        check=True,
        capture_output=True,
        text=True,
    )


def commit_all(root: Path, message: str = "fixture") -> None:
    run_git(root, "add", "-A")
    run_git(
        root,
        "-c",
        "user.name=Validator Test",
        "-c",
        "user.email=" + "validator" + "@" + "example.invalid",
        "commit",
        "-q",
        "-m",
        message,
    )


def run_validator_cli(root: Path, marker: str = "") -> subprocess.CompletedProcess[str]:
    command = [
        sys.executable,
        str(ROOT / "scripts" / "validate_public_repo.py"),
        "--root",
        str(root),
    ]
    if marker:
        command.extend(("--forbid-marker", marker))
    return subprocess.run(
        command,
        check=False,
        capture_output=True,
        text=True,
        timeout=12,
    )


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

    def test_read_size_is_rechecked_after_open(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            changing = root / "changing.bin"
            changing.write_bytes(b"x" * 33)
            real_lstat = Path.lstat

            def stale_lstat(path: Path, *args: object, **kwargs: object) -> os.stat_result:
                result = real_lstat(path, *args, **kwargs)
                if path == changing:
                    fields = list(result)
                    fields[6] = 0
                    return os.stat_result(fields)
                return result

            with mock.patch.object(
                Path, "lstat", autospec=True, side_effect=stale_lstat
            ):
                findings = validate_repository(
                    root,
                    required_paths=(),
                    executable_paths=(),
                    max_file_bytes=32,
                )
        self.assertIn("oversized_public_file", {item.code for item in findings})

    def test_configured_paths_cannot_escape_the_repository(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "repo"
            root.mkdir()
            outside = Path(temp_dir) / "outside.txt"
            outside.write_text("safe", encoding="utf-8")
            findings = validate_repository(
                root,
                required_paths=("../outside.txt",),
                executable_paths=("../outside.txt",),
            )
        invalid = [item for item in findings if item.code == "invalid_configured_path"]
        self.assertEqual(len(invalid), 2)
        self.assertTrue(all(item.path == "[redacted-invalid-path]" for item in invalid))
        self.assertNotIn(str(outside), "\n".join(item.detail for item in findings))

    def test_non_directory_root_is_blocked_without_echoing_it(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / ("person" + "@" + "example.invalid")
            root.write_text("not a repository", encoding="utf-8")
            findings = validate_repository(
                root, required_paths=(), executable_paths=()
            )
        self.assertEqual({item.code for item in findings}, {"invalid_repository_root"})
        serialized = "\n".join(f"{item.path}:{item.detail}" for item in findings)
        self.assertNotIn("person" + "@" + "example.invalid", serialized)

    def test_local_private_state_path_is_fully_redacted(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            private_name = "operator" + "-project-name"
            private_file = root / ".codex" / private_name / "session.txt"
            private_file.parent.mkdir(parents=True)
            private_file.write_text("local state", encoding="utf-8")
            findings = validate_repository(
                root, required_paths=(), executable_paths=()
            )
        self.assertIn("forbidden_generated_path", {item.code for item in findings})
        serialized = "\n".join(f"{item.path}:{item.detail}" for item in findings)
        self.assertNotIn(private_name, serialized)

    def test_git_ignored_untracked_artifact_is_skipped_but_force_added_is_scanned(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            initialize_git_repository(root)
            (root / ".gitignore").write_text(".superpowers/\n", encoding="utf-8")
            commit_all(root)
            private_marker = "local" + "-review-marker"
            artifact = root / ".superpowers" / "review.txt"
            artifact.parent.mkdir()
            artifact.write_text(private_marker, encoding="utf-8")

            ignored_findings = validate_repository(
                root,
                required_paths=(),
                executable_paths=(),
                forbidden_markers=(private_marker,),
            )
            self.assertEqual(ignored_findings, [])

            run_git(root, "add", "-f", str(artifact))
            tracked_findings = validate_repository(
                root,
                required_paths=(),
                executable_paths=(),
                forbidden_markers=(private_marker,),
            )
        self.assertIn(
            "forbidden_private_marker", {item.code for item in tracked_findings}
        )
        serialized = "\n".join(
            f"{item.path}:{item.detail}" for item in tracked_findings
        )
        self.assertNotIn(private_marker, serialized)

    def test_committed_marker_cannot_be_hidden_by_safe_worktree(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            initialize_git_repository(root)
            marker = "committed" + "-private-marker"
            tracked = root / "outgoing.txt"
            tracked.write_text(marker, encoding="utf-8")
            commit_all(root)
            tracked.write_text("safe worktree", encoding="utf-8")

            findings = validate_repository(
                root,
                required_paths=(),
                executable_paths=(),
                forbidden_markers=(marker,),
            )
            serialized = "\n".join(
                f"{item.code}:{item.path}:{item.detail}" for item in findings
            )
            completed = run_validator_cli(root, marker)
            payload = json.loads(completed.stdout)

        self.assertIn(
            "git_worktree_differs_from_index", {item.code for item in findings}
        )
        self.assertNotIn(marker, serialized)
        self.assertNotIn("outgoing.txt", serialized)
        self.assertEqual(completed.returncode, 2)
        self.assertEqual(completed.stderr, "")
        self.assertTrue(
            any(
                item["code"] == "git_worktree_differs_from_index"
                for item in payload["findings"]
            )
        )
        self.assertNotIn(marker, completed.stdout)
        self.assertNotIn(str(root), completed.stdout)

    def test_git_environment_cannot_redirect_outgoing_state_checks(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "target"
            control = Path(temp_dir) / "control"
            target.mkdir()
            control.mkdir()
            marker = "redirected" + "-private-marker"

            initialize_git_repository(target)
            target_file = target / "outgoing.txt"
            target_file.write_text(marker, encoding="utf-8")
            commit_all(target)
            target_file.write_text("safe worktree", encoding="utf-8")

            initialize_git_repository(control)
            (control / "outgoing.txt").write_text("safe worktree", encoding="utf-8")
            commit_all(control)

            with mock.patch.dict(
                os.environ,
                {
                    "GIT_DIR": str(control / ".git"),
                    "GIT_WORK_TREE": str(target),
                    "GIT_INDEX_FILE": str(control / ".git" / "index"),
                },
                clear=False,
            ):
                findings = validate_repository(
                    target,
                    required_paths=(),
                    executable_paths=(),
                    forbidden_markers=(marker,),
                )

        self.assertIn(
            "git_worktree_differs_from_index", {item.code for item in findings}
        )
        self.assertNotIn(
            marker,
            "\n".join(f"{item.path}:{item.detail}" for item in findings),
        )

    def test_git_outgoing_check_failure_is_fixed_and_redacted(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            initialize_git_repository(root)
            (root / "sentinel.txt").write_text("safe", encoding="utf-8")
            commit_all(root)
            (root / ".git" / "index").write_bytes(b"invalid index")

            findings = validate_repository(
                root, required_paths=(), executable_paths=()
            )
            completed = run_validator_cli(root)
            payload = json.loads(completed.stdout)

        failures = [
            item for item in findings if item.code == "git_outgoing_check_failed"
        ]
        self.assertEqual(len(failures), 1)
        self.assertEqual(failures[0].path, "")
        self.assertEqual(
            failures[0].detail,
            "Git outgoing-state verification could not be completed",
        )
        self.assertEqual(completed.returncode, 2)
        self.assertEqual(completed.stderr, "")
        self.assertTrue(
            any(
                item["code"] == "git_outgoing_check_failed"
                for item in payload["findings"]
            )
        )
        self.assertNotIn(str(root), completed.stdout)

    def test_git_command_terminated_by_signal_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / ".git").mkdir()
            with mock.patch(
                "scripts.validate_public_repo._git_bytes",
                return_value=(-9, b""),
            ):
                findings = validate_repository(
                    root, required_paths=(), executable_paths=()
                )
        self.assertEqual(
            len(
                [
                    item
                    for item in findings
                    if item.code == "git_outgoing_check_failed"
                ]
            ),
            1,
        )
        self.assertTrue(
            all(
                item.path == ""
                for item in findings
                if item.code == "git_outgoing_check_failed"
            )
        )

    def test_git_classification_abort_without_metadata_fails_closed(self) -> None:
        for result in (None, (-9, b"")):
            with self.subTest(result=result):
                with tempfile.TemporaryDirectory() as temp_dir:
                    root = Path(temp_dir)
                    with mock.patch(
                        "scripts.validate_public_repo._git_bytes",
                        return_value=result,
                    ):
                        findings = validate_repository(
                            root, required_paths=(), executable_paths=()
                        )

                failures = [
                    item
                    for item in findings
                    if item.code == "git_outgoing_check_failed"
                ]
                self.assertEqual(len(failures), 1)
                self.assertEqual(failures[0].path, "")

    def test_git_plumbing_timeout_is_fixed_and_redacted(self) -> None:
        sensitive = "/" + "Users" + "/private/repository"
        timeout = subprocess.TimeoutExpired(
            cmd=["git", "-C", sensitive, "rev-parse"],
            timeout=1,
            output=b"private output",
            stderr=b"private error",
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            with mock.patch(
                "scripts.validate_public_repo.subprocess.run",
                side_effect=timeout,
            ):
                findings = validate_repository(
                    Path(temp_dir), required_paths=(), executable_paths=()
                )

        failures = [
            item for item in findings if item.code == "git_outgoing_check_failed"
        ]
        self.assertEqual(len(failures), 1)
        self.assertEqual(failures[0].path, "")
        serialized = "\n".join(
            f"{item.path}:{item.detail}" for item in findings
        )
        self.assertNotIn(sensitive, serialized)
        self.assertNotIn("private output", serialized)
        self.assertNotIn("private error", serialized)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "FIFO support required")
    def test_git_alternates_fifo_cli_returns_one_blocked_json_line(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            initialize_git_repository(root)
            (root / "safe.txt").write_text("safe", encoding="utf-8")
            commit_all(root)
            alternates = root / ".git" / "objects" / "info" / "alternates"
            alternates.parent.mkdir(parents=True, exist_ok=True)
            os.mkfifo(alternates)

            completed = run_validator_cli(root)

        self.assertEqual(completed.returncode, 2)
        self.assertEqual(completed.stderr, "")
        self.assertEqual(len(completed.stdout.splitlines()), 1)
        payload = json.loads(completed.stdout)
        self.assertEqual(payload["status"], "blocked")
        self.assertTrue(
            any(
                item["code"] == "git_outgoing_check_failed"
                for item in payload["findings"]
            )
        )

    @unittest.skipUnless(hasattr(os, "mkfifo"), "FIFO support required")
    def test_tracked_fifo_cli_returns_one_blocked_json_line(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            initialize_git_repository(root)
            tracked = root / "tracked.txt"
            tracked.write_text("safe", encoding="utf-8")
            commit_all(root)
            tracked.unlink()
            os.mkfifo(tracked)

            completed = run_validator_cli(root)

        self.assertEqual(completed.returncode, 2)
        self.assertEqual(completed.stderr, "")
        self.assertEqual(len(completed.stdout.splitlines()), 1)
        payload = json.loads(completed.stdout)
        self.assertEqual(payload["status"], "blocked")
        fixed = [
            item
            for item in payload["findings"]
            if item["code"] == "git_worktree_differs_from_index"
        ]
        self.assertEqual(len(fixed), 1)
        self.assertEqual(fixed[0]["path"], "")

    def test_executable_index_mode_cannot_be_hidden_by_core_filemode(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            initialize_git_repository(root)
            tool = root / "tool.sh"
            tool.write_text("#!/bin/sh\n", encoding="utf-8")
            tool.chmod(0o644)
            commit_all(root)
            run_git(root, "config", "core.filemode", "false")
            tool.chmod(0o755)
            self.assertEqual(run_git(root, "diff", "--quiet").returncode, 0)

            findings = validate_repository(
                root, required_paths=(), executable_paths=("tool.sh",)
            )

        self.assertIn(
            "wrong_executable_index_mode", {item.code for item in findings}
        )
        self.assertNotIn(
            str(root),
            "\n".join(f"{item.path}:{item.detail}" for item in findings),
        )

    def test_assume_unchanged_and_skip_worktree_are_blocked(self) -> None:
        for flag in ("--assume-unchanged", "--skip-worktree"):
            with self.subTest(flag=flag):
                with tempfile.TemporaryDirectory() as temp_dir:
                    root = Path(temp_dir)
                    initialize_git_repository(root)
                    marker = "index" + "-flag-private-marker"
                    tracked = root / "outgoing.txt"
                    tracked.write_text(marker, encoding="utf-8")
                    commit_all(root)
                    tracked.write_text("safe worktree", encoding="utf-8")
                    run_git(root, "update-index", flag, "outgoing.txt")

                    findings = validate_repository(
                        root,
                        required_paths=(),
                        executable_paths=(),
                        forbidden_markers=(marker,),
                    )

                self.assertIn(
                    "git_index_flag_not_allowed", {item.code for item in findings}
                )
                serialized = "\n".join(
                    f"{item.path}:{item.detail}" for item in findings
                )
                self.assertNotIn(marker, serialized)
                self.assertNotIn("outgoing.txt", serialized)

    def test_clean_filter_is_never_executed_and_raw_marker_is_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            container = Path(temp_dir)
            root = container / "repository"
            root.mkdir()
            initialize_git_repository(root)
            marker = "filter" + "-private-marker"
            snapshot_token = "github" + "_pat_" + "R" * 24
            snapshot_payload = marker + "\n" + snapshot_token
            sentinel = container / "filter-executed"
            filter_script = container / "candidate-filter.sh"
            filter_script.write_text(
                "#!/bin/sh\n"
                + ": > "
                + shlex.quote(str(sentinel))
                + "\ncat >/dev/null\nprintf %s "
                + shlex.quote(snapshot_payload)
                + "\n",
                encoding="utf-8",
            )
            filter_script.chmod(0o755)
            run_git(root, "config", "filter.inject.clean", str(filter_script))
            (root / ".gitattributes").write_text(
                "outgoing.txt filter=inject\n", encoding="utf-8"
            )
            (root / "outgoing.txt").write_text("safe worktree", encoding="utf-8")
            commit_all(root)
            sentinel.unlink()

            findings = validate_repository(
                root,
                required_paths=(),
                executable_paths=(),
                forbidden_markers=(marker,),
            )
            sentinel_exists = sentinel.exists()

        self.assertFalse(sentinel_exists)
        codes = {item.code for item in findings}
        self.assertIn("forbidden_private_marker", codes)
        self.assertIn("forbidden_content", codes)
        self.assertNotIn(
            marker,
            "\n".join(f"{item.path}:{item.detail}" for item in findings),
        )
        self.assertNotIn(
            snapshot_token,
            "\n".join(f"{item.path}:{item.detail}" for item in findings),
        )

    def test_replace_ref_cannot_hide_real_head_marker(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            initialize_git_repository(root)
            marker = "replace" + "-private-marker"
            tracked = root / "outgoing.txt"
            tracked.write_text(marker, encoding="utf-8")
            commit_all(root, "marker")
            marker_commit = run_git(root, "rev-parse", "HEAD").stdout.strip()
            tracked.write_text("safe worktree", encoding="utf-8")
            commit_all(root, "safe")
            safe_commit = run_git(root, "rev-parse", "HEAD").stdout.strip()
            run_git(root, "replace", marker_commit, safe_commit)
            run_git(root, "reset", "--hard", marker_commit)

            findings = validate_repository(
                root,
                required_paths=(),
                executable_paths=(),
                forbidden_markers=(marker,),
            )

        codes = {item.code for item in findings}
        self.assertIn("git_index_differs_from_head", codes)
        self.assertIn("forbidden_private_marker", codes)
        self.assertNotIn(
            marker,
            "\n".join(f"{item.path}:{item.detail}" for item in findings),
        )

    def test_git_subdirectory_and_bare_repository_are_fixed_blocked_states(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            container = Path(temp_dir)
            repository = container / "repository"
            repository.mkdir()
            initialize_git_repository(repository)
            subdirectory = repository / "nested"
            subdirectory.mkdir()
            (subdirectory / "safe.txt").write_text("safe", encoding="utf-8")
            commit_all(repository)
            subdir_findings = validate_repository(
                subdirectory, required_paths=(), executable_paths=()
            )

            bare = container / "bare.git"
            subprocess.run(
                ["git", "init", "--bare", "-q", str(bare)],
                check=True,
                capture_output=True,
                text=True,
            )
            bare_findings = validate_repository(
                bare, required_paths=(), executable_paths=()
            )

        for findings in (subdir_findings, bare_findings):
            blocked = [
                item for item in findings if item.code == "git_repository_root_invalid"
            ]
            self.assertEqual(len(blocked), 1)
            self.assertEqual(blocked[0].path, "")

    def test_git_trace_environment_cannot_write_a_side_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            container = Path(temp_dir)
            root = container / "repository"
            root.mkdir()
            initialize_git_repository(root)
            (root / "safe.txt").write_text("safe", encoding="utf-8")
            commit_all(root)
            trace_file = container / "trace.json"

            with mock.patch.dict(
                os.environ,
                {
                    "GIT_TRACE": str(trace_file),
                    "GIT_TRACE2_EVENT": str(trace_file),
                },
                clear=False,
            ):
                findings = validate_repository(
                    root, required_paths=(), executable_paths=()
                )
            trace_exists = trace_file.exists()

        self.assertEqual(findings, [])
        self.assertFalse(trace_exists)

    def test_linked_worktree_is_a_confirmed_exact_root(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            container = Path(temp_dir)
            root = container / "repository"
            linked = container / "linked"
            root.mkdir()
            initialize_git_repository(root)
            (root / "safe.txt").write_text("safe", encoding="utf-8")
            commit_all(root)
            run_git(
                root,
                "worktree",
                "add",
                "-q",
                "-b",
                "validator-linked",
                str(linked),
            )

            findings = validate_repository(
                linked, required_paths=(), executable_paths=()
            )

        self.assertEqual(findings, [])

    def test_missing_raw_git_object_fails_closed_without_lazy_fetch(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            initialize_git_repository(root)
            tracked = root / "safe.txt"
            tracked.write_text("safe", encoding="utf-8")
            commit_all(root)
            stage_record = run_git(root, "ls-files", "--stage", "safe.txt").stdout
            object_id = stage_record.split()[1]
            object_path = root / ".git" / "objects" / object_id[:2] / object_id[2:]
            object_path.unlink()

            findings = validate_repository(
                root, required_paths=(), executable_paths=()
            )

        failures = [
            item for item in findings if item.code == "git_outgoing_check_failed"
        ]
        self.assertEqual(len(failures), 1)
        self.assertEqual(failures[0].path, "")

    def test_special_and_unmerged_index_entries_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            container = Path(temp_dir)
            special = container / "special"
            special.mkdir()
            initialize_git_repository(special)
            (special / "target.txt").write_text("safe", encoding="utf-8")
            (special / "link.txt").symlink_to("target.txt")
            commit_all(special)

            special_findings = validate_repository(
                special, required_paths=(), executable_paths=()
            )

            unmerged = container / "unmerged"
            unmerged.mkdir()
            initialize_git_repository(unmerged)
            tracked = unmerged / "conflict.txt"
            tracked.write_text("base", encoding="utf-8")
            commit_all(unmerged)
            ours = run_git(unmerged, "hash-object", "-w", "conflict.txt").stdout.strip()
            tracked.write_text("theirs", encoding="utf-8")
            theirs = run_git(
                unmerged, "hash-object", "-w", "conflict.txt"
            ).stdout.strip()
            index_info = (
                f"100644 {ours} 1\tconflict.txt\n"
                f"100644 {ours} 2\tconflict.txt\n"
                f"100644 {theirs} 3\tconflict.txt\n"
            )
            subprocess.run(
                ["git", "-C", str(unmerged), "update-index", "--index-info"],
                input=index_info,
                check=True,
                capture_output=True,
                text=True,
            )

            unmerged_findings = validate_repository(
                unmerged, required_paths=(), executable_paths=()
            )

        special_codes = {item.code for item in special_findings}
        self.assertIn("git_unsupported_index_entry", special_codes)
        self.assertIn("git_unsupported_head_entry", special_codes)
        self.assertIn(
            "git_outgoing_check_failed", {item.code for item in unmerged_findings}
        )

    def test_staged_marker_cannot_be_hidden_by_safe_or_deleted_worktree(self) -> None:
        for worktree_state in ("safe", "deleted"):
            with self.subTest(worktree_state=worktree_state):
                with tempfile.TemporaryDirectory() as temp_dir:
                    root = Path(temp_dir)
                    initialize_git_repository(root)
                    marker = "staged" + "-private-marker"
                    tracked = root / "outgoing.txt"
                    tracked.write_text("safe head", encoding="utf-8")
                    commit_all(root)
                    tracked.write_text(marker, encoding="utf-8")
                    run_git(root, "add", "outgoing.txt")
                    if worktree_state == "safe":
                        tracked.write_text("safe head", encoding="utf-8")
                    else:
                        tracked.unlink()

                    findings = validate_repository(
                        root,
                        required_paths=(),
                        executable_paths=(),
                        forbidden_markers=(marker,),
                    )
                    serialized = "\n".join(
                        f"{item.code}:{item.path}:{item.detail}"
                        for item in findings
                    )
                    completed = run_validator_cli(root, marker)
                    payload = json.loads(completed.stdout)

                codes = {item.code for item in findings}
                self.assertIn("git_index_differs_from_head", codes)
                self.assertIn("git_worktree_differs_from_index", codes)
                self.assertNotIn(marker, serialized)
                self.assertNotIn("outgoing.txt", serialized)
                self.assertEqual(completed.returncode, 2)
                self.assertEqual(completed.stderr, "")
                self.assertTrue(
                    any(
                        item["code"] == "git_index_differs_from_head"
                        for item in payload["findings"]
                    )
                )
                self.assertNotIn(marker, completed.stdout)
                self.assertNotIn(str(root), completed.stdout)

    def test_clean_committed_marker_is_scanned_from_worktree(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            initialize_git_repository(root)
            marker = "clean" + "-private-marker"
            (root / "outgoing.txt").write_text(marker, encoding="utf-8")
            commit_all(root)
            findings = validate_repository(
                root,
                required_paths=(),
                executable_paths=(),
                forbidden_markers=(marker,),
            )
        codes = {item.code for item in findings}
        self.assertIn("forbidden_private_marker", codes)
        self.assertNotIn("git_index_differs_from_head", codes)
        self.assertNotIn("git_worktree_differs_from_index", codes)
        self.assertNotIn(
            marker,
            "\n".join(f"{item.path}:{item.detail}" for item in findings),
        )

    def test_untracked_mandatory_paths_cannot_satisfy_git_repository_contract(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            initialize_git_repository(root)
            (root / ".gitignore").write_text(
                "ignored-required.md\nignored-tool.sh\n", encoding="utf-8"
            )
            commit_all(root)
            for name in ("ignored-required.md", "ordinary-required.md"):
                (root / name).write_text("safe", encoding="utf-8")
            for name in ("ignored-tool.sh", "ordinary-tool.sh"):
                tool = root / name
                tool.write_text("#!/bin/sh\n", encoding="utf-8")
                tool.chmod(0o755)

            findings = validate_repository(
                root,
                required_paths=("ignored-required.md", "ordinary-required.md"),
                executable_paths=("ignored-tool.sh", "ordinary-tool.sh"),
            )
        codes = [item.code for item in findings]
        self.assertEqual(codes.count("required_path_not_tracked"), 2)
        self.assertEqual(codes.count("executable_path_not_tracked"), 2)

    def test_non_git_and_nested_git_metadata_are_blocked_and_redacted(self) -> None:
        private_name = "operator" + "-git-state"
        with tempfile.TemporaryDirectory() as temp_dir:
            non_git_root = Path(temp_dir) / "plain"
            private_file = non_git_root / ".git" / private_name / "config"
            private_file.parent.mkdir(parents=True)
            private_file.write_text("local", encoding="utf-8")
            non_git_findings = validate_repository(
                non_git_root, required_paths=(), executable_paths=()
            )

            git_root = Path(temp_dir) / "repository"
            git_root.mkdir()
            initialize_git_repository(git_root)
            (git_root / "sentinel.txt").write_text("safe", encoding="utf-8")
            commit_all(git_root)
            nested_file = git_root / "nested" / ".git" / private_name / "config"
            nested_file.parent.mkdir(parents=True)
            nested_file.write_text("local", encoding="utf-8")
            nested_findings = validate_repository(
                git_root, required_paths=(), executable_paths=()
            )

        for findings in (non_git_findings, nested_findings):
            self.assertIn("forbidden_git_metadata", {item.code for item in findings})
            serialized = "\n".join(
                f"{item.path}:{item.detail}" for item in findings
            )
            self.assertNotIn(private_name, serialized)

    def test_configured_and_markdown_symlink_loops_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            loop = root / "loop"
            try:
                os.symlink("loop", loop)
            except OSError as error:
                self.skipTest(f"symlink unavailable: {type(error).__name__}")

            configured_findings = validate_repository(
                root, required_paths=("loop",), executable_paths=()
            )
            (root / "README.md").write_text("[Loop](loop)\n", encoding="utf-8")
            markdown_findings = validate_repository(
                root, required_paths=(), executable_paths=()
            )

        self.assertIn(
            "invalid_configured_path", {item.code for item in configured_findings}
        )
        self.assertIn(
            "relative_link_unresolved", {item.code for item in markdown_findings}
        )

    @unittest.skipUnless(sys.platform.startswith("linux"), "Linux filename semantics")
    def test_non_utf8_filename_is_redacted_and_cli_remains_strict_utf8(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            raw_path = os.fsencode(root) + b"/unsafe-\xff.txt"
            descriptor = os.open(raw_path, os.O_WRONLY | os.O_CREAT, 0o644)
            try:
                os.write(descriptor, b"value \n")
            finally:
                os.close(descriptor)
            findings = validate_repository(
                root, required_paths=(), executable_paths=()
            )
            completed = run_validator_cli(root)
            payload = json.loads(completed.stdout)

        trailing = [item for item in findings if item.code == "trailing_whitespace"]
        self.assertEqual(len(trailing), 1)
        self.assertEqual(trailing[0].path, "[redacted-non-utf8-path]")
        completed.stdout.encode("utf-8", errors="strict")
        self.assertEqual(completed.stderr, "")
        self.assertEqual(payload["root"], ".")
        self.assertNotIn("\udcff", completed.stdout)

    def test_findings_are_sorted_and_deduplicated(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            marker = "same" + "-private-marker"
            (root / "z.txt").write_text(marker + marker, encoding="utf-8")
            (root / "a.txt").write_text(marker, encoding="utf-8")
            findings = validate_repository(
                root,
                required_paths=(),
                executable_paths=(),
                forbidden_markers=(marker, marker),
            )
        self.assertEqual(findings, sorted(set(findings)))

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
        self.assertEqual(completed.stdout.count("\n"), 1)
        payload = json.loads(completed.stdout)
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["root"], ".")
        self.assertEqual(payload["finding_count"], 0)
        self.assertEqual(payload["findings"], [])
        self.assertEqual(completed.returncode, 0)
        self.assertNotIn(str(ROOT), completed.stdout)


if __name__ == "__main__":
    unittest.main()
