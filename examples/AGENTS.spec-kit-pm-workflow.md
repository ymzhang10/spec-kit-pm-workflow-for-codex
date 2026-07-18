## Workflow Mode Routing

- Use `$pm-workflow-modes` once for each new non-simple logical task that needs work-mode selection.
- Mode A runs and verifies existing operations or automations.
- Mode B frames goals, impact, roles, permissions, state, data boundaries, and acceptance.
- Mode C researches or evaluates sources, separates fact from inference, and reports comparison limits.
- Small explicit fixes may use the compact path after inspection.

## Spec Kit × PM Hybrid Workflow Routing

- For substantial Mode B product, process, or software construction（即“重大 Mode B”任务）, use `$spec-kit-router` after PM impact and state/acceptance framing; do not wait for the user to mention Spec Kit.
- Strong signals include multiple modules or user stories, roles or permissions, state transitions, data models or external contracts, external writeback, high rollback cost, or major restructuring.
- Mode A, Mode C, and small explicit Mode B fixes do not initialize `.specify`.
- Complete native projects resume; fresh projects bootstrap pinned native assets; legacy projects with only `specs/constitution.md` remain legacy.
- Native `.specify` and legacy `specs/constitution.md` are authorities that **不得混用**. States classified as `partial`, `mixed`, or `unsupported` block instead of being silently repaired or migrated.
- Conditional routing does not expand authorization（不扩大授权）for installation, authentication, payment, sensitive data, external writes, deployment, or irreversible changes.
