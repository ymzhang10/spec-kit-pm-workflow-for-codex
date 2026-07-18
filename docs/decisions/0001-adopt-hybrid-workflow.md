# ADR 0001: Adopt a Hybrid PM Control Plane and Native Spec Kit Engine

- Status: Accepted
- Date: 2026-07-17

## Context

Native Spec Kit provides a durable, portable specification lifecycle. The existing PM/Codex baseline provides task-mode selection, product framing, operational honesty, and compatibility with stronger local execution safeguards. They solve different layers of the problem.

## Decision

Use PM Workflow Modes as the task control plane. Use Spec Kit Router as the state gate that hands only substantial fresh/native Mode B work to the pinned native Spec Kit execution engine. Preserve legacy authority and block partial, mixed, or unsupported states. Integrate the orchestration layers; do not replace either system or mix specification authorities.

## Alternatives rejected

- Replace the PM/Codex baseline with Spec Kit: rejected because Spec Kit does not own every operational, privacy, rollback, or fresh-verification guard.
- Run both systems without routing: rejected because it creates competing specifications, plans, and implementation entrypoints.
- Force Spec Kit for every task: rejected because Mode A, Mode C, and small Mode B work do not justify the full artifact cost.
- Reimplement Spec Kit locally: rejected because it increases maintenance cost and loses upstream compatibility.

## Positive consequences

- Deep specification governance is applied when impact and risk justify it.
- Small and operational work remains lightweight.
- Native project artifacts remain portable and attributable to upstream Spec Kit.
- Existing authorization and completion-proof rules remain enforceable.

## Negative consequences

- Two skills, a pinned upstream bundle, and more documentation/tests must be maintained.
- Semantic task classification can still misroute edge cases.
- Upstream upgrades require provenance, behavior, and compatibility review.
- Legacy projects need an explicit migration decision rather than silent conversion.

## Safety invariants

- Native `.specify` and legacy `specs/constitution.md` never coexist as accepted authorities.
- Conditional automatic routing never expands authorization.
- Semantic or structural analysis never substitutes for implementation verification.
- Superpowers and personal project rules are compatible but not bundled.
