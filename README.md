# Spec Kit × PM Workflow for Codex

> Use native Spec Kit when deep specification governance is valuable; stay lightweight when it is not.

[中文说明](README.zh.md)

An independent community workflow for Codex that combines PM-style task routing and product governance with conditional, safety-gated execution of native GitHub Spec Kit. It is not affiliated with or endorsed by GitHub or OpenAI.

Community release: **v0.1.0**. Pinned upstream execution engine: **GitHub Spec Kit v0.13.0**. These are independent version lines.

## Why this hybrid exists

Spec Kit is strongest at connecting durable specification artifacts. PM Workflow Modes is strongest at deciding which kind of work is being requested and how much governance it needs. This repository combines those layers instead of forcing every task into one workflow.

## Comparison at a glance

| Dimension | GitHub Spec Kit | PM Workflow Modes | Hybrid responsibility |
|---|---|---|---|
| Core scope | Specification-driven software and product construction | Operation, product, and research tasks | Select the task route first, then the required specification depth |
| Best fit | Substantial, multi-module Mode B work | Mode A, Mode C, small Mode B, and initial product governance | Send substantial fresh/native Mode B to native Spec Kit; preserve legacy authority |
| Main strengths | Standardized, portable, explicit stages, and executable specifications | Real execution, honest status, privacy, backup, and impact/state/acceptance governance | Keep local safeguards around a native specification-driven development lifecycle |
| Main costs | Heavy for small fixes, operations, and research-only tasks | Less lifecycle depth and ecosystem portability for deep specifications | Adds routing, pinned-version, documentation, and two-skill test maintenance |
| Automation boundary | Native staged workflow | Semantic task classification and authorization safeguards | Conditional automation retains clarification, approval, and external-write gates |

For the full evidence-labeled, multidimensional assessment, see [Comparison](docs/COMPARISON.md).

## How the two layers work

`pm-workflow-modes` is the outer task control plane. It classifies Mode A operations, Mode B product/process construction, and Mode C research, then frames impact and acceptance at the appropriate depth. Only substantial Mode B work passes to `spec-kit-router`, the inner project-state gate. The router bootstraps or resumes the pinned native Spec Kit execution engine when safe, preserves a legacy authority, or returns `blocked` for ambiguous states.

This is conditional automatic routing: users do not need to remember to request Spec Kit for substantial Mode B work, but the workflow still pauses for material ambiguity, required approval, or new authority.

## Quick decision table

| Input | PM route | Router result | Next action |
|---|---|---|---|
| Mode A operation | Mode A | Not invoked | Run the real workflow safely and verify the observed result |
| Pure Mode C research | Mode C | Not invoked | Stay on the research/report path, read-only by default |
| Small Mode B change | Compact Mode B | Not invoked | Frame necessary impact and acceptance, then implement directly |
| Substantial fresh Mode B | Substantial Mode B | `done / native / bootstrap` | Create pinned native assets and start at constitution |
| Substantial native Mode B | Substantial Mode B | `clean-skip / native / resume` | Resume at the first incomplete native stage |
| Legacy Mode B | Substantial Mode B | `clean-skip / legacy / use-legacy` | Keep `specs/constitution.md` authoritative; do not migrate silently |
| `partial` / `mixed` / `unsupported` | Substantial Mode B | `blocked` | Preserve files, report the conflict, and wait for explicit recovery direction |

## What is included

- `skills/pm-workflow-modes/`: Mode A/B/C routing, PM framing, and legacy governance.
- `skills/spec-kit-router/`: project-state classification, deterministic bootstrap, and native resume routing.
- `skills/spec-kit-router/assets/spec-kit-0.13.0/`: the pinned `v0.13.0` native bundle with upstream attribution and integrity metadata.
- `examples/AGENTS.spec-kit-pm-workflow.md`: the mergeable two-layer activation snippet.
- Repository and skill contract tests, plus the skill-owned validation scripts `validate_mode_b_spec.py` and `bootstrap_spec_kit.py`.

## What is not included

- Superpowers; it is a compatible but unbundled execution safeguard.
- User-specific project rules for privacy, backup, release, or domain controls.
- Any installer that automatically overwrites the user's global `AGENTS.md`.
- Permission for installation, authentication, payment, external writes, deployment, or irreversible actions.
- GitHub or OpenAI endorsement, affiliation, or an official product claim.

## Installation

See [Installation](docs/INSTALLATION.md).

## Architecture and routing

See [Architecture](docs/ARCHITECTURE.md), [Routing](docs/ROUTING.md), and the full [Comparison](docs/COMPARISON.md).

## Safety and authority boundaries

Automatic selection never expands authorization. Local bootstrap and specification writing do not authorize new installation, authentication, payment, sensitive-data handling, external writes, deployment, or irreversible migration. Project and user rules remain in force.

A project has one accepted specification authority: native `.specify` or legacy `specs/constitution.md`. The workflow does not silently combine, repair, delete, or migrate conflicting user files. Structural checks and specification review are not substitutes for fresh tests, builds, runs, and acceptance evidence.

The bundle manifest distinguishes Git storage mode from installed runtime mode. In particular, the upstream workflow registry is stored portably but installed as `0600`; bootstrap verifies that private runtime permission before reporting success.

## Validation

Contract and unit tests cover both skills, the pinned bundle, two-layer activation, and the public documentation contract. Local validation runs on macOS, while GitHub Actions executes the published matrix on macOS and Ubuntu. Each release still requires fresh CI for its exact commit; until that run succeeds, the release-platform result remains `Unverified`, because a configured matrix alone is not execution evidence.

## License and attribution

Repository-owned code and documentation are available under the [MIT License](LICENSE). The pinned Spec Kit assets retain their upstream license and provenance; see [Third-Party Notices](THIRD_PARTY_NOTICES.md). `Spec Kit`, `GitHub`, `Codex`, and `OpenAI` identify upstream or compatible technologies only.
