---
name: pm-workflow-modes
description: PM-style workflow mode routing and Mode B specification governance for Codex tasks. Use when a request needs choosing among operation/automation execution, product/page/process prototype work, or research/report evaluation; when building or modifying pages, workflows, roles, permissions, state transitions, demos, PRDs, acceptance criteria, impact tables, Prompt Libraries, CHECKLISTs, or project SOPs; or when substantial Mode B work must delegate to the conditional native Spec Kit router while existing legacy specs continue safely.
---

# PM Workflow Modes

Use this skill to choose the right working mode before acting, then produce the right planning, implementation, or report artifacts.
In Spec Kit × PM Workflow for Codex, this skill is the outer task control plane; it decides when substantial Mode B work should delegate to `$spec-kit-router`.

## Mode Decision

Read `references/mode-routing.md` when the task type is unclear, mixed, sensitive, or asks for workflow selection.

- Mode A: Operation / automation tasks. Run the real workflow when safe, verify concrete outputs, and report exact status.
- Mode B: Product / page / process prototype tasks. Clarify goal, roles, state, permissions, data boundary, impact, and acceptance before substantial implementation.
- Mode C: Research / evaluation / report tasks. Read source material, define comparison baseline, distinguish fact from inference, and include before/after or current/gap/recommendation tables.

If a task matches multiple modes, use the safety and privacy rules first, then combine modes in execution order. For example, a product research task starts in Mode C and may produce a Mode B implementation plan.

## Required References

- Read `references/product-prototype.md` for Mode B tasks, especially UI/workflow/permission/state changes.
- For substantial Mode B work, use `$spec-kit-router` after the startup and impact framing. It decides whether to bootstrap/resume native `.specify`, preserve legacy governance, or block a mixed/partial state.
- Read `references/spec-governance.md` only when `$spec-kit-router` returns `legacy / use-legacy`. Preserve its authority order and artifact contract.
- Read `references/research-report.md` for Mode C tasks, especially document/project research reports.
- Keep Mode A aligned with applicable AGENTS.md rules: real workflow first when safe, exact errors, no secret leakage, and honest `done / partial / clean-skip / blocked` outcomes.

## Legacy Mode B Specification Tools

- Use `scripts/init_mode_b_spec.py` only for a legacy project with `specs/constitution.md` and no `.specify`.
- Use `scripts/validate_mode_b_spec.py` to check legacy structural coverage before implementation and again after artifact changes.
- Treat validator success as structural evidence only. Use normal TDD, review, and fresh verification to prove implementation completion.

## Output Discipline

- Do not turn substantial product/process work into code edits before completing its impact, state/acceptance, and specification-governance framing. A single explicit local fix may use the compact path defined in `references/mode-routing.md`.
- Never initialize legacy `specs/constitution.md` beside native `.specify`; mixed governance is blocked rather than auto-migrated.
- Do not replace real verification with a demo for operational tasks.
- Do not create GitHub backups for sensitive material unless the user explicitly confirms it.
- When a repeated workflow appears for the third time, suggest turning the checklist or prompt pattern into a skill, project SOP, or Prompt Library.
