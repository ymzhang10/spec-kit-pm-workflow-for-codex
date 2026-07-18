# Spec Kit × PM Workflow for Codex 公开仓库设计

**日期：** 2026-07-17
**状态：** 书面规格已获批准，实施计划已编制
**目标仓库名：** `spec-kit-pm-workflow-for-codex`

## 1. 目标

建立一个可公开分享、可本地验证的 Codex 社区工作流仓库，将两套互补能力组合为“双层条件自动工作流”：

1. `pm-workflow-modes` 作为任务控制平面，负责 Mode A/B/C 分型、规模判断，以及影响、角色、权限、状态、数据边界和验收框架。
2. `spec-kit-router` 作为原生 Spec Kit 桥接器和状态门禁，只把重大 Mode B 安全交给固定版本的原生 GitHub Spec Kit。
3. 工作流不覆盖或取消使用者既有的隐私、授权、备份、真实执行和完成验证规则；自动选路不扩大权限。

项目对外名称为 **Spec Kit × PM Workflow for Codex**，中文名为**面向 Codex 的 Spec Kit × PM 混合工作流**。核心定位语为：

> 需要深度规格时自动进入 Spec Kit，不需要时保持轻量。

## 2. 非目标

首个公开版本不做以下事情：

- 不 fork、重写或冒充 GitHub Spec Kit。
- 不把所有任务一律送入 Spec Kit。
- 不在一个项目中同时维护 native `.specify` 与 legacy `specs/constitution.md` 两套规格权威。
- 不用 `checklist`、`analyze` 或 `converge` 代替真实测试、构建、运行和验收。
- 不自动获得安装、认证、付费、外部写入、部署或不可逆迁移授权。
- 不随仓库捆绑 Superpowers 或个人化项目规则；只说明兼容关系。
- 不在首版提供会自动覆盖全局 `AGENTS.md` 的安装器。
- 不在未经验证时宣称跨平台完整支持或效率提升。

## 3. 用户与成功标准

### 3.1 目标用户

- 使用 Codex 处理软件、产品或复杂流程建设的个人开发者和团队。
- 已有轻量任务路由，但希望重大项目自动进入标准化 SDD 生命周期的用户。
- 已有 legacy 规格资产，希望避免静默迁移或双重权威的用户。
- 重视隐私、回滚、外部写入授权和真实完成证据的用户。

### 3.2 成功标准

- 用户无需在重大 Mode B 请求中主动提到 Spec Kit，系统仍能正确进入原生流程。
- 小修复、Mode A 和纯 Mode C 不创建 `.specify`。
- fresh、native、legacy、partial、mixed、unsupported 状态均有确定、可验证的处理结果。
- 公共仓库能解释两套体系各自的优缺点，以及为什么选择融合而不是替换。
- 安装文档不会覆盖用户的全局配置，且明确提供备份、卸载和恢复路径。
- 发布包不包含本机绝对路径、个人 memory、日志、凭据、敏感数据或无关技能。
- 自有代码、第三方资产、许可证和版本来源能够分别追踪。

## 4. 架构

整体架构称为 **Two-Layer Conditional Workflow / 双层条件自动工作流**。

```text
AGENTS.md 全局自动触发
        ↓
pm-workflow-modes
├── Mode A → 真实运行与验证
├── Mode C → 研究、比较与报告
├── 小型 Mode B → 紧凑实施路径
└── 重大 Mode B
        ↓
spec-kit-router
├── fresh  → bootstrap → 原生 speckit-*
├── native → resume    → 原生 speckit-*
├── legacy → PM legacy 规格治理
└── partial / mixed / unsupported → blocked
```

### 4.1 核心不变量

- “混合”发生在路由和治理层，不表示混用两套规格资产。
- 一个项目在同一时刻只能有一个规格权威：native `.specify` 或 legacy `specs/constitution.md`。
- `AGENTS.md` 的安全、隐私、授权和结果真实性规则高于项目规格流程。
- PM 层决定任务类型和治理强度；Router 层决定项目状态和原生流程入口；原生 `speckit-*` 负责规格生命周期。
- 结构校验只证明结构，语义审查只证明语义一致性；实现完成必须有新鲜的执行证据。

## 5. 组件边界

| 组件 | 公开定位 | 主要职责 | 是否随仓库分发 |
|---|---|---|---|
| `pm-workflow-modes` | 任务控制平面与产品治理核心 | A/B/C 分型；影响、状态、权限、数据和验收框架；legacy 治理 | 是 |
| `spec-kit-router` | 原生 Spec Kit 桥接器和状态门禁 | 重大 Mode B 复核；项目状态识别；bootstrap、resume、legacy 或 block | 是 |
| 固定 Spec Kit `v0.12.16` 资产 | 原生规格执行引擎 | Constitution 到 Implement 的项目本地技能和模板 | 是，保留上游归属 |
| `AGENTS.md` 示例 | 全局自动激活入口 | 无需用户点名即可启用条件路由 | 是，仅提供可合并片段 |
| Superpowers | 可选实现与验证伴侣 | TDD、计划执行、审查和完成前验证 | 否，不得暗示为内置能力 |
| 项目级规则 | 使用者自己的领域门禁 | 医疗、财务、发布、数据新鲜度等项目约束 | 否 |

两个公开 skill 保持现有调用标识 `$pm-workflow-modes` 和 `$spec-kit-router`，避免破坏触发合同、文档交叉引用和测试。

## 6. 路由与状态处理

| 输入情形 | PM 选择 | Router 结果 | 后续动作 |
|---|---|---|---|
| Mode A 操作 | Mode A | 不调用 | 运行真实工作流并验证结果 |
| 纯 Mode C 研究 | Mode C | 不调用 | 保持研究/报告路径，默认只读 |
| 小型 Mode B | 紧凑路径 | 不调用 | 完成必要影响和验收后直接实施 |
| 重大 fresh Mode B | 重大 Mode B | `done / native / bootstrap` | 初始化固定原生资产，从 constitution 开始 |
| 重大 native Mode B | 重大 Mode B | `clean-skip / native / resume` | 从第一个未完成阶段恢复 |
| 重大 legacy Mode B | 重大 Mode B | `clean-skip / legacy / use-legacy` | 保留 legacy 权威，不静默迁移 |
| partial | 重大 Mode B | `blocked` | 报告已有项、缺失项和冲突，等待明确处置 |
| mixed | 重大 Mode B | `blocked` | 报告双重权威，不猜测优先级 |
| unsupported integration | 重大 Mode B | `blocked` | 保留现状，只有显式授权后才能迁移 |

bootstrap 只处理项目本地固定资产，不访问网络、不执行项目代码、不运行 `git init`、不提交、不推送。输出只接受一个结构化 JSON 帧；预期阻断和真实失败必须如实区分。

## 7. 公开仓库结构

```text
spec-kit-pm-workflow-for-codex/
├── README.md
├── README.zh.md
├── LICENSE
├── NOTICE
├── THIRD_PARTY_NOTICES.md
├── CHANGELOG.md
├── CONTRIBUTING.md
├── SECURITY.md
├── docs/
│   ├── INSTALLATION.md
│   ├── ARCHITECTURE.md
│   ├── ROUTING.md
│   ├── COMPARISON.md
│   ├── COMPARISON.zh.md
│   ├── MIGRATION.md
│   ├── PUBLISHING.zh.md
│   ├── decisions/
│   │   └── 0001-adopt-hybrid-workflow.md
│   └── superpowers/
│       ├── specs/
│       └── plans/
├── examples/
│   ├── AGENTS.spec-kit-pm-workflow.md
│   └── acceptance-prompts/
├── skills/
│   ├── pm-workflow-modes/
│   └── spec-kit-router/
├── scripts/
│   ├── validate.sh
│   └── validate_public_repo.py
└── .github/
    └── workflows/
        └── validate.yml
```

公开仓库必须从经过白名单复制的新目录构建，禁止直接复制或发布整个本机技能目录。

## 8. 比较文档设计

### 8.1 推荐的信息分层

采用三层表达，避免 README 过长，也避免完整研究结论被藏在附录：

1. `README.md` / `README.zh.md`：五行摘要表、核心结论和完整报告链接。
2. `docs/COMPARISON.md` / `docs/COMPARISON.zh.md`：完整双语比较、优缺点、融合前后差异和适用边界。
3. `docs/decisions/0001-adopt-hybrid-workflow.md`：固定“融合而不是替换”的长期架构决策。

### 8.2 比较基线

完整比较必须明确三列对象，不能把历史“现有系统”偷换成单个 skill：

- **原生 GitHub Spec Kit**：首版以固定的 `v0.12.16` 及其对应官方资料为事实基线。
- **原有 PM/Codex 工作体系**：历史基线包含全局 `AGENTS.md`、`pm-workflow-modes`、可选 Superpowers 以及项目级规则。
- **本项目的混合方案**：实际随仓库分发的两个 skill、固定 Spec Kit 资产和最小 AGENTS 示例。

比较中涉及 Superpowers、个人备份发布规则或项目级领域门禁时，必须标注为“兼容但不随仓库分发”，不能把兼容能力写成内置能力。

### 8.3 README 摘要表

| 维度 | GitHub Spec Kit | PM Workflow Modes | 混合后的职责 |
|---|---|---|---|
| 核心范围 | 规格驱动的软件/产品建设 | 操作、产品、研究三类任务 | 先按任务类型选路，再决定规格深度 |
| 最适场景 | 重大、多模块 Mode B | Mode A、Mode C、小型 Mode B 和前置产品治理 | 重大 fresh/native Mode B 进入原生 Spec Kit，legacy 保留原权威 |
| 主要优势 | 标准化、可移植、阶段明确、规格可执行 | 真实运行、诚实状态、隐私、备份、影响/状态/验收治理 | 保留本地护栏并获得原生 SDD 生命周期 |
| 主要代价 | 对小任务、运维和纯研究偏重 | 深度规格生命周期和生态可移植性较弱 | 路由、版本、文档和双技能测试成本增加 |
| 自动化边界 | 原生阶段化流程 | 语义任务分型与授权护栏 | 条件自动，不取消澄清、审批和外部写入门禁 |

### 8.4 完整比较维度

`COMPARISON` 文档必须覆盖此前研究的全部 14 个维度，并增加融合方案列和证据性质列：

1. 项目原则与权威层级。
2. 产品规格与用户故事。
3. 独立澄清阶段。
4. 技术计划、研究、数据模型和契约。
5. 任务拆解、阶段和并行标签。
6. 需求到计划、任务、测试和验收的追踪。
7. 自动验证与真实执行证据。
8. TDD 强度。
9. 子代理、代码审查和 review package。
10. 隐私、敏感数据和外部写入。
11. checkpoint、回滚、发布与远程写入。
12. 小任务的时间和产物成本。
13. 跨工具、跨 Agent 可移植性。
14. 本地安装、实测与成熟度。

另外补充：任务类型/规模路由、legacy 兼容、错误恢复、学习成本、上游升级成本和融合方案自身的误路由风险。

### 8.5 双方优缺点

Spec Kit 的优势必须包括固定产物协议、显式需求编号、产品与技术分离、`clarify` / `checklist` / `analyze` 分工、research / model / contracts 产物、任务归属、规格持久化和跨 Agent 可移植性。

Spec Kit 的限制必须包括语义判断仍依赖模型、默认测试要求不能替代强制 TDD、checklist 不是实现验证、converge 不是完成证明、长任务上下文成本、workflow 不是安全沙箱、不能替代隐私/备份/外部写入门禁，以及固定上游版本的维护成本。

PM/现有体系的优势必须包括 Mode A/B/C 路由、产品前置治理、紧凑路径、真实运行、诚实状态、TDD/审查/fresh verification、隐私、备份、回滚和授权门禁。

PM/现有体系的限制必须包括工程原则和产物历史上较分散、缺少统一原生 `clarify` / `analyze` 生命周期、追踪较依赖人工、legacy 可移植性较弱、重大程度含语义判断，以及结构 validator 不能证明语义或实现完成。

### 8.6 融合前后差异

| 融合前 | 缺口 | 融合后 |
|---|---|---|
| PM 模式覆盖所有任务 | 重大 Mode B 的原生 SDD 生命周期不足 | 重大 Mode B 自动交给固定原生 Spec Kit |
| legacy 规格和本地 validator | 生态兼容和跨 Agent 可移植性较弱 | fresh/native 使用标准 `.specify` |
| 主要依靠用户提醒是否采用深度规格 | 容易忘记启用 Spec Kit | 全局规则条件自动选路 |
| 本地执行、安全和完成验证较强 | Spec Kit 本身不负责全部本地护栏 | 原有护栏继续包围原生流程 |
| 单层维护简单 | 没有原生/legacy 状态保护 | Router 显式识别并阻断 partial/mixed |

### 8.7 证据标签

比较文档统一使用：

- `Observed`：仓库代码、官方文档、测试或真实运行直接证明。
- `Assessment`：基于架构和工作量推导的优缺点。
- `Policy`：本项目主动选择的安全、路由或兼容策略。
- `Unverified`：尚未跨平台、跨版本或在真实项目中验证的主张。

不得把预期效率、质量改善或兼容性推断写成已证实结果。

### 8.8 历史结论更新

此前报告中的两项结论不能原样复制：

- “Spec Kit 本机尚未安装、Codex 链路未验证”已被本机 bootstrap、自动路由和恢复验收取代。
- Codex 上游兼容性、内置 workflow 完整性和公开 issue 状态具有时效性，发布前必须重新核查并注明核查日期。

## 9. 安装、升级与卸载

首版使用透明的手工安装流程：

1. 运行仓库自检。
2. 将两个 skill 复制到 `${CODEX_HOME:-$HOME/.codex}/skills/`，保留隐藏目录和可执行位。
3. 备份用户已有 `AGENTS.md`。
4. 将最小示例片段合并，而不是覆盖全局文件。
5. 新开 Codex 任务刷新技能发现。
6. 运行正向和反向验收提示词。

卸载必须只删除本仓库安装的两个 skill，并指导用户从备份恢复或手工删除 AGENTS 片段。不得删除项目已经生成或用户已修改的 `.specify`、`.agents` 或 legacy 规格资产。

升级固定 Spec Kit 版本时必须重新获取官方资产，更新 manifest、source tag/commit、哈希、上游 LICENSE 和第三方声明，并重新执行全部测试。升级不能静默覆盖现有项目资产。

## 10. 错误处理与安全

- partial、mixed 和 unsupported 状态默认阻断，不静默补齐、删除或迁移。
- symlink、路径逃逸、资产哈希失败、并发锁和写入失败必须产生稳定原因码。
- bootstrap 写入必须使用 staging 和回滚；失败后检查是否残留 partial 状态。
- `--dry-run` 不创建锁、缓存、目录或 staging。
- 任何外部写入、部署、真实发送、认证、付费或敏感数据处理继续服从上层授权门禁。
- README 不使用“完全自动”“零人工干预”“保证质量”“适用于所有项目”等不可证实表述。
- 公开文案固定声明：独立社区集成，不隶属于 GitHub 或 OpenAI，也未获其背书。

## 11. 许可证与第三方归属

- 仓库自有路由、文档和验证代码采用 MIT License。
- 固定 Spec Kit 资产保留原始 GitHub MIT License。
- `THIRD_PARTY_NOTICES.md` 记录上游仓库、版本、tag、commit、bundle digest 和资产范围。
- 根级 LICENSE 不替代资产目录中的上游许可证。
- 不使用 GitHub 或 OpenAI logo，不在项目名称中使用 `Official`。
- `Spec Kit`、`GitHub`、`Codex` 和 `OpenAI` 只用于说明来源与兼容对象。

## 12. 测试与发布验证

发布前必须通过：

- `spec-kit-router` 全量单元测试。
- `pm-workflow-modes` 全量单元测试。
- 两个 skill 的结构校验。
- vendored asset manifest、文件哈希、bundle digest 和上游 LICENSE 校验。
- Shell 语法和可执行位校验。
- 公共敏感信息扫描：绝对本机路径、用户名、凭据模式、memory、日志、备份和临时文件。
- README、文档和相对链接检查。
- fresh bootstrap、native resume、legacy continuation、partial/mixed/unsupported block 验收。
- 小修复、Mode A 和 Mode C 不初始化的反向验收。
- 安装、卸载和备份恢复的隔离 HOME 验收。

当前本机已有 Router 42/42、PM 34/34 及正反向路由验收记录，但公开仓库必须在复制和泛化后重新运行，不能直接把历史通过当作新仓库发布证明。未经其他平台真实验证，首版只声明 macOS 已验证，其他平台为未验证或社区反馈状态。

## 13. 架构决策记录

`docs/decisions/0001-adopt-hybrid-workflow.md` 固定以下决定：

> 采用互补集成而不是系统替换。PM Workflow Modes 决定任务采用何种工作模式，Spec Kit Router 只把重大 Mode B 安全交接给原生 Spec Kit。融合不扩大授权，也不允许 native 与 legacy 规格权威并存。

该 ADR 同时记录未采用方案及原因：

- 整体用 Spec Kit 替换现有体系：会失去或弱化本地执行、安全和验证护栏。
- 两套体系无路由直接并存：会产生双规格、双计划和双实现入口。
- 所有任务强制 Spec Kit：对小修复、运维和研究任务成本不合理。
- 自研仿制 Spec Kit：增加维护成本并失去上游兼容性。

## 14. 实施边界与顺序

书面规格复核通过后，实施计划按以下顺序展开：

1. 建立仓库元数据、许可证和公开安全基线。
2. 通过白名单复制并泛化两个 skill，保留隐藏资产和文件模式。
3. 编写双语 README、比较报告、架构、路由、安装、迁移和 ADR。
4. 添加公共安全扫描、统一验证脚本和 GitHub Actions。
5. 在隔离 HOME 中完成安装与路由验收。
6. 创建本地验证提交和发布清单。
7. 只有获得首次建仓/首次推送的明确确认后，才创建 GitHub 远程仓库。

## 15. 验收条件

- 项目名称、README 和文档一致使用 **Spec Kit × PM Workflow for Codex**。
- 两个 skill 在仓库中均为一等核心，并保持原调用标识。
- README 有紧凑比较摘要；双语 `COMPARISON` 有完整 14 维矩阵、双方优缺点、融合前后和融合自身成本。
- 比较文档明确区分历史现有体系、仓库实际分发能力和可选兼容能力。
- native 与 legacy 单一权威规则在技能、文档和测试中一致。
- 许可证、第三方归属、版本和资产哈希可验证。
- 公共安全扫描不发现本机路径、个人信息、密钥或无关文件。
- 全量测试、正反向路由、安装和卸载验收通过。
- 未经明确授权不创建远程仓库、不推送、不发布 Release。
