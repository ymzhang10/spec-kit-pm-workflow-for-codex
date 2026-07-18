#!/usr/bin/env bash
set -euo pipefail
set +x
set +a

PRIVATE_MARKER_INPUT="${PUBLIC_REPO_PRIVATE_MARKERS-}"
export -n PRIVATE_MARKER_INPUT
unset PUBLIC_REPO_PRIVATE_MARKERS

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONDONTWRITEBYTECODE=1

echo "[1/7] Repository tests"
python3 -m unittest discover -s tests -p 'test_*.py' -v

echo "[2/7] PM workflow skill tests"
python3 -m unittest discover -s skills/pm-workflow-modes/tests -p 'test_*.py' -v

echo "[3/7] Spec Kit router tests"
python3 -m unittest discover -s skills/spec-kit-router/tests -p 'test_*.py' -v

echo "[4/7] Shell syntax"
find scripts skills/spec-kit-router/assets/spec-kit-0.12.16/project/.specify/scripts/bash \
  -type f -name '*.sh' \
  -exec bash -c '
    for script do
      bash -n "$script" || exit
    done
  ' bash {} +

echo "[5/7] Supplemental Codex compatibility validation"
QUICK_VALIDATE="${CODEX_HOME:-$HOME/.codex}/skills/.system/skill-creator/scripts/quick_validate.py"
if [[ -f "$QUICK_VALIDATE" ]]; then
  python3 "$QUICK_VALIDATE" skills/pm-workflow-modes
  python3 "$QUICK_VALIDATE" skills/spec-kit-router
  echo "SUPPLEMENTAL_CODEX_VALIDATION=passed"
else
  echo "SUPPLEMENTAL_CODEX_VALIDATION=not-run (quick_validate.py not installed)"
fi

echo "[6/7] Public repository safety"
# Stream markers to scripts/validate_public_repo.py so they never enter an
# operating-system argument vector or a shell temporary file.
printf '%s' "$PRIVATE_MARKER_INPUT" | python3 -c '
import sys

from scripts import validate_public_repo


marker_payload = sys.stdin.read()
private_markers = [marker for marker in marker_payload.split(",") if marker]
validator_argv = ["--root", sys.argv[1]]
for private_marker in private_markers:
    validator_argv.extend(("--forbid-marker", private_marker))
validator_return_code = validate_public_repo.main(validator_argv)
if validator_return_code == 0:
    if private_markers:
        print(f"PRIVATE_MARKER_SCAN=passed count={len(private_markers)}")
    else:
        print("PRIVATE_MARKER_SCAN=not-run")
raise SystemExit(validator_return_code)
' "$ROOT"
PRIVATE_MARKER_INPUT=

echo "[7/7] Git whitespace"
git diff --check
git diff --cached --check

echo "VALIDATION_OK"
