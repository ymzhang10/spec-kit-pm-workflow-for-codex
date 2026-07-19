# Architecture

## Two-Layer Conditional Workflow

Spec Kit × PM Workflow for Codex separates semantic task governance from project-state execution:

```text
AGENTS.md
    ↓
pm-workflow-modes (task control plane)
    ├─ Mode A → operate and verify
    ├─ Mode C → research and report
    ├─ small Mode B → compact path
    └─ substantial Mode B
           ↓
       spec-kit-router (state gate)
           ├─ fresh/native → Spec Kit execution engine
           ├─ legacy → legacy PM governance
           └─ partial/mixed/unsupported → blocked
```

The layers are complementary, not competing implementation entry points. Conditional routing chooses the depth of governance; it does not make every task a Spec Kit task or remove human judgment and authorization gates.

## Layer 1: PM task control plane

`pm-workflow-modes` is the outer task control plane. It classifies the logical request before inspecting Spec Kit project state:

- Mode A runs an existing operation or automation when safe and reports observed evidence.
- Mode B frames goals, impact, roles, permissions, state, data boundaries, and acceptance. A small explicit change may use the compact path; substantial construction delegates to the router.
- Mode C reads and evaluates sources, distinguishes fact from inference, and stays read-only unless the task later crosses into implementation.

Substantial Mode B is a semantic decision based on combined impact, dependency, and risk signals. One keyword does not determine the route.

## Layer 2: Spec Kit execution engine and state gate

`spec-kit-router` is the inner state gate and bridge to the pinned Spec Kit execution engine. It runs only after Layer 1 selects substantial Mode B. It classifies the project as `fresh`, `native`, `legacy`, `partial`, `mixed`, or `unsupported`, then emits one structured result.

A fresh project receives the pinned native bundle and begins at constitution. A complete native project resumes at the first incomplete `speckit-*` stage. A legacy project stays with PM legacy governance. Unsafe or ambiguous states return `blocked` without being silently repaired.

The bundled native lifecycle is project-local: constitution, specify, clarify, plan, checklist, tasks, analyze, and implement. Stage completion still requires the evidence appropriate to that stage; structure or semantic consistency alone does not prove an implementation complete.

## Activation through AGENTS.md

The repository provides `examples/AGENTS.spec-kit-pm-workflow.md` as a mergeable activation contract. It tells Codex to route each new non-simple logical task once through `$pm-workflow-modes` and to invoke `$spec-kit-router` only for substantial Mode B work. Mode A, Mode C, and small Mode B do not initialize `.specify`.

The example is not an automatic global-file overwrite. Users merge it with existing rules, whose closer privacy, secret, backup, domain, and authorization controls remain higher-priority constraints.

## Native and legacy authority model

One project has one accepted specification authority at a time:

- Native authority: `.specify`, including `.specify/memory/constitution.md` and project-local `speckit-*` lifecycle artifacts.
- Legacy authority: root-level `specs/constitution.md` and the PM legacy artifact contract.

Native `.specify` and legacy `specs/constitution.md` never coexist as accepted authorities. If both markers exist, the project is `mixed` and the route is `blocked`; the workflow does not guess priority. Ordinary feature files under `specs/` do not by themselves constitute the legacy marker.

## Compatible but unbundled execution safeguards

Superpowers is compatible but is not bundled. TDD, plan execution, code review, checkpointing, and fresh verification may come from Superpowers or the user's own rules, but this repository does not present those external capabilities as built in.

Likewise, user project rules remain responsible for domain-specific constraints such as sensitive-data handling, publishing, backups, or deployment approval. Neither layer replaces those safeguards.

## Data and file flow

The activation and execution path is:

```text
AGENTS.md → $pm-workflow-modes → $spec-kit-router → project-local speckit-*
```

1. `AGENTS.md` activates the stable skill identifiers without copying task data elsewhere.
2. `$pm-workflow-modes` produces the task-mode, impact, and acceptance framing.
3. For substantial Mode B, `$spec-kit-router` inspects the project root and returns one JSON result.
4. On `bootstrap` or `resume`, Codex reads the project-local `.agents/skills/speckit-*/SKILL.md` files and continues from the selected stage.
5. On `use-legacy`, control returns to the legacy PM specification path. On `blocked`, no specification authority is changed.

Bootstrap uses the pinned local bundle, does not access the network or run project code, and does not perform `git init`, branch creation, commit, or push.

## Failure containment

`partial`, `mixed`, unsafe symlinks, path escapes, integrity failures, collisions, active locks, and write failures fail closed. The router reports stable reason, conflict, warning, and error fields. Staged writes and rollback contain bootstrap failures; the next inspection must still check for a residual `partial` state.

Recovery never silently deletes, fills, overwrites, or migrates user files. External writes, deployments, authentication, payments, sensitive-data processing, and irreversible changes require the same explicit authority they required before routing.

## Version and provenance boundaries

The native bundle is pinned to GitHub Spec Kit `v0.13.0`; its upstream license, source revision, manifest, and digest are recorded separately from repository-owned code. Manifest schema v2 authenticates both portable Git storage modes and installed runtime modes, allowing owner-only upstream state such as `workflow-registry.json` to remain `0600` after bootstrap. Pinning supports deterministic local inspection but creates an explicit upgrade and revalidation cost.

This repository is an independent community integration, not a GitHub or OpenAI product. Platform statements remain evidence-bounded: local validation is observed on macOS, and the published GitHub Actions matrix runs on macOS and Ubuntu. A release requires fresh CI for the exact release commit.
