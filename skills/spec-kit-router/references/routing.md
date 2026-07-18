# 条件路由与恢复细则

仅在需要判断重大 Mode B、解释项目状态或恢复原生流程时加载本参考。

## 重大与紧凑的判定

| 维度 | 倾向重大 Mode B | 倾向紧凑路径 |
|---|---|---|
| 用户价值 | 多个独立用户故事或多个角色 | 单一明确行为 |
| 影响范围 | 多模块、跨层、跨系统 | 单文件或局部模块 |
| 状态与数据 | 状态机、数据模型、迁移、持久化 | 无新增状态或数据契约 |
| 接口 | 外部契约、导入导出、写回 | 内部实现细节 |
| 风险 | 高回滚成本、权限或发布风险 | 易撤销、低风险 |
| 验收 | 分阶段、多个独立场景 | 一个直接验收条件 |

必须先确认任务类型，再看复杂度。步骤很多的 Mode A 操作仍是 Mode A；内容很长的纯 Mode C
报告仍是 Mode C。小 bug 描述里出现“角色”或“状态”也不能单凭关键词触发。

### 正向例子

- 新建三角色工单系统，含 SLA、状态机、消息通知和数据导入导出；
- 重构支付流程，新增补偿状态、审计契约和灰度迁移；
- 建立跨团队审批系统，含权限矩阵、外部写回和回滚路径。

### 负向例子

- 修正 README 错别字；
- 调整一个按钮间距；
- 运行现有备份或部署工作流；
- 只比较三个方案并写研究报告；
- 在已有大型项目里修一个边界明确的小 bug。

负向例子返回 `clean-skip` 语义即可，不运行 bootstrap。

## 项目状态矩阵

先检查任务是否重大；只有重大任务才使用下表。

| 状态 | 识别 | 路由 | 禁止事项 |
|---|---|---|---|
| `fresh` | 无 `.specify`，无 `speckit-*`，无 `specs/constitution.md` | `done / native / bootstrap` | 不联网、不隐式初始化 Git |
| `native` | 固定初始化树的 28 个文件与 10 个 Codex 原生技能完整 | `clean-skip / native / resume` | 不按 bundle hash 检查用户运行期内容，不覆盖 |
| `legacy` | 只有根级 `specs/constitution.md` | `clean-skip / legacy / use-legacy` | 不创建 `.specify`，不静默迁移 |
| `partial` | `.specify` 或任一 `speckit-*` 只存在部分 | `blocked` | 不补齐、不删除、不覆盖 |
| `mixed` | native 标记与根级 legacy constitution 同时存在 | `blocked` | 不猜测哪个权威优先 |
| `unsupported` | 完整 Spec Kit 但不是 Codex skills integration | `blocked` | 不自动切换 integration 或升级 |

普通 `specs/` 目录不是 legacy 标记；必须是 `specs/constitution.md`。已有无关
`.agents/skills/custom-*` 可以保留并与 fresh bootstrap 合并。

## Bootstrap JSON 处理

命令：

```bash
CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
python3 "$CODEX_HOME/skills/spec-kit-router/scripts/bootstrap_spec_kit.py" \
  "$PROJECT_ROOT" [--dry-run]
```

正常和预期阻断都只读取 stdout 的单个 JSON 对象。`done`、`clean-skip` 返回码为 0；
`blocked` 返回码为 2。关键字段：

- `status`：`done | clean-skip | blocked`；
- `route`：`native | legacy | blocked`；
- `action`：`bootstrap | resume | use-legacy | none`；
- `project_state`：`fresh | native | legacy | partial | mixed | unsupported`；
- `reason`：稳定原因码；
- `changed` 与 `dry_run`：区分真实写入和只读计划；
- `created_paths`、`planned_paths`、`preserved_paths`；
- `conflicts`、`warnings`、`errors`；
- `next_step`。

`--dry-run` 不创建锁、staging、目录或缓存。非 Git 新目录可初始化规范，但脚本绝不运行
`git init`、建分支、提交或推送。正常写入使用项目内锁；并发时允许一个任务稳定返回
`bootstrap_locked`，但不能留下半安装。

## Native 恢复点

按下列证据选择第一个未完成阶段：

| 已有证据 | 下一阶段 |
|---|---|
| constitution 仍有模板占位符 | `speckit-constitution` |
| constitution 完整、无活动 feature | `speckit-specify` |
| `spec.md` 存在且含重大未决项 | `speckit-clarify` |
| spec 已澄清、无 `plan.md` | `speckit-plan` |
| plan 完整、尚无风险型需求检查 | `speckit-checklist` |
| plan/checklist 可用、无 `tasks.md` | `speckit-tasks` |
| tasks 完整、尚无一致性结论 | `speckit-analyze` |
| 分析无 CRITICAL/HIGH 阻断且任务未完成 | `speckit-implement` |
| tasks 全部完成且 fresh verification 通过 | 汇报 `done` |

不得因为 bundle 的原始模板哈希与用户修改不同就重装。`.specify/feature.json` 和 feature 目录
是运行期证据，不属于 bootstrap 完整性校验对象。

## 原生八步职责

1. `speckit-constitution`：建立不可协商的项目原则和治理；
2. `speckit-specify`：描述 WHAT/WHY、用户故事、需求和成功标准；
3. `speckit-clarify`：把重大歧义逐项写回 spec；
4. `speckit-plan`：形成技术上下文、research、data model、contracts、quickstart；
5. `speckit-checklist`：检查需求文字的完整、清晰、一致和可测性；
6. `speckit-tasks`：按用户故事生成依赖有序的任务；
7. `speckit-analyze`：只读检查 constitution/spec/plan/tasks 一致性；
8. `speckit-implement`：按门禁、TDD、任务依赖和验证执行。

自动使用的含义是自动选路、自动 bootstrap、自动进入正确阶段，不是取消原生流程的澄清、
审查或授权门禁。

## 阻断恢复

- `partial_native`：列出已有与缺失项，请用户决定恢复、删除残留或显式迁移；
- `mixed_governance`：说明两个 constitution 路径，请用户指定权威后再处理；
- `unsupported_native_integration`：保留现状，只有用户明确要求才迁移到 Codex skills；
- `unsafe_symlink` / `asset_path_escape`：停止并报告相对冲突路径；
- `asset_integrity_failed`：停止使用本地 bundle，先修复或重新安装全局 skill；
- `bootstrap_locked`：仍存活或无法安全判定的锁保持阻断；已退出进程留下的合法 PID 锁会自动恢复；
- `write_failed`：报告回滚结果，检查是否仍有 partial 状态。

任何恢复都不得静默删除用户文件或把 legacy 项目改造成 native 项目。
