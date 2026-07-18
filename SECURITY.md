# Security policy

## Supported versions

Before the first public release, only the current default branch is eligible
for security fixes. After releases begin, the repository's published release
notes identify supported versions.

## Responsible disclosure

Use GitHub private vulnerability reporting when it is available. Otherwise,
contact the repository owner through a non-public channel listed in the
repository profile. Allow maintainers time to confirm scope and coordinate a
fix before public disclosure.

## Do not include secrets

Do not open a public issue containing a secret, credential, token, private
marker, or sensitive project data. Do not attach private logs or unredacted
screenshots. Revoke exposed credentials through their provider and share only
the minimum redacted reproduction through the private reporting channel.

## Security boundaries

The installer changes only the two documented skill directories and never
edits `AGENTS.md` or project-generated artifacts. Reports involving symlink
handling, backup integrity, rollback, path traversal, command execution, or
unexpected external writes are in scope.

## Vendored assets

The pinned Spec Kit bundle retains upstream licensing and a hash-and-mode
manifest. Report provenance errors, hash mismatches, unexpected executable
modes, or divergence from the recorded upstream version privately. Vendored
content must be upgraded only through the documented complete-version process.
