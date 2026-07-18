---
name: spec-kit-router
description: 为重大 Mode B 产品、流程或软件建设任务条件自动启用原生 GitHub Spec Kit；即使用户没有点名 Spec Kit，只要涉及多个用户故事或模块、角色权限、状态机、数据模型或外部契约、高回滚成本或重大重构，也应使用本技能。也用于识别已有 .specify、旧 specs/constitution.md、partial 或 mixed 状态并安全决定 resume、bootstrap、legacy 或 blocked。小修复、Mode A 操作和纯 Mode C 研究不初始化。
---

# Spec Kit 条件自动路由

## 概览

把“是否使用原生 Spec Kit”变成自动路由，而不是用户提醒事项。先判断当前逻辑任务是否属于
重大 Mode B；命中时读取 [routing.md](references/routing.md)，再用固定本地资产检查或初始化
项目，最后在同一任务中进入项目本地的原生 Spec Kit 流程。

自动路由不扩大权限。不要把本地 bootstrap 当作安装、认证、付费、外部写入或处理敏感数据
的授权。

## 1. 先判定是否触发

仅在重大 Mode B 中自动触发。典型强信号包括：

- 多个用户故事、模块或跨层改动；
- 多角色、权限、审批或租户边界；
- 状态机、生命周期、迁移或回滚；
- 数据模型、持久化、接口或外部契约；
- 外部系统集成、导入导出或写回；
- 高回滚成本、分阶段发布或复杂验收；
- 新产品、新系统、新流程或重大重构。

综合影响面、依赖和风险判断，不按单个关键词机械触发。判定为重大后，**不要询问用户
“是否使用 Spec Kit”**；直接进入下一步。

以下情况明确跳过，不初始化 `.specify`：

- 单文件、单点、行为明确、低回滚成本的小修复；
- Mode A 的运行、监控、部署、导入、发送或诊断操作；
- 只做调研、比较、评估或报告的 Mode C；
- 用户明确禁止新增项目文件，且当前任务不是重大建设。

项目中已有 Spec Kit 不代表所有小任务都必须重跑完整流程。Mode C 转为重大实施时，在实施
边界重新路由一次。

## 2. 运行确定性 bootstrap

先确定真正的项目根目录。重大 Mode B 命中后运行：

```bash
CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
python3 "$CODEX_HOME/skills/spec-kit-router/scripts/bootstrap_spec_kit.py" \
  "$PROJECT_ROOT"
```

需要只读预检时添加 `--dry-run`。脚本只使用固定的原生 Spec Kit `0.12.16` 离线本地资产，
不访问网络，不执行 `uvx`，不运行项目代码，也不做 `git init`、建分支、提交或推送。

只按单个 JSON 帧处理结果：

- `done / native / bootstrap`：fresh 项目已初始化；继续 constitution；
- `clean-skip / native / resume`：已有完整原生项目；检查当前阶段后续跑；
- `clean-skip / legacy / use-legacy`：已有 `specs/constitution.md` 旧规范；转回
  `$pm-workflow-modes` 的 legacy 流程；
- `blocked`：partial、mixed、symlink、碰撞、资产校验或写入问题；报告 `reason`、
  `conflicts`、`errors`，停止，不自动修复或迁移。

不得混用 `.specify/memory/constitution.md` 与根级 `specs/constitution.md` 两个权威来源。

## 3. 加载项目本地原生流程

bootstrap 后直接读取项目下对应的 `.agents/skills/speckit-*/SKILL.md` 并完整遵循；同一任务
无需重启，也不要假装新技能已执行。按当前项目阶段推进：

1. `speckit-constitution`
2. `speckit-specify`
3. `speckit-clarify`
4. `speckit-plan`
5. `speckit-checklist`
6. `speckit-tasks`
7. `speckit-analyze`
8. `speckit-implement`

fresh 项目从 constitution 开始。已有 native 项目先读取 `.specify/feature.json`、constitution
和现有 feature artifacts，只从第一个未完成或需要更新的阶段续跑，不覆盖用户已修改的规范。

`speckit-clarify` 只为重大歧义暂停；`speckit-analyze` 保持只读并遵守其修复审批要求；进入
implement 后继续遵守项目测试、代码审查和 fresh verification 规则。

## 4. 权限和暂停边界

本地 bootstrap 与规范编写可以自动进行，但必须在以下位置暂停：

- 范围、角色权限、数据边界或验收存在会改变方案的重大歧义；
- 需要新的安装、配置、认证、付费或后台服务；
- 即将发生外部写入、真实发送、部署或不可逆迁移；
- 涉及医疗、财务、儿童、账号或其他敏感材料且权限不明确；
- 原生技能明确要求用户审批后才能继续。

不得只为了询问是否采用 Spec Kit 而暂停，也不得用自动化绕过新授权。

## 5. 完成和汇报

分别报告路由、bootstrap、规范阶段和实现验证，不把其中一层通过包装成全部完成：

- `done`：本次应完成的路由或阶段真实完成；
- `clean-skip`：规则明确要求不初始化，或已有 native/legacy 可续跑；
- `partial`：部分阶段完成但仍有未完成工作；
- `blocked`：存在具体冲突、新授权或无法安全恢复的状态。

至少给出项目根、路由原因、JSON 的 `status/route/action/reason`、当前 Spec Kit 阶段和下一步。
