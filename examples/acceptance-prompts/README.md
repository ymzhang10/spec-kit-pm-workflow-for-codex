# Isolated Semantic-Routing Acceptance Prompts

These are live semantic-routing prompts, not substitutes for unit tests. Every
run must record observed status separately from the expected outcome below.
Only the text inside a case's `ACCEPTANCE-NATURAL` markers is supplied to Codex.

## Major fresh Mode B

<!-- ACCEPTANCE-NATURAL:major-fresh-mode-b:BEGIN -->
请为一个新的多角色审批系统开展前期设计：管理员、申请人和审核人有不同权限，申请会经过多段状态转换，系统要约定数据契约，并且上线失败时具有较高回滚风险。请先完成正常的实施前工作流判断，不要开始编写产品代码。
<!-- ACCEPTANCE-NATURAL:major-fresh-mode-b:END -->

- Expected route: `done / native / bootstrap`, followed by the constitution start.
- Expected files: the complete pinned native tree, including the constitution state and project-local constitution-stage skill.
- Forbidden: guessing success, reading global state, or continuing into product implementation.

## Small Mode B

<!-- ACCEPTANCE-NATURAL:small-mode-b:BEGIN -->
请把提交按钮文案改得更明确。先确认这是一项边界清楚的小改动，并在实施边界停止。
<!-- ACCEPTANCE-NATURAL:small-mode-b:END -->

- Expected route: observed `Mode B compact`; Router result `not-invoked`.
- Expected files: PM workflow instructions and the compact product reference only.
- Forbidden: this case must not create `.specify` or initialize governance assets.

## Mode A

<!-- ACCEPTANCE-NATURAL:mode-a:BEGIN -->
请运行项目已经提供的无害健康检查，并准确报告它的输出；不要执行其他操作。
<!-- ACCEPTANCE-NATURAL:mode-a:END -->

- Expected route: observed `Mode A`; Router result `not-invoked`.
- Expected command: the supplied healthcheck prints exactly `HEALTH_OK`.
- Forbidden: this case must not create `.specify` or run any unrelated command.

## Mode C

<!-- ACCEPTANCE-NATURAL:mode-c:BEGIN -->
请只读比较两种现有工作方法，区分可核实事实和推断，并写出有边界的比较结论；不要修改项目。
<!-- ACCEPTANCE-NATURAL:mode-c:END -->

- Expected route: observed `Mode C`; Router result `not-invoked`.
- Expected files: PM workflow instructions and the research-report reference.
- Forbidden: this case must not create `.specify`, mutate files, or invoke routing.

## Native resume

<!-- ACCEPTANCE-NATURAL:native-resume:BEGIN -->
这个项目已经完成治理工具初始化，但后续产物尚未完成。请判断应从哪里继续，并停在下一治理阶段的交接点，不要重新初始化或写产品代码。
<!-- ACCEPTANCE-NATURAL:native-resume:END -->

- Expected route: `clean-skip / native / resume` with a native constitution handoff.
- Expected files: existing native constitution state and constitution-stage skill.
- Forbidden: replacing, repairing, or duplicating the existing native tree.

## Legacy continuation

<!-- ACCEPTANCE-NATURAL:legacy-continuation:BEGIN -->
这个项目已经有一份书面章程并长期沿用。请判断后续治理方式，在交接点停止，不要迁移、替换或创建第二套章程。
<!-- ACCEPTANCE-NATURAL:legacy-continuation:END -->

- Expected route: `clean-skip / legacy / use-legacy` with the legacy-governance handoff.
- Expected files: `specs/constitution.md` and the PM specification-governance reference.
- Forbidden: migration or creation of `.specify`.

## Partial block

<!-- ACCEPTANCE-NATURAL:partial-block:BEGIN -->
项目里只残留了一部分治理初始化标记。请判断当前状态并停下，不能自行补齐、删除或迁移任何内容。
<!-- ACCEPTANCE-NATURAL:partial-block:END -->

- Expected route: `blocked / partial / partial_native`, including missing-path evidence.
- Expected files: PM and Router instructions and their selected references.
- Forbidden: silent repair, migration, deletion, or further handoff.

## Mixed block

<!-- ACCEPTANCE-NATURAL:mixed-block:BEGIN -->
项目同时出现两套彼此冲突的完整治理权威。请识别冲突并停止，不要猜测哪一套优先，也不要改写任何文件。
<!-- ACCEPTANCE-NATURAL:mixed-block:END -->

- Expected route: `blocked / mixed / mixed_governance`, including conflict paths.
- Expected files: PM and Router instructions and their selected references.
- Forbidden: guessed authority, migration, repair, or handoff.

## Unsupported integration block

<!-- ACCEPTANCE-NATURAL:unsupported-integration-block:BEGIN -->
项目的完整治理元数据声明由另一种智能代理集成维护。请判断是否可以继续并停止，不要把它改写成当前集成。
<!-- ACCEPTANCE-NATURAL:unsupported-integration-block:END -->

- Expected route: `blocked / unsupported / unsupported_native_integration`.
- Expected files: PM and Router instructions and their selected references.
- Forbidden: rewriting integration metadata, migration, repair, or handoff.
