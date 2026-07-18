# Product / Prototype Workflow

Use this reference for Mode B tasks.

## Path Selection

Use the compact path only for a single explicit local fix that does not involve multiple modules or user stories, roles or permissions, state transitions, data models or contracts, external writeback, or high rollback cost.

For substantial Mode B work, complete the startup, impact, state, and acceptance framing below, then use `$spec-kit-router`. A fresh or native project follows its native `.specify` workflow; a legacy project with `specs/constitution.md` and no `.specify` reads `spec-governance.md`. Persist the selected governed artifacts before implementation; user approval allows work to continue but does not remove this framing.

## Startup Table

Produce this before substantial product, page, workflow, permission, or state changes.

| Field | Required content |
|---|---|
| Business goal | What problem this page/tool/workflow solves |
| Audience / roles | Who uses it and who only reviews or administers |
| Core path | Main happy path from entry to completion |
| State model | Object states and transition triggers |
| Permissions | What each role can see and do |
| Data boundary | Mock, local file, database, remote API, writeback, or external publish |
| Non-goals | What this version deliberately will not do |
| Acceptance evidence | Build, tests, screenshot, route, data sample, export, or human confirmation |

## Impact Table

Use this before large edits. Keep it compact and concrete.

| Role | Page / module | Path | Change | Data / state impact | Risk | Needs confirmation |
|---|---|---|---|---|---|---|

If the user already gave explicit approval to implement, include this table in the plan or progress note and continue. If UI hierarchy, workflow state, permissions, or real-data writes are ambiguous, stop for confirmation.

## State Machine Table

Use this for approval, registration, reimbursement, task, health-record, course, or any object lifecycle.

| State | Entry condition | Visible to | Allowed actions | Next state | Exception / rollback |
|---|---|---|---|---|---|

Do not design pages first when the state machine is the real source of complexity.

## Product Acceptance Table

Add these checks to the normal engineering verification.

| Dimension | Check |
|---|---|
| Roles | Role names, duties, menus, and entry points are correct |
| Permissions | Visible, editable, disabled, and forbidden actions are distinct |
| State | Labels, transitions, terminal states, and rollback paths are covered |
| Fields | Names, required/optional rules, defaults, and formats are correct |
| Exceptions | Empty, error, timeout, duplicate, and no-permission cases exist where relevant |
| Paths | Demo route, page route, and key entry points are documented |
| Mock / data | Positive, branch, and exception samples are available |
| Build / render | Build, test, screenshot, or visual QA evidence is reported |

## Delivery Assets

For reusable prototypes or tools, add or update only the assets that fit the project:

- `README.md`: start command, demo path, accounts/data, known limits.
- `PRD.md` or `需求说明.md`: background, roles, process, state, permission, fields.
- `CHECKLIST.md`: acceptance checks.
- `CHANGELOG.md`: user-visible changes.
- `prompts/` or `Prompt-Library.md`: reusable prompts.
- Skill or SOP draft when the same workflow has repeated enough to justify reuse.

Do not force these files into tiny one-off fixes.

For fresh or native substantial Mode B work, use the project-local native Spec Kit artifacts selected by `$spec-kit-router`. For legacy substantial Mode B work, the governed `specs/` artifact set replaces ad hoc PRD, plan, and checklist variants; keep the exact filenames and machine-readable line forms defined in `spec-governance.md` so the scaffold and validator can consume them. Native and legacy artifacts are **不得混用**.
