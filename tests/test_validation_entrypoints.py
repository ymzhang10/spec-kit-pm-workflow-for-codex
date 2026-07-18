from pathlib import Path
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
REAL_BASH = shutil.which("bash")
REAL_FIND = shutil.which("find")
REAL_ENV = shutil.which("env")


def write_executable(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")
    path.chmod(0o755)


def validation_fixture(root: Path) -> tuple[Path, Path, dict[str, str]]:
    scripts = root / "scripts"
    scripts.mkdir(parents=True)
    script = scripts / "validate.sh"
    shutil.copy2(ROOT / "scripts" / "validate.sh", script)

    vendored_scripts = (
        root
        / "skills"
        / "spec-kit-router"
        / "assets"
        / "spec-kit-0.12.16"
        / "project"
        / ".specify"
        / "scripts"
        / "bash"
    )
    vendored_scripts.mkdir(parents=True)
    write_executable(vendored_scripts / "valid.sh", "#!/usr/bin/env bash\n:\n")

    command_dir = root / "commands"
    command_dir.mkdir()
    write_executable(
        command_dir / "python3",
        """#!/bin/sh
if [ "${1-}" = "-c" ]; then
  cat >/dev/null
  printf '%s\n' '{"finding_count": 0, "findings": [], "root": ".", "status": "ok"}'
fi
exit 0
""",
    )
    write_executable(command_dir / "git", "#!/bin/sh\nexit 0\n")

    home = root / "home"
    codex_home = root / "codex-home"
    home.mkdir()
    codex_home.mkdir()
    environment = os.environ.copy()
    environment.pop("PUBLIC_REPO_PRIVATE_MARKERS", None)
    environment["HOME"] = str(home)
    environment["CODEX_HOME"] = str(codex_home)
    environment["PATH"] = str(command_dir) + os.pathsep + environment["PATH"]
    return script, command_dir, environment


def run_validation(
    script: Path, environment: dict[str, str], *bash_arguments: str
) -> subprocess.CompletedProcess[str]:
    if REAL_BASH is None:
        raise unittest.SkipTest("bash is required")
    return subprocess.run(
        [REAL_BASH, *bash_arguments, str(script)],
        cwd=script.parents[1],
        env=environment,
        check=False,
        capture_output=True,
        text=True,
        timeout=20,
    )


def recording_prefix(command: str) -> str:
    if REAL_ENV is None:
        raise unittest.SkipTest("env is required")
    return f"""#!/bin/sh
{{
  printf '%s\n' 'COMMAND={command}'
  {shlex.quote(REAL_ENV)}
  printf '%s\n' 'ARGV_BEGIN'
  for argument do
    printf '%s\n' "$argument"
  done
  printf '%s\n' 'ARGV_END'
}} >> "$RECORD_DIR/observed.log"
"""


def configure_private_marker_fixture(
    root: Path,
    command_dir: Path,
    environment: dict[str, str],
    record_dir: Path,
) -> None:
    quick_validate = (
        Path(environment["CODEX_HOME"])
        / "skills"
        / ".system"
        / "skill-creator"
        / "scripts"
        / "quick_validate.py"
    )
    quick_validate.parent.mkdir(parents=True)
    quick_validate.write_text("# fixture\n", encoding="utf-8")

    (root / "scripts" / "__init__.py").write_text("", encoding="utf-8")
    (root / "scripts" / "validate_public_repo.py").write_text(
        """import json
import os
from pathlib import Path
import stat


def main(argv):
    private_markers = [
        argv[index + 1]
        for index, value in enumerate(argv[:-1])
        if value == "--forbid-marker"
    ]
    mode = os.fstat(0).st_mode
    record = {
        "private_markers": private_markers,
        "stdin_is_fifo": stat.S_ISFIFO(mode),
        "stdin_is_regular": stat.S_ISREG(mode),
    }
    record_path = Path(os.environ["RECORD_DIR"]) / "validator-python.json"
    record_path.write_text(json.dumps(record), encoding="utf-8")
    return_code = int(os.environ.get("VALIDATOR_STUB_RC", "0"))
    print(json.dumps({
        "finding_count": 0 if return_code == 0 else 1,
        "findings": [],
        "root": ".",
        "status": "ok" if return_code == 0 else "blocked",
    }, sort_keys=True))
    return return_code
""",
        encoding="utf-8",
    )

    write_executable(
        command_dir / "python3",
        recording_prefix("python3")
        + f"""if [ "${{1-}}" = "-c" ]; then
  exec {shlex.quote(sys.executable)} "$@"
fi
exit 0
""",
    )
    if REAL_FIND is None:
        raise unittest.SkipTest("find is required")
    write_executable(
        command_dir / "find",
        recording_prefix("find") + f'exec {shlex.quote(REAL_FIND)} "$@"\n',
    )
    write_executable(command_dir / "git", recording_prefix("git") + "exit 0\n")


class ValidationEntrypointTests(unittest.TestCase):
    def test_validate_script_runs_every_required_layer(self) -> None:
        path = ROOT / "scripts" / "validate.sh"
        self.assertTrue(path.is_file())
        text = path.read_text(encoding="utf-8")
        for command in (
            "python3 -m unittest discover -s tests",
            "python3 -m unittest discover -s skills/pm-workflow-modes/tests",
            "python3 -m unittest discover -s skills/spec-kit-router/tests",
            "bash -n",
            "validate_public_repo.py",
            "git diff --check",
            "git diff --cached --check",
        ):
            self.assertIn(command, text)
        self.assertIn("set +a", text)
        self.assertIn("unset PUBLIC_REPO_PRIVATE_MARKERS", text)
        self.assertLess(text.index("set +a"), text.index('ROOT="'))
        self.assertLess(
            text.index("unset PUBLIC_REPO_PRIVATE_MARKERS"), text.index('ROOT="')
        )
        self.assertIn("validate_public_repo.main", text)
        self.assertIn("printf '%s' \"$PRIVATE_MARKER_INPUT\" | python3 -c", text)
        self.assertNotIn("<<<", text)
        self.assertNotIn("PRIVATE_MARKER_COUNT", text)
        self.assertNotIn("read -r -a", text)
        self.assertTrue(os.access(path, os.X_OK))

    def test_github_actions_uses_supported_actions_and_single_entrypoint(self) -> None:
        workflow = (ROOT / ".github" / "workflows" / "validate.yml").read_text(
            encoding="utf-8"
        )
        for token in (
            "ubuntu-latest",
            "macos-latest",
            "'3.10'",
            "'3.12'",
            "actions/checkout@v6",
            "fetch-depth: 0",
            "actions/setup-python@v6",
            "bash scripts/validate.sh",
        ):
            self.assertIn(token, workflow)
        self.assertNotIn("actions/checkout@v7", workflow)
        self.assertNotIn("actions/setup-python@v7", workflow)

    def test_find_failure_stops_validation(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            script, command_dir, environment = validation_fixture(Path(temp_dir))
            write_executable(command_dir / "find", "#!/bin/sh\nexit 73\n")
            completed = run_validation(script, environment)

        self.assertNotEqual(completed.returncode, 0)
        self.assertNotIn("VALIDATION_OK", completed.stdout)

    def test_shell_syntax_scan_preserves_newlines_in_paths(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            script, _, environment = validation_fixture(root)
            write_executable(root / "scripts" / "line\nbreak.sh", "#!/bin/bash\n:\n")
            completed = run_validation(script, environment)

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("VALIDATION_OK", completed.stdout)

    def test_private_markers_reach_only_the_validator_stdin(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "repo"
            root.mkdir()
            script, command_dir, environment = validation_fixture(root)
            record_dir = Path(temp_dir) / "records"
            record_dir.mkdir()
            environment["RECORD_DIR"] = str(record_dir)
            configure_private_marker_fixture(
                root, command_dir, environment, record_dir
            )

            marker_one = "synthetic" + "-private\nmarker-one"
            marker_two = "synthetic" + "-private-marker-two"
            marker_payload = f",{marker_one},,{marker_two},"
            environment["PUBLIC_REPO_PRIVATE_MARKERS"] = marker_payload
            completed = run_validation(script, environment, "-a", "-x")
            observed = (record_dir / "observed.log").read_text(encoding="utf-8")
            validator_record = json.loads(
                (record_dir / "validator-python.json").read_text(encoding="utf-8")
            )

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("SUPPLEMENTAL_CODEX_VALIDATION=passed", completed.stdout)
        self.assertIn("PRIVATE_MARKER_SCAN=passed count=2", completed.stdout)
        self.assertIn("VALIDATION_OK", completed.stdout)
        self.assertEqual(
            validator_record["private_markers"], [marker_one, marker_two]
        )
        self.assertTrue(validator_record["stdin_is_fifo"])
        self.assertFalse(validator_record["stdin_is_regular"])
        for marker in (marker_one, marker_two):
            self.assertNotIn(marker, observed)
            self.assertNotIn(marker, completed.stdout)
            self.assertNotIn(marker, completed.stderr)

    def test_blocked_validator_does_not_report_private_scan_passed(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "repo"
            root.mkdir()
            script, command_dir, environment = validation_fixture(root)
            record_dir = Path(temp_dir) / "records"
            record_dir.mkdir()
            environment["RECORD_DIR"] = str(record_dir)
            environment["VALIDATOR_STUB_RC"] = "2"
            configure_private_marker_fixture(
                root, command_dir, environment, record_dir
            )

            private_marker = "synthetic" + "-blocked\nprivate-marker"
            environment["PUBLIC_REPO_PRIVATE_MARKERS"] = f",,{private_marker},"
            completed = run_validation(script, environment, "-a", "-x")
            observed = (record_dir / "observed.log").read_text(encoding="utf-8")
            validator_record = json.loads(
                (record_dir / "validator-python.json").read_text(encoding="utf-8")
            )

        self.assertEqual(completed.returncode, 2)
        self.assertIn('"status": "blocked"', completed.stdout)
        self.assertNotIn("PRIVATE_MARKER_SCAN=", completed.stdout)
        self.assertNotIn("VALIDATION_OK", completed.stdout)
        self.assertEqual(validator_record["private_markers"], [private_marker])
        self.assertTrue(validator_record["stdin_is_fifo"])
        self.assertFalse(validator_record["stdin_is_regular"])
        self.assertNotIn(private_marker, observed)
        self.assertNotIn(private_marker, completed.stdout)
        self.assertNotIn(private_marker, completed.stderr)


if __name__ == "__main__":
    unittest.main()
