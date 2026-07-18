#!/usr/bin/env bash
set -euo pipefail
umask 077

if ! ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; then
  echo "INSTALL_STATUS=blocked reason=source_root_unavailable" >&2
  exit 70
fi
CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
if [[ ${1:-} == "--codex-home" && $# -eq 2 ]]; then
  CODEX_HOME=$2
elif [[ $# -ne 0 ]]; then
  echo "usage: install.sh [--codex-home PATH]" >&2
  exit 64
fi

NAMES="pm-workflow-modes spec-kit-router"

path_present() {
  if [[ -e "$1" || -L "$1" ]]; then
    return 0
  fi
  return 1
}

block_before_backup() {
  reason=$1
  status=${2:-73}
  echo "INSTALL_STATUS=blocked reason=$reason" >&2
  exit "$status"
}

for name in $NAMES; do
  if [[ ! -f "$ROOT/skills/$name/SKILL.md" ]]; then
    block_before_backup "source_skill_invalid" 66
  fi
done

if [[ -L "$CODEX_HOME" ]]; then
  block_before_backup "codex_home_symlink"
fi
if [[ -e "$CODEX_HOME" && ! -d "$CODEX_HOME" ]]; then
  block_before_backup "codex_home_not_directory"
fi
if [[ ! -e "$CODEX_HOME" ]]; then
  mkdir -p "$CODEX_HOME" || {
    status=$?
    block_before_backup "codex_home_create_failed" "$status"
  }
fi
if [[ -L "$CODEX_HOME" || ! -d "$CODEX_HOME" ]]; then
  block_before_backup "codex_home_postcheck_failed"
fi

for path in "$CODEX_HOME/skills" "$CODEX_HOME/backups"; do
  if [[ -L "$path" ]]; then
    block_before_backup "managed_path_symlink"
  fi
  if [[ -e "$path" && ! -d "$path" ]]; then
    block_before_backup "managed_path_not_directory"
  fi
done
for path in "$CODEX_HOME/skills" "$CODEX_HOME/backups"; do
  if [[ ! -e "$path" ]]; then
    mkdir "$path" || {
      status=$?
      block_before_backup "managed_path_create_failed" "$status"
    }
  fi
  if [[ -L "$path" || ! -d "$path" ]]; then
    block_before_backup "managed_path_postcheck_failed"
  fi
done

for name in $NAMES; do
  target="$CODEX_HOME/skills/$name"
  if [[ -L "$target" ]]; then
    block_before_backup "skill_target_symlink"
  fi
  if [[ -e "$target" && ! -d "$target" ]]; then
    block_before_backup "skill_target_not_directory"
  fi
done

if ! BACKUP_ROOT="$(mktemp -d "$CODEX_HOME/backups/spec-kit-pm-workflow-XXXXXXXX")"; then
  block_before_backup "backup_root_create_failed" 73
fi
if [[ -L "$BACKUP_ROOT" || ! -d "$BACKUP_ROOT" ]]; then
  block_before_backup "backup_root_postcheck_failed" 73
fi
CURRENT_BACKUP_MOVE_SUCCEEDED_NAME=""
AMBIGUOUS_BACKUP_MOVE_FAILURE_NAME=""
BACKUP_MOVE_IN_PROGRESS_NAME=""

rollback() {
  status=${1:-1}
  trap - ERR INT TERM
  set +e
  if [[ $status -eq 0 ]]; then
    status=1
  fi
  rollback_failed=0
  for name in $NAMES; do
    target="$CODEX_HOME/skills/$name"
    backup="$BACKUP_ROOT/$name"
    failed_new="$BACKUP_ROOT/failed-new-$name"
    failed_backup="$BACKUP_ROOT/failed-backup-$name"
    if [[ -f "$BACKUP_ROOT/.had-$name" ]]; then
      if [[ -f "$BACKUP_ROOT/.backup-complete-$name" ]]; then
        if ! path_present "$backup"; then
          rollback_failed=1
          continue
        fi
        if [[ -L "$backup" || ! -d "$backup" ]]; then
          rollback_failed=1
          continue
        fi
        if path_present "$target"; then
          if path_present "$failed_new"; then
            rollback_failed=1
            continue
          fi
          if ! mv "$target" "$failed_new"; then
            rollback_failed=1
            continue
          fi
          if path_present "$target" || ! path_present "$failed_new"; then
            rollback_failed=1
            continue
          fi
        fi
        if [[ ! -e "$target" && -e "$backup" ]] && [[ ! -L "$target" ]]; then
          if ! mv "$backup" "$target"; then
            rollback_failed=1
            continue
          fi
          if [[ -L "$target" || ! -d "$target" ]]; then
            rollback_failed=1
          fi
          if path_present "$backup"; then
            rollback_failed=1
          fi
        else
          rollback_failed=1
        fi
      elif [[ "$CURRENT_BACKUP_MOVE_SUCCEEDED_NAME" == "$name" ]]; then
        # This process observed mv return success for this exact name, but the
        # complete postcondition marker was not written. This in-memory state
        # is transitional evidence, not persistent or general authority.
        if ! path_present "$backup"; then
          rollback_failed=1
          continue
        fi
        if [[ -L "$backup" || ! -d "$backup" ]]; then
          rollback_failed=1
          continue
        fi
        if path_present "$target"; then
          if [[ -L "$target" || ! -d "$target" ]]; then
            rollback_failed=1
            continue
          fi
          if path_present "$failed_new"; then
            rollback_failed=1
            continue
          fi
          if ! mv "$target" "$failed_new"; then
            rollback_failed=1
            continue
          fi
          if path_present "$target" || ! path_present "$failed_new"; then
            rollback_failed=1
            continue
          fi
        fi
        if [[ ! -e "$target" && -e "$backup" ]] && [[ ! -L "$target" ]]; then
          if ! mv "$backup" "$target"; then
            rollback_failed=1
            continue
          fi
          if [[ -L "$target" || ! -d "$target" ]]; then
            rollback_failed=1
          fi
          if path_present "$backup"; then
            rollback_failed=1
          fi
        else
          rollback_failed=1
        fi
      elif [[ -d "$target" && ! -L "$target" ]]; then
        if path_present "$backup"; then
          if path_present "$failed_backup"; then
            rollback_failed=1
            continue
          fi
          if ! mv "$backup" "$failed_backup"; then
            rollback_failed=1
            continue
          fi
          if path_present "$backup" || ! path_present "$failed_backup"; then
            rollback_failed=1
          fi
        fi
        if [[ -L "$target" || ! -d "$target" ]]; then
          rollback_failed=1
        fi
      else
        # With no complete marker and no in-process successful-move state,
        # an absent target plus any backup-shaped path is ambiguous. Preserve
        # the backup-root evidence and block instead of restoring by appearance.
        rollback_failed=1
      fi
      if [[ "$AMBIGUOUS_BACKUP_MOVE_FAILURE_NAME" == "$name" ]]; then
        # A nonzero backup mv can have changed either side before failing.
        # Best-effort isolation above is useful evidence preservation, but it
        # can never prove that the active target is still the original.
        rollback_failed=1
      fi
      if [[ "$BACKUP_MOVE_IN_PROGRESS_NAME" == "$name" \
        && "$CURRENT_BACKUP_MOVE_SUCCEEDED_NAME" != "$name" \
        && ! -f "$BACKUP_ROOT/.backup-complete-$name" ]]; then
        # A signal can run this trap before the mv failure handler records its
        # status. Without complete or current-success evidence, the move may
        # have changed either side and must remain blocked.
        rollback_failed=1
      fi
    elif [[ -f "$BACKUP_ROOT/.absent-$name" ]] && path_present "$target"; then
      if ! mv "$target" "$failed_new"; then
        rollback_failed=1
      elif path_present "$target"; then
        rollback_failed=1
      fi
    fi
  done
  if [[ $rollback_failed -ne 0 ]]; then
    echo "INSTALL_STATUS=blocked rollback_failed BACKUP_ROOT=$BACKUP_ROOT" >&2
    exit 70
  fi
  echo "INSTALL_STATUS=rolled-back BACKUP_ROOT=$BACKUP_ROOT" >&2
  exit "$status"
}
trap 'rollback $?' ERR
trap 'rollback 130' INT
trap 'rollback 143' TERM

for name in $NAMES; do
  target="$CODEX_HOME/skills/$name"
  if [[ -L "$target" ]]; then
    rollback 73
  fi
  if [[ -e "$target" && ! -d "$target" ]]; then
    rollback 73
  fi
  if [[ -e "$target" ]]; then
    touch "$BACKUP_ROOT/.had-$name" || {
      status=$?
      rollback "$status"
    }
  else
    touch "$BACKUP_ROOT/.absent-$name" || {
      status=$?
      rollback "$status"
    }
  fi
done

for name in $NAMES; do
  target="$CODEX_HOME/skills/$name"
  backup="$BACKUP_ROOT/$name"
  if [[ -f "$BACKUP_ROOT/.had-$name" ]]; then
    if [[ -L "$target" || ! -d "$target" ]] || path_present "$backup"; then
      rollback 73
    fi
    BACKUP_MOVE_IN_PROGRESS_NAME=$name
    mv "$target" "$backup" || {
      status=$?
      AMBIGUOUS_BACKUP_MOVE_FAILURE_NAME=$name
      BACKUP_MOVE_IN_PROGRESS_NAME=""
      rollback "$status"
    }
    CURRENT_BACKUP_MOVE_SUCCEEDED_NAME=$name
    BACKUP_MOVE_IN_PROGRESS_NAME=""
    if ! [[ ! -e "$target" ]] || [[ -L "$target" ]]; then
      rollback 73
    fi
    if [[ -L "$backup" || ! -d "$backup" ]]; then
      rollback 73
    fi
    touch "$BACKUP_ROOT/.backup-complete-$name" || {
      status=$?
      rollback "$status"
    }
    CURRENT_BACKUP_MOVE_SUCCEEDED_NAME=""
  fi
done

for name in $NAMES; do
  source="$ROOT/skills/$name"
  target="$CODEX_HOME/skills/$name"
  if ! [[ ! -e "$target" ]] || [[ -L "$target" ]]; then
    rollback 73
  fi
  mkdir "$target" || {
    status=$?
    rollback "$status"
  }
  if [[ -L "$target" || ! -d "$target" ]]; then
    rollback 73
  fi
  rsync -a "$source/" "$target/" || {
    status=$?
    rollback "$status"
  }
  if [[ -L "$target" || ! -d "$target" || ! -f "$target/SKILL.md" ]]; then
    rollback 73
  fi
done

trap - ERR INT TERM
echo "INSTALL_STATUS=done"
echo "BACKUP_ROOT=$BACKUP_ROOT"
