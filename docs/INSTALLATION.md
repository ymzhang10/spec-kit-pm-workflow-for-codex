# Installation and rollback

The installer replaces only the `pm-workflow-modes` and `spec-kit-router`
skill directories. It never edits `AGENTS.md`, initializes Git, creates a
remote, pushes a commit, or changes project-local `.specify`, `.agents`, or
`specs/` content.

## Requirements

- Bash 3 or newer.
- `rsync`, `mktemp`, and standard POSIX file utilities.
- A local checkout of this repository and write access to `CODEX_HOME`.

## Validate before installing

From the repository root, run the complete local validation before changing an
installation:

```bash
bash scripts/validate.sh
```

Do not install from an unvalidated checkout. The validation script is part of
the release gate and must pass before installation.

## Back up existing skill installs

The installer creates a private, unique backup root under
`$CODEX_HOME/backups`, records whether each destination existed, and moves both
existing skill directories into that backup before copying either replacement.
Each copy therefore begins with a destination that does not exist; `rsync` does
not merge new files with stale files. Never delete a prior installation before
its backup is verified, and never use `rsync` into an existing same-named
destination.

Before creating managed subdirectories, the installer explicitly rejects a
symlinked `CODEX_HOME`, `skills`, or `backups` path. It also rejects symlinked
skill targets. After both prior skill directories are safely backed up, it
atomically reserves each absent target with `mkdir` and copies only into that
new empty directory. Every guard and critical mutation has an explicit failure
branch; the script does not depend on `set -e` to enforce a safety check.
Only `.backup-complete-*`, written after a successful move and verified
postconditions, makes a backup persistently and generally authoritative during
rollback. Immediately after `mv` returns success, the running installer keeps
a non-persistent transition state for that exact skill name. Before the
complete marker exists, recovery may use that state only when the backup is a
normal directory and the target is absent or a normal directory that clearly
reappeared after the successful move. Any other transition blocks with exit 70
and preserves both sides.

The installer also records the exact skill name whose backup move is currently
in progress before invoking `mv`. If INT or TERM runs rollback before the move
result handler, that state is ambiguous and blocks with exit 70 unless the same
name already has complete or current-process success evidence. On `mv` success,
the installer sets current-process success before clearing in-progress; on
failure, it sets the failed-move ambiguity state before clearing in-progress.
This ordering closes the signal window without downgrading a proven successful
move.

If `mv` returns nonzero, the transition state is never set. When the untouched
original appears to remain a normal directory, the installer preserves it in
place and best-effort moves any partial backup path to `failed-backup-*`.
However, a failed `mv` may already have changed either side, so that appearance
never proves a successful rollback: every nonzero backup move is marked
ambiguous and ends with blocked exit 70, even if isolation succeeds. Isolation
failure also blocks and preserves the remaining evidence. When both the
authoritative marker and transition state are absent and the target is also
absent, the installer likewise returns blocked exit 70 and leaves any
backup-root path untouched for manual recovery. Directory appearance alone
never authorizes restoration.

On success, retain the exact output line:

```text
BACKUP_ROOT=<unique local backup directory>
```

Record the actual `BACKUP_ROOT` value in the operator handoff. Any backup or
copy failure triggers the installer's tested rollback path.

## Back up AGENTS.md

The installer does not read or change `AGENTS.md`. If a global file exists,
back it up separately before the manual merge:

```bash
CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
cp -p "$CODEX_HOME/AGENTS.md" \
  "$CODEX_HOME/AGENTS.md.backup-$(date +%Y%m%d%H%M%S)"
```

Verify that the timestamped `AGENTS.md.backup` file exists before continuing.

## Install both skills

Run from the repository root:

```bash
CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
bash scripts/validate.sh
bash scripts/install.sh --codex-home "$CODEX_HOME"
```

Success prints `INSTALL_STATUS=done` followed by `BACKUP_ROOT=...`. Treat any
other status as a failed installation and preserve the backup directory for
diagnosis and recovery.

## Merge the activation snippet

**Merge `examples/AGENTS.spec-kit-pm-workflow.md`; do not overwrite the user's AGENTS.md.**

Review the snippet and the existing file side by side, then manually merge the
workflow-routing section. Preserve all user, privacy, security, backup, and
closer project-level instructions. The installer deliberately performs no
automatic merge.

## Refresh Codex discovery

Start a new Codex task or use the normal local skill-discovery refresh for the
installed Codex version. Confirm that both `$pm-workflow-modes` and
`$spec-kit-router` are visible before relying on routing.

## Smoke test

In a disposable directory, ask Codex to classify a simple Mode A request and a
substantial Mode B request. Confirm that Mode A does not enter Spec Kit and
that the router reports an explicit route status for Mode B. Do not use the
smoke test on a directory containing sensitive or irreplaceable work.

## Disable or uninstall

Disable the integration by moving both installed skill directories into a
user-chosen local backup directory. Do not delete them until the move and
fallback behavior are verified. Disabling skills must not delete or rewrite
project-generated `.specify`, `.agents`, or `specs/` directories.

## Restore

If a later smoke test fails, move the new `pm-workflow-modes` and
`spec-kit-router` directories aside. For each skill that existed before the
install, move its same-named directory from the recorded `BACKUP_ROOT` back
into `$CODEX_HOME/skills`. If the manual activation merge must also be undone,
restore the timestamped `AGENTS.md.backup` made before the merge. Verify the
restored files before removing any failed-new or backup directory.
