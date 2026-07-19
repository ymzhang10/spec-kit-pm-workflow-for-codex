# Spec Kit × PM Workflow for Codex

> 需要深度规格时自动进入 Spec Kit，不需要时保持轻量。

[English](README.md)

这是一个面向 Codex 的独立社区工作流：PM Workflow Modes 负责按任务类型、影响和风险选路，Spec Kit Router 将重大 fresh/native Mode B 安全交给固定版本的原生 GitHub Spec Kit。本项目不隶属于 GitHub 或 OpenAI，也未获其背书。

社区项目版本：**v0.1.0**。固定的上游执行引擎版本：**GitHub Spec Kit v0.13.0**。两套版本号彼此独立。

中文公开名称：**面向 Codex 的 Spec Kit × PM 混合工作流**。

## 为什么需要混合工作流

Spec Kit 擅长连接可持久的规格产物；PM Workflow Modes 擅长判断请求属于哪类任务，以及需要多少治理。本仓库将两层组合，而不是强迫每个任务进入同一套流程。

## 摘要比较

| 维度 | GitHub Spec Kit | PM Workflow Modes | 混合后的职责 |
|---|---|---|---|
| 核心范围 | 规格驱动的软件/产品建设 | 操作、产品、研究三类任务 | 先按任务类型选路，再决定规格深度 |
| 最适场景 | 重大、多模块 Mode B | Mode A、Mode C、小型 Mode B 和前置产品治理 | 重大 fresh/native Mode B 进入原生 Spec Kit，legacy 保留原权威 |
| 主要优势 | 标准化、可移植、阶段明确、规格可执行 | 真实运行、诚实状态、隐私、备份、影响/状态/验收治理 | 保留本地护栏并获得原生规格驱动开发生命周期 |
| 主要代价 | 对小任务、运维和纯研究偏重 | 深度规格生命周期和生态可移植性较弱 | 增加路由、固定版本、文档和双技能测试成本 |
| 自动化边界 | 原生阶段化流程 | 语义任务分型与授权护栏 | 条件自动，不取消澄清、审批和外部写入门禁 |

完整的证据标签与多维比较见[完整比较](docs/COMPARISON.zh.md)。

## 两层如何协作

`pm-workflow-modes` 是外层任务控制平面：它区分 Mode A 操作、Mode B 产品/流程建设和 Mode C 研究，并以合适深度补齐影响与验收。只有重大 Mode B 才交给内层 `spec-kit-router`；Router 根据项目状态安全 bootstrap 或 resume 固定版原生 Spec Kit，保留 legacy 权威，或对含糊状态返回 `blocked`。

这里的自动是条件自动选路：用户不必在每次重大 Mode B 中记得点名 Spec Kit，但重大歧义、审批或新授权仍会让流程暂停。

## 快速决策表

| 输入 | PM 路径 | Router 结果 | 下一步 |
|---|---|---|---|
| Mode A 操作 | Mode A | 不调用 | 安全运行真实工作流并验证观测结果 |
| 纯 Mode C 研究 | Mode C | 不调用 | 保持研究/报告路径，默认只读 |
| 小型 Mode B | 紧凑 Mode B | 不调用 | 完成必要影响和验收后直接实施 |
| 重大 fresh Mode B | 重大 Mode B | `done / native / bootstrap` | 创建固定版原生资产，从 constitution 开始 |
| 重大 native Mode B | 重大 Mode B | `clean-skip / native / resume` | 从第一个未完成的原生阶段恢复 |
| legacy Mode B | 重大 Mode B | `clean-skip / legacy / use-legacy` | 保持 `specs/constitution.md` 的权威，不静默迁移 |
| `partial` / `mixed` / `unsupported` | 重大 Mode B | `blocked` | 保留文件，报告冲突，等待明确恢复指示 |

## 包含内容

- `skills/pm-workflow-modes/`：Mode A/B/C 选路、PM 框架和 legacy 治理。
- `skills/spec-kit-router/`：项目状态分类、确定性 bootstrap 和原生 resume 路由。
- `skills/spec-kit-router/assets/spec-kit-0.13.0/`：固定的 `v0.13.0` 原生 bundle，包含上游归属与完整性元数据。
- `examples/AGENTS.spec-kit-pm-workflow.md`：可合并的双层激活片段。
- 仓库与技能合同测试，以及技能自带的 `validate_mode_b_spec.py` 和 `bootstrap_spec_kit.py` 验证脚本。

## 不包含内容

- Superpowers；它是可兼容但不随仓库分发的执行护栏。
- 用户自定义的隐私、备份、发布或领域项目规则。
- 自动覆盖用户全局 `AGENTS.md` 的安装器。
- 安装、认证、付费、外部写入、部署或不可逆操作权限。
- GitHub 或 OpenAI 的背书、隶属关系或官方产品声明。

## 安装

见[安装说明](docs/INSTALLATION.md)。

## 架构与路由

见[架构](docs/ARCHITECTURE.md)、[路由](docs/ROUTING.md)和[完整比较](docs/COMPARISON.zh.md)。

## 安全与权威边界

自动选路不扩大授权。本地 bootstrap 和规格编写不等于获得新安装、认证、付费、敏感数据处理、外部写入、部署或不可逆迁移的授权。项目和用户规则继续有效。

一个项目只有一个可接受的规格权威：native `.specify` 或 legacy `specs/constitution.md`。工作流不会静默合并、修复、删除或迁移冲突的用户文件。结构校验和规格审查不能代替新鲜的测试、构建、运行与验收证据。

bundle manifest 会区分 Git 存储权限与安装后的运行权限。上游 workflow registry 以可移植方式存储，但 bootstrap 安装时强制为 `0600`，并在成功返回前核验该隐私权限。

## 验证

合同与单元测试覆盖两个技能、固定 bundle、双层激活和公开文档合同。本地验证运行于 macOS，GitHub Actions 则在 macOS 与 Ubuntu 上执行公开矩阵。每次 Release 仍必须对其精确 commit 获得新鲜 CI；该运行成功前，Release 平台结果仍为 `Unverified`，仅配置矩阵不构成执行证据。

## 许可证与归属

仓库自有代码与文档采用 [MIT License](LICENSE)。固定 Spec Kit 资产保留上游许可与来源；详见[第三方声明](THIRD_PARTY_NOTICES.md)。`Spec Kit`、`GitHub`、`Codex` 和 `OpenAI` 仅用于说明上游或兼容技术。
