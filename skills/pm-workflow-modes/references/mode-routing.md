# Mode Routing

Use this reference to choose how Codex should work before detailed planning or implementation.

## Mode A: Operation / Automation

Use Mode A when the user asks to run, verify, repair, refresh, send, import, export, back up, migrate, check, or operate an existing workflow.

Examples: scheduled data refresh or daily reporting automation, invoice import/export, local backup/restore, migration checks, draft dry-runs.

Default behavior:

- Inspect current files and configuration before changing anything.
- Run the real workflow when it is safe and available.
- Verify the artifact or external effect expected by the workflow, not just exit code `0`.
- Report exact file paths, commands, important timestamps, concise errors, and final status.
- Preserve privacy and secret redaction rules.
- Use `done`, `partial`, `clean-skip`, `blocked`, or `not-done` honestly.

Do not use a mock demo as proof for Mode A unless the user explicitly asks for a simulation.

## Mode B: Product / Page / Process Prototype

Use Mode B when the task involves any of these:

- New or changed app/page/workbench/dashboard/prototype.
- Roles, permissions, menus, tabs, drawers, forms, tables, or UI structure.
- Approval, registration, reimbursement, task, health-record, course, or other stateful workflow.
- PRD, Demo, Mock account/data, CHECKLIST, Prompt Library, or product acceptance criteria.

Examples: registration approval page, health-record workbench, reimbursement dashboard, course activity management prototype.

Default behavior:

- Compact path: a single explicit local fix may be implemented directly after inspecting context when none of the substantial signals below apply.
- Substantial path: first produce a compact impact table and state/acceptance framing, then use `$spec-kit-router` before implementation.
- For flow-heavy work, define the state machine before page layout.
- Separate Mock, local files, database, remote API, and writeback boundaries.
- Include product acceptance checks in addition to build/test/screenshot verification.

Consider Mode B work substantial when the combined impact, dependencies, and risk make governed artifacts valuable. Strong signals include:

- Multiple modules or user stories are changing together.
- Roles or permissions are introduced or changed.
- State transitions are introduced or changed.
- Data models or contracts are introduced or changed.
- External writeback is introduced or changed.
- The change has high rollback cost.

Do not classify from any one signal alone. A single local bug can mention a role, permission, state, or contract and still use the compact path when its behavior is explicit, its impact is contained, and rollback is cheap. Multiple reinforcing signals or one genuinely high-impact boundary justify the substantial path. User approval to implement does not remove the substantial-path artifact and acceptance requirements.

### Substantial Mode B specification route

After the impact and state/acceptance framing, delegate project-state handling to `$spec-kit-router`:

- `fresh`: bootstrap pinned native GitHub Spec Kit and start its constitution flow;
- `native`: resume the existing `.specify` feature at its first unfinished stage;
- `legacy`: when `specs/constitution.md` exists without `.specify`, continue with `spec-governance.md` and the existing custom validator;
- `partial` or `mixed`: block and report the conflicting paths; do not repair, migrate, or choose an authority silently.

Native and legacy specification systems **不得混用**. This delegation selects the specification system; it does not remove design approval, sensitive-data, or external-write gates.

## Mode C: Research / Evaluation / Report

Use Mode C when the user asks to research, evaluate, compare, audit, analyze, review a document/project/tool, or produce a detailed report.

Examples: study a clipped Markdown document, evaluate a GitHub project, compare current workflow with a proposed method.

Default behavior:

- Read source material directly before conclusions.
- Define comparison baseline and evaluation criteria.
- Separate observed facts, inferences, risks, and recommendations.
- Include a before/after, current/gap/recommendation, or option comparison table when the task asks for improvements.
- State verification limits when evidence is stale, unavailable, or not executed.

## Conflict Rules

- Privacy and safety override all modes.
- Existing project-level `AGENTS.md` overrides global mode defaults.
- Explicit user instruction overrides default mode choice unless it conflicts with privacy, secrets, or destructive operations.
- If a request combines research and implementation, start with Mode C to ground the decision, then use Mode B or Mode A for execution.
- If a product prototype touches real medical, financial, child/student, account, reimbursement, chat, or PII data, keep local-only by default and avoid GitHub backup or public demo assumptions.

## Ask Only When Needed

Ask the user only when the answer changes implementation materially and cannot be discovered locally. Useful questions include:

- Whether a product task should be Mock-only or touch real data.
- Whether a substantial product/process change is approved after the impact table.
- Whether sensitive material may be backed up or published externally.
- Which audience the research report is for when that changes tone, depth, or format.
