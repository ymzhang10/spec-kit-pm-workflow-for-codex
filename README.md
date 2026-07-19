# Spec Kit × PM Workflow for Codex

> Use native Spec Kit when deep specification governance is valuable; stay lightweight when it is not.

[中文说明](README.zh.md)

**In one sentence: it helps Codex decide whether to act now, research first, or clarify the requirements—and sends only complex projects into native Spec Kit.**

This independent community workflow combines the flexible judgment of PM Workflow with the complete specification process of GitHub Spec Kit. Small tasks stay direct. Complex projects stop guessing and make the requirements, plan, tasks, and acceptance criteria explicit. It is not affiliated with or endorsed by GitHub or OpenAI.

Community release: **v0.1.0**. Pinned upstream execution engine: **GitHub Spec Kit v0.13.0**. These are independent version lines.

## Why you might need it

Have you ever asked Codex for a one-line copy change or a clear bug fix, only to watch it produce a large plan before making the actual change?

Have you ever started a complex project with Codex, then discovered halfway through that the goal, users, permissions, workflow, or definition of done was still unclear?

Have you installed Spec Kit but still needed to remind Codex to use it for every suitable project?

Do you want Codex to choose the right process automatically, but worry that it might force every task through a heavy workflow or disturb the rules of an older project?

These problems come from the same tradeoff: **Spec Kit is too heavy for every small task, but complex projects are more likely to drift and require rework without a durable specification process.**

This project adds a decision layer between those extremes. Small tasks proceed directly, research starts by checking facts, and only complex construction work enters Spec Kit. If a project is only partly configured, mixes two specification systems, or needs new authorization, the workflow stops and explains the problem instead of guessing.

Once global routing is enabled, you do not need to request Spec Kit every time, and a small change does not inherit a full project workflow.

## What it can do

**In one sentence: it chooses an appropriate way of working first, then connects requirements, planning, tasks, implementation, and acceptance for complex projects.**

- **Keep simple work simple:** make a copy change, fix a clear issue, or run an operation without creating a full specification package first.
- **Research before concluding:** gather sources, separate observed facts from judgment, and then write the report.
- **Clarify complex new projects before implementation:** prepare the pinned native Spec Kit assets and preserve project rules, requirements, plans, tasks, and completion criteria.
- **Continue existing projects:** resume a complete Spec Kit project at its first unfinished stage, while respecting an older project's existing specification authority.
- **Stop when the project state is unclear:** do not silently fill in, overwrite, or migrate a partial or mixed setup.
- **Keep authorization boundaries:** routing does not grant permission to install, authenticate, pay, publish, deploy, handle sensitive data, or perform other external writes.

## See it in everyday examples

| What you want to do | What the workflow does |
|---|---|
| Change one sentence or fix a clear bug | Inspect, change, and verify directly without starting the full Spec Kit flow |
| Research a project or compare options | Check sources, separate facts from judgment, and produce a report |
| Build a new product, multiple modules, or an important workflow | Clarify project rules and requirements before planning, task breakdown, and implementation |
| Continue a complete Spec Kit project | Preserve existing files and resume at the first unfinished stage |
| Work in a project with a partial setup or two mixed specification systems | Stop and explain the conflict before anything becomes harder to recover |

## Comparison at a glance

| Dimension | GitHub Spec Kit | PM Workflow Modes | Hybrid responsibility |
|---|---|---|---|
| Core scope | Preserve a checkable set of requirements, plans, and tasks for complex projects | Decide whether the task is an operation, construction work, or research, and how much process it needs | Choose the working method first, then decide whether Spec Kit is useful |
| Best fit | New systems, multi-module products, and important workflow construction | Daily operations, research, small changes, and early project framing | Use native Spec Kit for complex new or complete Spec Kit projects; preserve older specifications |
| Main strengths | Consistent stages and traceable requirements, plans, and tasks | Keeps small work light while protecting real execution, privacy, backup, and authorization | Gives complex projects more structure without losing day-to-day flexibility |
| Main costs | Too heavy for small fixes, routine operations, and research-only work | On its own, provides less uniform lifecycle structure for large specifications | Adds routing, pinned-version, documentation, and two-skill test maintenance |
| Automation boundary | Provides staged work from project rules and requirements through implementation | Classifies the task and keeps user-confirmation boundaries | Selects the process automatically without removing clarification, approval, or external-write gates |

For the full evidence-labeled, multidimensional assessment, see [Comparison](docs/COMPARISON.md).

## How it works (advanced)

Think of the workflow as two gates. The first, `pm-workflow-modes`, asks: “Is this an operation, product/process construction, or research? How large and risky is it?” Only complex construction work reaches the second gate, `spec-kit-router`.

The second gate checks whether the project is ready for Spec Kit. A new project receives the pinned specification templates, a complete Spec Kit project resumes its existing flow, and a project with older specifications keeps that authority. A partial setup, two mixed specification systems, or an unclear state returns `blocked` before files are changed.

Later sections call operations Mode A, construction work Mode B, and research Mode C. “Automatic” only means choosing the process conditionally: users do not need to remember to request Spec Kit for complex Mode B work, but the workflow still pauses for material ambiguity, required approval, or new authority.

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
