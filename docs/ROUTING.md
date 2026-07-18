# Routing Reference

## Task-mode decision

Route the logical task before inspecting Spec Kit state:

| Task kind | Route | Router invoked? |
|---|---|---|
| Existing operation or automation | Mode A: run safely and verify the observed result | No |
| Research, comparison, evaluation, or report | Mode C: source-backed, fact/inference separated, read-only by default | No |
| Explicit low-risk local product/process fix | Small Mode B compact path after necessary impact and acceptance framing | No |
| Substantial product, process, or software construction | Substantial Mode B | Yes |

Many steps do not turn Mode A into Mode B. A long report does not turn Mode C into Mode B. Existing `.specify` files do not force a small task through the complete native lifecycle. If Mode C becomes substantial implementation, route again at that implementation boundary.

## Substantial Mode B signals

Use combined impact, dependency, and risk rather than a single keyword. Strong signals include:

- multiple independent user stories, modules, layers, or systems;
- roles, permissions, approval, tenant, or audit boundaries;
- state machines, lifecycle transitions, migration, persistence, or rollback;
- data models, APIs, external contracts, import/export, or writeback;
- high rollback cost, staged release, or multiple acceptance scenarios;
- a new product, system, workflow, or major restructuring.

A single behavior, local styling change, or bounded bug with easy rollback normally stays on the compact path.

## Project-state decision

Inspect project state only after substantial Mode B is selected:

| State | Recognition | Stable result | Required route |
|---|---|---|---|
| `fresh` | No `.specify`, no `speckit-*`, and no `specs/constitution.md` | `done / native / bootstrap` | Initialize pinned native assets and begin constitution |
| `native` | Complete pinned native initialization tree and Codex skills | `clean-skip / native / resume` | Preserve user content and select the first incomplete native stage |
| `legacy` | Only root-level `specs/constitution.md` is authoritative | `clean-skip / legacy / use-legacy` | Keep legacy governance; do not create `.specify` |
| `partial` | Only part of `.specify` or any `speckit-*` integration exists | `blocked` | Report present/missing/conflicting paths; do not fill gaps |
| `mixed` | Native marker and legacy constitution coexist | `blocked` | Report both authorities; do not choose one |
| `unsupported` | A complete Spec Kit installation uses another integration | `blocked` | Preserve it; migrate only under explicit direction |

## Result JSON vocabulary

The bootstrap contract emits one JSON object. Normal completion and expected skips use exit code 0; `blocked` uses exit code 2.

- `status`: `done | clean-skip | blocked`.
- `route`: `native | legacy | blocked`.
- `action`: `bootstrap | resume | use-legacy | none`.
- `project_state`: `fresh | native | legacy | partial | mixed | unsupported`.
- `reason`: a stable machine-readable reason code.
- `changed` and `dry_run`: distinguish a real local write from a read-only plan.
- `created_paths`, `planned_paths`, and `preserved_paths`: file effects.
- `conflicts`, `warnings`, and `errors`: bounded diagnostic evidence.
- `next_step`: the safe continuation, if any.

The public stable combinations are `done / native / bootstrap`, `clean-skip / native / resume`, `clean-skip / legacy / use-legacy`, and `blocked`. These results describe router/bootstrap state, not proof that the whole user request is complete.

## Resume-point selection

For `clean-skip / native / resume`, preserve runtime content and select the first incomplete stage:

| Existing evidence | Resume at |
|---|---|
| Constitution still has template placeholders | `speckit-constitution` |
| Constitution complete, no active feature | `speckit-specify` |
| `spec.md` has material unresolved questions | `speckit-clarify` |
| Clarified specification, no `plan.md` | `speckit-plan` |
| Plan complete, no risk-focused requirements checklist | `speckit-checklist` |
| Plan/checklist available, no `tasks.md` | `speckit-tasks` |
| Tasks complete, no consistency conclusion | `speckit-analyze` |
| No CRITICAL/HIGH analysis blocker and work remains | `speckit-implement` |
| Tasks complete and fresh verification passes | Report the applicable stage as `done` |

Do not reinstall merely because users modified generated templates. Runtime artifacts such as `.specify/feature.json` and feature directories are evidence for resume selection, not pristine bundle-hash targets.

## Authorization pause points

Conditional automatic routing does not expand authorization. Pause when:

- a material ambiguity in scope, roles, permissions, data boundaries, or acceptance would change the solution;
- new installation, configuration, authentication, payment, or background service is needed;
- the next action is an external write, real send, deployment, or irreversible migration;
- medical, financial, child, account, or other sensitive material lacks clear authority;
- a project-local native skill requires explicit approval.

Do not pause merely to ask whether substantial Mode B should use Spec Kit. Local bootstrap and specification writing are allowed only within existing project and user rules.

## Blocked-state recovery

Report the project root, `project_state`, `reason`, present and missing paths, conflicts, errors, and the decision required from the user. Recovery never silently deletes, fills, or migrates user files.

- `partial`: ask whether to restore a known compatible tree, remove identified residuals, or perform an explicit migration; do not act before the choice.
- `mixed`: identify both constitution paths and require a chosen authority before any cleanup or migration.
- `unsupported`: preserve the integration; switch integrations or upgrade only when explicitly requested.
- unsafe symlink, path escape, or integrity failure: stop using the bundle until the path or trusted local asset is repaired.
- active lock or write failure: report lock/rollback evidence and inspect again for residual `partial` state.

## Scenario examples

| Scenario | Decision and result |
|---|---|
| Mode A: run an existing backup | Run and verify under Mode A; do not inspect or initialize Spec Kit |
| Mode C: compare three libraries | Research and report under Mode C; do not initialize `.specify` |
| Small Mode B: adjust one button's spacing | Use the compact path after inspection; do not invoke the router |
| Fresh: design a multi-role approval system in an empty project | Substantial Mode B → `done / native / bootstrap` → `speckit-constitution` |
| Native: add a workflow to a complete native project with an unfinished plan | Substantial Mode B → `clean-skip / native / resume` → first incomplete native stage |
| Legacy: extend a governed project with only `specs/constitution.md` | Substantial Mode B → `clean-skip / legacy / use-legacy`; preserve legacy authority |
| Partial: only part of `.specify` exists | `blocked`; list present and missing paths, make no file changes |
| Mixed: `.specify` and `specs/constitution.md` coexist | `blocked`; do not guess which specification is authoritative |
| Unsupported: another complete Spec Kit integration exists | `blocked`; preserve it until an explicitly authorized migration |
