# Contributing

## Scope

Contributions should preserve the two-layer boundary: workflow-mode guidance
classifies work, while the router enters or resumes Spec Kit only for qualifying
Mode B projects. Keep operational behavior fail-closed and avoid unrelated
rewrites.

## Development setup

Use a local checkout on a task branch. Inspect repository and project-level
instructions before editing, retain upstream notices, and do not use real
secrets or sensitive project data in fixtures.

## Run validation

Run the complete repository gate before requesting review:

```bash
bash scripts/validate.sh
```

Include the observed command and result in the pull request. A missing,
skipped, partial, or stale validation result is not a pass.

## Upstream asset policy

Do not edit inside the vendored Spec Kit bundle. Changes are allowed only
through the documented upstream-version update in `docs/MIGRATION.md`, using a
clean source checkout, a new complete versioned directory, preserved license,
updated notices and manifest, and fully verified hashes and file modes.

## Documentation evidence labels

Comparison and compatibility claims must identify their evidence class as
`Observed`, `Assessment`, `Policy`, or `Unverified`. Keep direct evidence
separate from interpretation. Time-sensitive claims require a dated official
source check; if that check cannot be completed, use `Unverified`.

## Pull requests

Keep each pull request focused. Describe the user-facing change, affected
contracts, rollback implications, and complete validation evidence. Review the
outgoing commit range for secrets, PII, private markers, large files, unrelated
changes, and license drift before publication.
