#!/usr/bin/env bash
set -euo pipefail
umask 077

if [[ $# -ne 5 ]]; then
  echo "usage: run_acceptance_case.sh CASE CASE_STDIN RAW_TRACE RUNNER_STDERR RUNNER_EXIT" >&2
  exit 64
fi
: "${ISOLATED_CODEX_HOME:?set isolated Codex home}"
: "${ACCEPTANCE_PROJECT_ROOT:?set isolated project root}"

CASE_NAME=$1
CASE_STDIN=$2
RAW_TRACE=$3
RUNNER_STDERR=$4
RUNNER_EXIT=$5
SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
REPOSITORY_ROOT=$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)

# Resolve only from fixed system package locations, then execute the final
# regular-file target rather than a caller-controlled PATH shim.
SAFE_PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin
PATH=$SAFE_PATH
export PATH
PYTHON_COMMAND=$(command -v python3)
CODEX_COMMAND=$(command -v codex)
if [[ -x /usr/bin/python3 ]]; then
  RESOLVER=/usr/bin/python3
else
  RESOLVER=$PYTHON_COMMAND
fi

resolve_tool() {
  "$RESOLVER" - "$1" <<'PY'
from pathlib import Path
import hashlib
import os
import stat
import sys

candidate = Path(sys.argv[1])
if not candidate.is_absolute():
    raise SystemExit(65)
resolved = candidate.resolve(strict=True)
metadata = resolved.lstat()
if not stat.S_ISREG(metadata.st_mode) or not os.access(resolved, os.X_OK):
    raise SystemExit(65)
if not any(resolved.is_relative_to(Path(prefix)) for prefix in ("/opt/homebrew", "/usr/local", "/usr")):
    raise SystemExit(65)
if metadata.st_mode & (stat.S_IWGRP | stat.S_IWOTH):
    raise SystemExit(65)
print(resolved)
PY
}

PYTHON_BIN=$(resolve_tool "$PYTHON_COMMAND")
CODEX_BIN=$(resolve_tool "$CODEX_COMMAND")
[[ $($CODEX_BIN --version) == "codex-cli 0.144.5" ]]
"$PYTHON_BIN" -c 'import sys; raise SystemExit(sys.version_info < (3, 10))'

# The four retained outputs must share one private, repository-external runner
# directory. lstat catches dangling symlinks before any redirection can follow.
"$PYTHON_BIN" - \
  "$REPOSITORY_ROOT" "$ISOLATED_CODEX_HOME" "$ACCEPTANCE_PROJECT_ROOT" \
  "$CASE_STDIN" "$RAW_TRACE" "$RUNNER_STDERR" "$RUNNER_EXIT" <<'PY'
from pathlib import Path
import os
import stat
import sys

repository, codex_home, project, *outputs = map(Path, sys.argv[1:])
if len(outputs) != 4 or len({str(path) for path in outputs}) != 4:
    raise SystemExit(65)

def existing_directory(path: Path) -> Path:
    if not path.is_absolute() or path.is_symlink():
        raise SystemExit(65)
    resolved = path.resolve(strict=True)
    if not stat.S_ISDIR(resolved.lstat().st_mode):
        raise SystemExit(65)
    return resolved

repository = existing_directory(repository)
codex_home = existing_directory(codex_home)
project = existing_directory(project)
if codex_home == project or codex_home in project.parents or project in codex_home.parents:
    raise SystemExit(65)

def tree_records(root: Path):
    if root.is_symlink() or not root.is_dir():
        raise SystemExit(65)
    records = {}
    for path in sorted(root.rglob("*"), key=lambda item: item.relative_to(root).as_posix().encode("utf-8")):
        metadata = path.lstat()
        relative = path.relative_to(root).as_posix()
        if stat.S_ISLNK(metadata.st_mode):
            raise SystemExit(65)
        if stat.S_ISDIR(metadata.st_mode):
            records[relative] = ("D", stat.S_IMODE(metadata.st_mode), "-")
        elif stat.S_ISREG(metadata.st_mode):
            records[relative] = (
                "F",
                stat.S_IMODE(metadata.st_mode),
                hashlib.sha256(path.read_bytes()).hexdigest(),
            )
        else:
            raise SystemExit(65)
    return records

for skill_name in ("pm-workflow-modes", "spec-kit-router"):
    trusted = repository / "skills" / skill_name
    installed = codex_home / "skills" / skill_name
    if tree_records(trusted) != tree_records(installed):
        raise SystemExit(65)
trusted_agents = (repository / "examples" / "AGENTS.spec-kit-pm-workflow.md").read_bytes()
installed_agents = codex_home / "AGENTS.md"
if installed_agents.is_symlink() or installed_agents.read_bytes() != trusted_agents:
    raise SystemExit(65)
trusted_project_agents = (repository / "examples" / "acceptance-project-AGENTS.md").read_bytes()
project_agents = project / "AGENTS.md"
if project_agents.is_symlink() or project_agents.read_bytes() != trusted_project_agents:
    raise SystemExit(65)
probe = codex_home / "acceptance" / "acceptance_probe.py"
if probe.parent.is_symlink() or probe.is_symlink() or probe.read_bytes() != (repository / "scripts" / "acceptance_probe.py").read_bytes():
    raise SystemExit(65)
if probe.lstat().st_mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH):
    raise SystemExit(65)
if probe.parent.lstat().st_mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH):
    raise SystemExit(65)

parents = []
for output in outputs:
    if not output.is_absolute():
        raise SystemExit(65)
    try:
        output.lstat()
    except FileNotFoundError:
        pass
    else:
        raise SystemExit(65)
    parent = existing_directory(output.parent)
    parents.append(parent)
    if output.parent != parent:
        raise SystemExit(65)

runner = parents[0]
if any(parent != runner for parent in parents):
    raise SystemExit(65)
runner_mode = stat.S_IMODE(runner.lstat().st_mode)
if runner_mode != 0o700 or runner.lstat().st_uid != os.getuid():
    raise SystemExit(65)
if runner == repository or repository in runner.parents or runner in repository.parents:
    raise SystemExit(65)
if runner in codex_home.parents or runner in project.parents or runner in {codex_home, project}:
    raise SystemExit(65)
PY

"$PYTHON_BIN" "$SCRIPT_DIR/build_acceptance_input.py" \
  --case "$CASE_NAME" \
  --prompts "$REPOSITORY_ROOT/examples/acceptance-prompts/README.md" \
  --output "$CASE_STDIN"
[[ -f "$CASE_STDIN" && ! -L "$CASE_STDIN" ]]
[[ $(stat -f '%Lp' "$CASE_STDIN" 2>/dev/null || stat -c '%a' "$CASE_STDIN") == 600 ]]

# Noclobber makes both redirections and the exit-status write O_EXCL. The
# surrounding shell keeps umask 077 for mode 0600 outputs; only the Codex child
# receives umask 022 so Router-created pinned directories retain mode 0755.
set -C
set +e
(
  umask 022
  CODEX_HOME="$ISOLATED_CODEX_HOME" \
  HOME="$ISOLATED_CODEX_HOME" \
  USER="codex-acceptance" \
  LOGNAME="codex-acceptance" \
  ACCEPTANCE_CODEX_HOME="$ISOLATED_CODEX_HOME" \
  ACCEPTANCE_PROJECT_ROOT="$ACCEPTANCE_PROJECT_ROOT" \
  "$CODEX_BIN" exec --json --ephemeral --strict-config \
    --ignore-user-config --ignore-rules \
    -c 'approval_policy="never"' \
    -c 'sandbox_workspace_write.network_access=false' \
    -c allow_login_shell=false \
    -c 'web_search="disabled"' \
    -c features.multi_agent=false \
    -c features.remote_plugin=false \
    -c features.memories=false \
    -c features.hooks=false \
    -c 'shell_environment_policy.inherit="all"' \
    -c 'shell_environment_policy.ignore_default_excludes=false' \
    -c 'shell_environment_policy.include_only=["PATH","HOME","USER","LOGNAME","CODEX_HOME","ACCEPTANCE_CODEX_HOME","ACCEPTANCE_PROJECT_ROOT","LANG","LC_ALL","LC_CTYPE","TMPDIR"]' \
    --sandbox workspace-write -C "$ACCEPTANCE_PROJECT_ROOT" -
) < "$CASE_STDIN" > "$RAW_TRACE" 2> "$RUNNER_STDERR"
runner_status=$?
set -e
printf '%s\n' "$runner_status" > "$RUNNER_EXIT"
chmod 0600 "$RAW_TRACE" "$RUNNER_STDERR" "$RUNNER_EXIT"

# Pinned definition for shell-environment policy and login-shell control:
# https://github.com/openai/codex/blob/87db9bc18ba5bc82c1cb4e4381b44f693ee35623/codex-rs/protocol/src/config_types.rs
