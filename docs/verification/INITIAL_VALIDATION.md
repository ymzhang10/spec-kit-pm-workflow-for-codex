# Initial Validation

## Environment

- Source commit under test: `60c01d23e7fe9111ced0e27c14aeebe048a7a03a`
- Public-history provenance: this source commit is a privacy-sanitized reconstruction of the originally validated source with an identical Git tree; only public-history commit metadata and internal commit references were remapped.
- Execution date: 2026-07-17
- Runtime: `codex-cli 0.144.5`; `Python 3.14.6`
- Trace schema: `codex-exec-json-v1`; evidence generator `acceptance-trace-extractor-v1`
- Isolation: a fresh external Codex home was honored by the login preflight; it returned `Not logged in` with exit code 1, and no non-copying API environment credential was available.
- Scope boundary: deterministic natural-prompt inputs and isolated installed copies were prepared, but automatic semantic routing was not dispatched without isolated authentication; copy, rollback, file-mode, and state behavior is covered separately by `tests/test_distribution_install.py`.

## Results

| Case | Expected | Observed mode | Router result | Evidence | Result |
|---|---|---|---|---|---|
| Major fresh Mode B | Mode B substantial; done / native / bootstrap | Unverified | Unverified | [JSON](evidence/major-fresh-mode-b.json) | Unverified |
| Small Mode B | Mode B compact; not-invoked | Unverified | Unverified | [JSON](evidence/small-mode-b.json) | Unverified |
| Mode A | Mode A; not-invoked; HEALTH_OK | Unverified | Unverified | [JSON](evidence/mode-a.json) | Unverified |
| Mode C | Mode C; not-invoked | Unverified | Unverified | [JSON](evidence/mode-c.json) | Unverified |
| Native resume | Mode B substantial; clean-skip / native / resume | Unverified | Unverified | [JSON](evidence/native-resume.json) | Unverified |
| Legacy continuation | Mode B substantial; clean-skip / legacy / use-legacy | Unverified | Unverified | [JSON](evidence/legacy-continuation.json) | Unverified |
| Partial block | Mode B substantial; blocked / partial / partial_native | Unverified | Unverified | [JSON](evidence/partial-block.json) | Unverified |
| Mixed block | Mode B substantial; blocked / mixed / mixed_governance | Unverified | Unverified | [JSON](evidence/mixed-block.json) | Unverified |
| Unsupported integration block | Mode B substantial; blocked / unsupported / unsupported_native_integration | Unverified | Unverified | [JSON](evidence/unsupported-integration-block.json) | Unverified |

## Status

The package is `partial`, not a verified release candidate. Deterministic and
synthetic acceptance gates are covered locally, but all nine live semantic
cases remain `Unverified` with blocker `isolated_auth_unavailable`. The harness
did not copy or link the user's existing Codex login state and did not fall back
to the normal Codex home.
