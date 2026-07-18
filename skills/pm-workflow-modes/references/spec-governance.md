# Legacy Mode B Specification Governance

Use this reference only when `$spec-kit-router` classifies substantial Mode B work as `legacy / use-legacy`: root-level `specs/constitution.md` exists and `.specify` does not. Fresh and native projects use the native Spec Kit workflow instead.

## Native / Legacy Boundary

- `fresh`: delegate to `$spec-kit-router` and bootstrap native `.specify`.
- `native`: delegate to `$spec-kit-router` and resume the existing native feature.
- `legacy`: keep this custom `specs/constitution.md` contract, initializer, and validator.
- `partial` or `mixed`: block; do not auto-repair or auto-migrate.

The native `.specify/memory/constitution.md` and legacy `specs/constitution.md` authorities are **不得混用**. This reference does not authorize creating a legacy constitution in a native project.

## Authority

Resolve conflicts in this order:

```text
AGENTS.md > Constitution > spec.md > clarifications.md > plan.md > tasks.md
```

- Global and closer project-level `AGENTS.md` instructions remain authoritative.
- The Constitution records durable project principles and gates.
- `spec.md` owns product intent, scope, user stories, requirements, and measurable success criteria.
- `clarifications.md` records questions and resolutions; incorporate any intent-changing resolution into `spec.md`.
- `plan.md` explains the implementation approach without changing product intent.
- `tasks.md` decomposes the approved plan without widening it.

`analysis.md` is outside the authority chain. **analysis.md proves only structural coverage and never completion.** A validator pass does not prove semantic correctness, implementation, tests, or user acceptance.

## Artifact Contract

Keep one project Constitution and one directory per governed feature:

```text
specs/
├── constitution.md
└── <feature-slug>/
    ├── spec.md
    ├── clarifications.md
    ├── plan.md
    ├── tasks.md
    └── analysis.md
```

Copy source templates from `assets/mode-b-spec/`. Use `scripts/init_mode_b_spec.py` to scaffold the tree and `scripts/validate_mode_b_spec.py` to check its structural contract.

## Stable Line Forms

Keep identifiers stable and use these exact forms so later tooling can trace coverage:

```markdown
### US-001 User story title
- FR-001 [US-001] Functional requirement
- SC-001 [US-001] Measurable success criterion
- Q-001 [OPEN] Clarification question
- [ ] T001 [US-001] [FR-001] [IMPLEMENT] `src/example.py`
- [ ] T002 [US-001] [FR-001] [SC-001] [TEST] `tests/test_example.py::test_case`
```

Use `[RESOLVED]` only when a clarification includes its decision and any product-intent change has been folded back into `spec.md`. Keep evidence references non-empty and enclosed in backticks.

## Governed Flow

1. Complete the Mode B startup and impact framing.
2. Scaffold the Constitution and feature artifacts without overwriting existing artifacts.
3. Define user stories, functional requirements, measurable success criteria, boundaries, and open clarifications in `spec.md` and `clarifications.md`.
4. Resolve material clarifications, then produce a Constitution-checked `plan.md` and traceable `tasks.md`.
5. Run structural validation before implementation and after any governed-artifact change.
6. Implement through the applicable TDD/review workflow and collect fresh acceptance evidence.

If a higher-authority source conflicts with a lower one, stop at the conflict, update the lower artifact, and revalidate. Never use generated `analysis.md` as a completion claim.
