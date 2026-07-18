# Structural Coverage Analysis: {{FEATURE}}

analysis.md proves only structural coverage and never completion.

## Identifier Coverage

| Identifier | Defined in | Referenced by | Structural result |
|---|---|---|---|
| US-001 | spec.md | FR-001, SC-001, T001, T002, T003 | covered |

## Clarification Coverage

| Question | Status | Affected IDs | Structural result |
|---|---|---|---|
| Q-001 | OPEN | US-001, FR-001, SC-001 | blocks readiness |

## Evidence Coverage

| Requirement / criterion | Task | Evidence reference | Structural result |
|---|---|---|---|
| FR-001 / SC-001 | T002 | `tests/test_example.py::test_case` | mapped |

Validator output and this analysis do not prove semantic correctness, implementation, test success, or user acceptance.
