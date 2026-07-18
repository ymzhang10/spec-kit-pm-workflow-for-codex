# 原生 Spec Kit、PM/Codex 历史基线与混合工作流

## 范围、版本与证据标签

本比较把原生 Spec Kit 一列固定在官方 `v0.12.16` release 和 commit `7cd8953696ac0b31cadafda9e0da059192674c60`。这里的历史基线不是单个 skill，而是由 `AGENTS.md`、`pm-workflow-modes`、可选 Superpowers 和项目级规则组成的历史 PM/Codex 工作体系。与之不同，本仓库实际只分发两个 skill、固定 Spec Kit 资产、示例、文档和 validation。**Superpowers 可兼容，但不随仓库分发**；个人隐私、备份和发布规则同样不随仓库分发。

- **Observed：** 由源代码、官方文档、测试或已记录运行直接支持。
- **Assessment：** 基于架构、权衡或维护成本作出的判断。
- **Policy：** 本项目主动选择的路由、安全或兼容规则。
- **Unverified：** 尚未在所述平台、版本或真实项目边界完成证明。

标签作用于具体主张，而不是整个产品。结构检查、语义分析或一次 bootstrap 成功都不能外推为实现正确。

## 各体系要解决的问题

原生 Spec Kit 提供项目本地的规格生命周期：constitution、产品规格、独立澄清、技术计划、需求 checklist、任务生成、跨产物 analyze、implement 和 converge。持久产物使产品意图和技术决定能被跨会话、跨受支持 Agent 检查。**Observed。**

历史 PM/Codex 基线提供任务治理与执行纪律：先判断请求属于操作（Mode A）、产品/流程建设（Mode B）还是研究/报告（Mode C），再应用影响框架、本地安全规则、诚实结果状态和新鲜执行证据。**Observed。**

混合方案把两套体系放在不同层：PM Workflow Modes 是任务 control plane；Spec Kit Router 是项目状态门禁；固定原生 Spec Kit bundle 是重大 fresh/native Mode B 的 execution engine。**Policy。**

## 全维度能力比较

| 维度 | 原生 Spec Kit | 历史 PM/Codex 基线 | 混合结果 | 证据 |
|---|---|---|---|---|
| 项目原则 | 专用 Constitution | 原则分布在 AGENTS 和项目文档 | 全局安全规则仍高于项目 Constitution | Observed / Policy |
| 产品规格 | 固定模板含用户故事、FR 和成功标准 | PM 框架加带日期的设计规格 | 重大 fresh/native Mode B 使用原生规格产物 | Observed |
| 独立澄清 | 专用 clarify 阶段 | 主要依靠对话和 brainstorming | 原生重大工作获得可持久化澄清阶段 | Observed |
| 技术计划 | 形成 research / data model / contracts 和 plan | 记录精确文件、命令、测试和预期结果 | 规格计划与执行计划保持区分 | Assessment / Policy |
| 任务拆解 | 用户故事归属、阶段和并行标记 | 面向 TDD 的小步骤、文件路径、提交和审查门禁 | 原生 tasks 输入既有执行纪律，但不成为完成证明 | Assessment / Policy |
| 需求追踪 | 统一产物链与语义 analyze | 更多人工 review 和项目特定证据 | 原生 analyze 改善覆盖；测试仍证明实现 | Observed / Policy |
| 自动验证 | 文件和语义一致性检查 | 新鲜测试、构建、运行和精确状态 | 两者都需要，且不视为等价 | Policy |
| TDD | 测试要求可来自项目规格 | 安装兼容执行 skill 时可采用强 RED/GREEN | 仓库保留用户规则但不捆绑 Superpowers | Observed / Policy |
| 子代理与审查 | workflow 与 fan-out 机制 | 历史基线中已有 task-level review package 实证 | 兼容审查工具仍为可选且不随仓库分发 | Observed |
| 隐私与外部写入 | 通用 workflow 边界 | 明确 local-only、确认、回读和敏感数据规则 | 条件路由绝不扩大授权 | Policy |
| 回滚与发布 | 不是完整 release-safety 系统 | 历史基线含 checkpoint、save、ruleset 与发布门禁 | 文档保留边界，但不捆绑个人发布规则 | Observed / Policy |
| 小任务成本 | 完整 SDD 对窄任务可能偏重 | Mode 路由让小修复保持轻量 | Mode A、Mode C 和小型 Mode B 绕开 Spec Kit | Assessment / Policy |
| 跨 Agent 可移植性 | 标准项目本地产物和多种 integration | 更偏 Codex 本地与项目特定 | 固定原生资产改善可移植性，PM 路由仍偏 Codex | Assessment |
| 本机成熟度 | 上游项目成熟；本社区 package 与其分离 | 历史本地流程已有真实执行证据 | Router/bootstrap 已在本机通过；复制后的公开 package 在自身 acceptance suite 通过前仍为 Unverified | Observed / Unverified |
| 任务类型与规模路由 | 从 SDD 项目/feature 流程开始 | 明确 Mode A/B/C 与 small/substantial 分类 | 只有重大 Mode B 进入状态门禁 | Observed / Policy |
| legacy 兼容 | 原生项目本地 `.specify` 权威 | 已有根级 `specs/constitution.md` 治理 | 保留 legacy 权威，不静默混入 native | Policy |
| 错误恢复 | 上游命令报告各阶段失败 | 既有规则要求精确错误与可恢复 checkpoint | partial、mixed、unsupported、完整性、锁和写入状态会阻断或回滚 | Observed / Policy |
| 学习成本 | 用户需理解多产物阶段模型 | 用户需理解任务 Mode 与本地证据规则 | 混合方案再增加状态门禁和单一权威规则 | Assessment |
| 上游升级成本 | 用户可能跟随上游 CLI/template | 本地规则独立演进 | 固定版本升级需重新核对来源、哈希、行为和兼容性 | Assessment / Policy |
| 误路由风险 | feature workflow 可能超出适用场景而过重 | 语义规模判断在边界上可能变化 | 显式 bypass 和 blocked 能降低但不能消除误路由 | Assessment |

## 原生 Spec Kit 的优势

- **Observed：** 固定产物协议让 constitution、spec、plan、tasks 和 analysis 可持久化；产品模板把 what/why 与实现选择分开，并为功能需求分配稳定的**需求编号**。
- **Observed：** `clarify / checklist / analyze` 分工明确：clarify 解决重大歧义，checklist 检查书面需求质量，analyze 检查跨产物覆盖与一致性。
- **Observed：** plan 流程可生成 `research / data model / contracts` 产物和 constitution check，保留架构与接口的决策依据。
- **Observed：** tasks 按用户故事、依赖、阶段、归属、文件路径和并行标记组织工作；统一产物链比只依靠对话更利于追踪。
- **Assessment：** 项目本地规格比未记录的聊天上下文更易跨会话或 Agent 交接，改善可移植性，但不能证明每种 integration 行为一致。
- **Observed：** 本次发布已实时核验官方 `v0.12.16` release 与 tagged README；本仓库固定 manifest 记录相同 tag 和 commit。

## 原生 Spec Kit 的限制

- **Assessment：** 语义质量仍依赖模型和输入；模板与 analyze 能减少遗漏，但不会让含糊的产品判断变成确定性过程。
- **Policy：** 默认测试文案不能替代强制 RED/GREEN：**checklist 不是实现验证**。
- **Policy：** 跨产物一致性和收敛不是运行证据：**converge 不是完成证明**。构建、测试、真实运行和验收仍需新鲜验证。
- **Assessment：** 完整生命周期会增加窄任务和长任务的产物、review 与上下文成本。
- **Policy：** 该 workflow **不是安全沙箱**，不会授予敏感数据访问，也不会授权安装、认证、付费、部署、外部写入或不可逆迁移。
- **Observed / Policy：** 原生 Spec Kit 不是完整的个人回滚或发布系统；已配置的隐私、备份、回读、ruleset 和发布门禁继续有效。
- **Assessment：** 固定版本提升可检查性和可重复性，同时带来来源、模板行为、哈希与兼容性的持续升级成本。

## PM/Codex 历史基线的优势

- **Observed：** Mode A/B/C 同时覆盖真实操作、产品/流程建设和研究/报告，不会把每个请求都当 feature build。
- **Policy：** 小型、边界清晰的 Mode B 使用**紧凑路径**；Mode A 和 Mode C 绕开 Spec Kit；治理深度跟随影响、依赖和回滚风险。
- **Observed：** 产品前置框架覆盖目标、影响、角色、权限、状态转移、数据边界和验收。
- **Observed：** 操作纪律优先真实运行、**诚实状态**（`done`、`partial`、`clean-skip`、`blocked` 或 `not-done`）、精确错误与**新鲜验证**，不从陈旧产物推断完成。
- **Observed：** 兼容的本地 skill 可执行 TDD、子代理审查和完成前复核；Superpowers 可兼容，但不随仓库分发。
- **Policy：** 隐私、备份、回滚、外部写入授权和发布门禁可以严于任何一套规格体系。

## PM/Codex 历史基线的限制

- **Assessment：** 工程原则和产物历史上分散于 `AGENTS.md`、skills、带日期设计、项目文档与对话。
- **Observed：** 基线缺少一个统一原生的 `clarify / checklist / analyze` 生命周期，以及 constitution 到 implement 的标准产物链。
- **Assessment：** 需求到计划、测试的覆盖更依赖**人工追踪**与项目特定 reviewer 证据。
- **Assessment：** legacy 文档和 Codex 本地规则的跨 Agent 可移植性弱于标准项目本地 Spec Kit 产物。
- **Assessment：** “重大”仍是语义规模判断；若未明确影响和风险，边界任务可能路由不一致。
- **Observed：** legacy **结构 validator** 只证明文件和章节齐备，不证明语义质量、实现正确或工作完成。

## 融合前后差异

| 融合前 | 缺口 | 融合后 |
|---|---|---|
| PM 模式覆盖所有任务 | 重大 Mode B 的原生 SDD 生命周期不足 | 重大 Mode B 条件交给固定原生 Spec Kit |
| legacy 规格和本地 validator | 生态兼容和跨 Agent 可移植性较弱 | fresh/native 使用标准 `.specify` 产物 |
| 主要依靠用户提醒是否采用深度规格 | 容易忘记启用 Spec Kit | 全局规则条件自动选路 |
| 本地执行、安全和完成验证较强 | Spec Kit 本身不负责全部本地护栏 | 原有护栏继续包围原生流程 |
| 单层维护简单 | 没有 native/legacy 状态保护 | Router 显式识别并阻断 partial/mixed |

这种变化增加了治理深度，不等于已经测得效率提升。速度、缺陷率或跨平台改善在有定义的真实项目比较前均为 **Unverified**。

## 混合方案自身的收益与代价

**收益：** control plane 让操作和研究任务保持轻量，同时让重大产品工作获得持久规格产物；状态门禁保护 legacy 权威、固定来源，并显式暴露 partial/mixed；既有隐私和完成证明规则继续生效。**Assessment / Policy。**

**代价：** 需要维护两个 skill、一份 vendored upstream bundle、双语文档、状态分类、来源校验和两族测试；用户还要理解任务类型、项目状态、规格权威和完成证据之间的区别。**Assessment。**

**残余风险：** 语义路由仍可能误判边界场景，上游升级可能改变模板或阶段行为，通过结构/比较合同也可能遗漏真实项目故障；必须用明确状态和新鲜证据约束这些边界。**Assessment / Unverified。**

## 场景路由矩阵

| 场景 | 路由 | 结果或不变量 |
|---|---|---|
| 运行既有操作或 automation | Mode A | 安全运行并验证；不初始化 Spec Kit |
| 研究、比较、评估或报告 | Mode C | 默认只读；不初始化 Spec Kit |
| 边界清晰、低风险的产品修复 | 小型 Mode B | 完成必要影响和验收框架后走紧凑路径 |
| fresh 项目的重大 Mode B | Router → native bootstrap | `done / native / bootstrap`；从 constitution 开始 |
| 完整 native 项目的重大 Mode B | Router → native resume | `clean-skip / native / resume`；从首个未完成阶段继续 |
| legacy 项目的重大 Mode B | Router → legacy | `clean-skip / legacy / use-legacy`；保留 `specs/constitution.md` |
| native tree 不完整 | 阻断 | 报告已有/缺失路径，不静默补齐 |
| native 与 legacy 权威共存 | 阻断 | 报告 mixed，要求显式迁移决定 |
| 另一种看似完整但不兼容的 integration | 阻断 | 保留现状，未经授权不覆盖或迁移 |

条件自动路由不是授权。路由不会批准外部写入、敏感数据访问、部署、付费或不可逆迁移。

## 采用与替换结论

> Spec Kit 更擅长让规格相互关联；PM Workflow Modes 更擅长判断何时需要深度规格，并让计划之后的执行、验证和交付保持可靠。

因此采用混合方案，**不替换**任一层。PM Workflow Modes 保持 control plane，Spec Kit Router 保持 state gate，固定原生 Spec Kit 只作为重大 fresh/native Mode B 的 execution engine。

该结论也排除同时运行两套规格权威。一个项目只接受一个权威：native `.specify` 或 legacy `specs/constitution.md`，不能同时接受两者。

## 来源与核验日期

Verified on: 2026-07-17

- 官方上游仓库：[github/spec-kit](https://github.com/github/spec-kit)
- 官方固定 release：[Spec Kit v0.12.16](https://github.com/github/spec-kit/releases/tag/v0.12.16)，观察到 tag commit `7cd8953696ac0b31cadafda9e0da059192674c60`
- 固定版本 workflow 与命令清单：[`README.md` at v0.12.16](https://github.com/github/spec-kit/blob/v0.12.16/README.md)
- 固定版本完整流程指南：[`docs/quickstart.md` at v0.12.16](https://github.com/github/spec-kit/blob/v0.12.16/docs/quickstart.md)
- 固定版本 SDD 说明：[`spec-driven.md` at v0.12.16](https://github.com/github/spec-kit/blob/v0.12.16/spec-driven.md)
- 固定版本命令模板：[`templates/commands` at v0.12.16](https://github.com/github/spec-kit/tree/v0.12.16/templates/commands)
- 仓库分发的 control plane：[`pm-workflow-modes`](../skills/pm-workflow-modes/SKILL.md)
- 仓库分发的 state gate 与固定引擎桥接器：[`spec-kit-router`](../skills/spec-kit-router/SKILL.md)
- 仓库架构和路由合同：[Architecture](ARCHITECTURE.md)、[Routing](ROUTING.md)
- 固定来源与完整性记录：[vendored manifest](../skills/spec-kit-router/assets/spec-kit-0.12.16/manifest.json)
- 本地合同证据：[comparison contract](../tests/test_comparison_contract.py)、[documentation contract](../tests/test_documentation_contract.py) 与 [router tests](../skills/spec-kit-router/tests/)

以上 release、tag、README、workflow 文档和命令模板均在核验日以只读方式检查。本文不把任何有时效性的 issue 状态写成永久能力结论；公开 package 后续的平台与真实项目结果只按证据陈述，不从上游文档外推。
