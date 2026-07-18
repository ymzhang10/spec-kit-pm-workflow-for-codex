# Native Spec Kit, PM/Codex Baseline, and the Hybrid Workflow

## Scope, versions, and evidence labels

This comparison pins the Native Spec Kit column to the official `v0.12.16` release and commit `7cd8953696ac0b31cadafda9e0da059192674c60`. The historical baseline is broader than one skill: it includes `AGENTS.md`, `pm-workflow-modes`, optional Superpowers, and project rules. By contrast, this distributed repository includes only the two skills, pinned Spec Kit assets, examples, documentation, and validation. Superpowers is compatible but **not bundled**; personal privacy, backup, and publishing rules are also not bundled.

- **Observed:** directly supported by source, official documentation, tests, or a recorded run.
- **Assessment:** a reasoned trade-off or maintenance-cost judgment.
- **Policy:** a deliberate routing, safety, or compatibility rule of this project.
- **Unverified:** not yet proven across the stated platform, version, or real-project boundary.

These labels apply to individual claims, not whole products. A structure check, semantic analysis, or successful bootstrap must not be generalized into proof that an implementation is correct.

## What each system is designed to solve

Native Spec Kit is a project-local specification lifecycle: constitution, product specification, clarification, technical planning, requirements checklist, task generation, cross-artifact analysis, implementation, and convergence. Its durable artifacts make product intent and technical decisions inspectable across sessions and supported agents. **Observed.**

The historical PM/Codex baseline is a task-governance and execution discipline. It decides whether a request is an operation (Mode A), product/process construction (Mode B), or research/report work (Mode C), then applies impact framing, local safety rules, honest result status, and fresh execution evidence. **Observed.**

The hybrid assigns these systems to different layers: PM Workflow Modes is the task control plane; Spec Kit Router is the project-state gate; the pinned native Spec Kit bundle is the execution engine for substantial fresh/native Mode B work. **Policy.**

## Full capability comparison

| Dimension | Native Spec Kit | Historical PM/Codex baseline | Hybrid outcome | Evidence |
|---|---|---|---|---|
| Project principles | Dedicated Constitution | Principles distributed across AGENTS and project documents | Global safety remains above a project Constitution | Observed / Policy |
| Product specification | Fixed templates with user stories, FRs, and success criteria | PM framing plus dated design specifications | Substantial fresh/native Mode B uses native specification artifacts | Observed |
| Clarification | Dedicated clarify phase | Mostly conversation and brainstorming | Native major work gains a durable clarification phase | Observed |
| Technical planning | research / data model / contracts and plan artifacts | Exact files, commands, tests, and expected outcomes | Specification planning and execution planning remain distinct | Assessment / Policy |
| Task decomposition | Story ownership, phases, and parallel markers | Small TDD-oriented steps, file paths, commits, and reviewer gates | Native tasks feed the existing execution discipline without becoming completion proof | Assessment / Policy |
| Requirements traceability | Unified artifact chain plus semantic analysis | More manual review and project-specific evidence | Native analysis improves coverage; tests still prove implementation | Observed / Policy |
| Automatic validation | File and semantic consistency checks | Fresh tests, builds, runtime checks, and exact status reporting | Both are required and are not treated as equivalent | Policy |
| TDD | Tests may depend on the project specification | Strong RED/GREEN behavior when compatible execution skills are installed | This repository preserves user rules but does not bundle Superpowers | Observed / Policy |
| Subagents and review | Workflow and fan-out mechanisms | Previously verified task-level review packages in the historical baseline | Compatible review tools remain optional and not bundled | Observed |
| Privacy and external writes | General workflow boundaries | Explicit local-only, confirmation, readback, and sensitive-data rules | Conditional routing never expands authorization | Policy |
| Rollback and publishing | Not a complete release-safety system | Checkpoint, save, ruleset, and publication gates in the historical baseline | Repository docs preserve the boundary but do not bundle personal release rules | Observed / Policy |
| Small-task cost | Full SDD can be heavy for narrow work | Mode routing keeps small fixes lightweight | Mode A, Mode C, and small Mode B bypass Spec Kit | Assessment / Policy |
| Cross-agent portability | Standard project-local artifacts and multiple integrations | More Codex-local and project-specific | Pinned native assets improve portability while PM routing remains Codex-oriented | Assessment |
| Local maturity | Upstream project is mature; this exact community package is separate | Historical local workflow has real execution evidence | Router/bootstrap passed locally; copied public package remains Unverified until its own acceptance suite passes | Observed / Unverified |
| Task type and scale routing | Starts from an SDD project/feature workflow | Explicit Mode A/B/C and small/substantial classification | Only substantial Mode B reaches the state gate | Observed / Policy |
| Legacy compatibility | Native project-local `.specify` authority | Existing root `specs/constitution.md` governance | Legacy authority is preserved; native and legacy are never silently mixed | Policy |
| Error recovery | Upstream commands report their own phase failures | Existing rules require exact errors and recoverable checkpoints | Partial, mixed, unsupported, integrity, lock, and write states block or roll back | Observed / Policy |
| Learning cost | Users learn a multi-artifact phase model | Users learn task modes and local evidence rules | The hybrid adds a state gate and a single-authority rule | Assessment |
| Upstream upgrade cost | Users may track upstream CLI/templates | Local rules evolve independently | A pinned upgrade requires provenance, hashes, behavior, and compatibility revalidation | Assessment / Policy |
| Misrouting risk | A feature workflow can be too heavy outside its target | Semantic scale judgment can vary at boundaries | Explicit bypasses and blocked states reduce, but cannot eliminate, misrouting | Assessment |

## Native Spec Kit strengths

- **Observed:** Fixed artifact protocols keep constitution, specification, plan, tasks, and analysis durable. Product templates separate what/why from implementation choices and assign stable requirements IDs to functional requirements.
- **Observed:** `clarify / checklist / analyze` have distinct jobs: clarify resolves material ambiguity, checklist tests the quality of written requirements, and analyze checks coverage and consistency across artifacts.
- **Observed:** The plan workflow can generate `research / data model / contracts` artifacts and constitution checks, preserving the rationale behind architecture and interfaces.
- **Observed:** Task generation organizes work by user story, dependency, phase, ownership, file path, and parallel markers. The artifact chain gives requirements better traceability than conversation alone.
- **Assessment:** Project-local specifications are easier to hand across sessions or agents than uncaptured chat context, improving cross-agent portability without proving identical behavior in every integration.
- **Observed:** The official `v0.12.16` release and tagged README were live-checked for this publication; the repository's pinned manifest records the same tag and commit.

## Native Spec Kit limitations

- **Assessment:** Semantic quality still depends on the model and the inputs. Templates and analysis reduce omissions; they do not make ambiguous product judgment deterministic.
- **Policy:** Default test language cannot substitute for an enforced RED/GREEN process: **checklist is not implementation verification**.
- **Policy:** Cross-artifact consistency and convergence are not runtime evidence: **converge is not completion proof**. Builds, tests, real runs, and acceptance evidence must still be fresh.
- **Assessment:** A full lifecycle increases artifact, review, and context cost on narrow tasks and long-running work.
- **Policy:** The workflow is **not a safety sandbox**. It does not grant access to sensitive data or permission for installation, authentication, payment, deployment, external writes, or irreversible migration.
- **Observed / Policy:** Native Spec Kit is not a complete personal rollback or publishing system. Existing privacy, backup, readback, ruleset, and release gates remain authoritative where configured.
- **Assessment:** Pinning makes the package inspectable and repeatable but creates ongoing upstream upgrade cost for provenance, template behavior, hashes, and compatibility.

## PM/Codex baseline strengths

- **Observed:** Mode A/B/C routing covers real operations, product/process construction, and research/report work instead of treating every request as a feature build.
- **Policy:** Small, bounded Mode B changes use a **compact path**; Mode A and Mode C bypass Spec Kit. Governance depth follows impact, dependency, and rollback risk.
- **Observed:** Product framing covers goals, impact, roles, permissions, state transitions, data boundaries, and acceptance before substantial implementation.
- **Observed:** Operational discipline prefers real execution, **honest status** (`done`, `partial`, `clean-skip`, `blocked`, or `not-done`), exact errors, and **fresh verification** over inference from stale artifacts.
- **Observed:** Compatible local skills can enforce TDD, subagent review, and completion review. Superpowers remains compatible, but it is not bundled by this repository.
- **Policy:** Privacy, backup, rollback, external-write authorization, and publication gates can remain stricter than either specification system.

## PM/Codex baseline limitations

- **Assessment:** Engineering principles and artifacts were historically distributed across `AGENTS.md`, skills, dated designs, project documents, and conversation.
- **Observed:** The baseline lacks one native, unified `clarify / checklist / analyze` lifecycle and the standard constitution-to-implementation artifact chain.
- **Assessment:** Requirement-to-plan-to-test coverage relies more on **manual traceability** and project-specific reviewer evidence.
- **Assessment:** Legacy documents and Codex-local rules are less portable across agents than standard project-local Spec Kit artifacts.
- **Assessment:** “Substantial” remains a semantic scale judgment. Borderline work can be routed inconsistently unless impact and risk are stated explicitly.
- **Observed:** A legacy **structure validator** proves required files and sections, not semantic quality, implementation correctness, or completion.

## Before and after integration

| Before | Gap | After |
|---|---|---|
| PM modes covered every task | Substantial Mode B lacked a native SDD lifecycle | Substantial Mode B is conditionally handed to pinned native Spec Kit |
| Legacy specifications and a local validator | Weaker ecosystem compatibility and cross-agent portability | Fresh/native projects use standard `.specify` artifacts |
| Users largely had to remember when to request deep specification | Spec Kit could be forgotten | Global guidance selects the route conditionally |
| Strong local execution, safety, and completion checks | Spec Kit does not own every local guard | Existing guards continue to surround the native lifecycle |
| A simpler single-layer maintenance model | No native/legacy state protection | Router identifies and blocks partial or mixed authority |

The change adds governance depth, not a claim of measured productivity gain. Any speed, defect-rate, or cross-platform improvement remains **Unverified** until a defined real-project comparison records it.

## Strengths and costs of the hybrid itself

**Benefits.** The control plane keeps operational and research tasks light, while major product work gains durable specification artifacts. The state gate protects legacy authority, pins provenance, and makes partial/mixed states explicit. Existing privacy and completion-proof rules still apply. **Assessment / Policy.**

**Costs.** Two skills, a vendored upstream bundle, bilingual documentation, state classification, provenance checks, and two families of tests must be maintained. Users must understand the difference between task type, project state, specification authority, and completion evidence. **Assessment.**

**Residual risks.** Semantic routing can still misclassify edge cases; an upstream upgrade can change templates or phase behavior; a passing structure or comparison contract can still miss a real-project failure. Those boundaries require explicit status and fresh evidence. **Assessment / Unverified.**

## Scenario routing matrix

| Scenario | Route | Result or invariant |
|---|---|---|
| Run an existing operation or automation | Mode A | Run safely and verify; do not initialize Spec Kit |
| Research, comparison, evaluation, or report | Mode C | Remain read-only by default; do not initialize Spec Kit |
| Bounded, low-risk product fix | Small Mode B | Use the compact path after necessary impact and acceptance framing |
| Substantial Mode B in a fresh project | Router → native bootstrap | `done / native / bootstrap`; begin constitution |
| Substantial Mode B in a complete native project | Router → native resume | `clean-skip / native / resume`; continue at the first incomplete phase |
| Substantial Mode B in a legacy project | Router → legacy | `clean-skip / legacy / use-legacy`; preserve `specs/constitution.md` |
| Partial native tree | Block | Report present/missing paths; do not fill gaps silently |
| Native and legacy authorities coexist | Block | Report mixed authority; require an explicit migration decision |
| Another supported-looking but incompatible integration | Block | Preserve it; do not overwrite or migrate without authorization |

Routing is conditional automation, not authorization. A route never approves an external write, sensitive-data access, deployment, payment, or irreversible migration.

## Adoption and replacement conclusion

Adopt the hybrid and **do not replace** either layer. Spec Kit is better at making specifications mutually connected; PM Workflow Modes is better at deciding when deep specification is justified and at keeping execution, verification, and delivery reliable after planning. PM Workflow Modes remains the control plane, Spec Kit Router remains the state gate, and pinned Native Spec Kit remains the execution engine for substantial fresh/native Mode B work.

This conclusion also rejects running both specification authorities at once. A project has one accepted authority: native `.specify` or legacy `specs/constitution.md`, never both.

## Sources and verification date

Verified on: 2026-07-17

- Official upstream repository: [github/spec-kit](https://github.com/github/spec-kit)
- Official pinned release: [Spec Kit v0.12.16](https://github.com/github/spec-kit/releases/tag/v0.12.16), observed tag commit `7cd8953696ac0b31cadafda9e0da059192674c60`
- Tagged upstream workflow and command inventory: [`README.md` at v0.12.16](https://github.com/github/spec-kit/blob/v0.12.16/README.md)
- Tagged full-path workflow guide: [`docs/quickstart.md` at v0.12.16](https://github.com/github/spec-kit/blob/v0.12.16/docs/quickstart.md)
- Tagged SDD rationale: [`spec-driven.md` at v0.12.16](https://github.com/github/spec-kit/blob/v0.12.16/spec-driven.md)
- Tagged command templates: [`templates/commands` at v0.12.16](https://github.com/github/spec-kit/tree/v0.12.16/templates/commands)
- Distributed control plane: [`pm-workflow-modes`](../skills/pm-workflow-modes/SKILL.md)
- Distributed state gate and pinned-engine bridge: [`spec-kit-router`](../skills/spec-kit-router/SKILL.md)
- Repository architecture and route contracts: [Architecture](ARCHITECTURE.md), [Routing](ROUTING.md)
- Pinned source and integrity record: [vendored manifest](../skills/spec-kit-router/assets/spec-kit-0.12.16/manifest.json)
- Local contract evidence: [comparison contract](../tests/test_comparison_contract.py), [documentation contract](../tests/test_documentation_contract.py), and [router tests](../skills/spec-kit-router/tests/)

The release, tag, README, workflow documentation, and command templates above were checked read-only on the verification date. No time-sensitive issue state is used as a permanent capability claim. The public package's future platform and real-project results remain evidence-bounded rather than inferred from upstream documentation.
