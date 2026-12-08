# Forge Agent 功能横向对比与设计来源

Forge 基线为 `dev@b678735`。本文按具体功能对照 Codex、DeepSeek Harness、Pi Agent、Claude Code，并在 RepoMap、终端和评测处补入对应项目。**明确参考**表示 Forge 设计稿写出了来源和采用范围。**使用体验启发**表示作者在复盘中明确提到的启发。**机制对照**表示已有调研或本次核对发现了可比较的设计，采纳关系待考。

## 有明确来源的功能

| Forge 功能 | 设计参考 | Forge 的落地 |
| --- | --- | --- |
| Worker 后台派发和结果交付 | **DeepSeek Harness** 的 managed delegation。参考异步交付，让发起方可以在等待结果期间推进自己的步骤。 | `delegate_tasks` 在后台模式先返回 Worker ID。结果摘要在主 Agent 下一次模型决策时送达，完整结果通过 `worker_wait` 领取。Forge 的预算预留、超时部分交付、工作区快照和恢复去重由自己的运行时负责。[Forge 设计](worker-delegation-proposal.md) · [当前实现](workers.md) · [DeepSeek 源文](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/subagent/tool-subagent/README.md#managed-delegation) |
| Worker 任务范围和角色提示词 | **Claude Code** 的子代理范围与专用提示词，**Pi Agent** 的子代理扩展示例。 | 由主 Agent 选择 `explorer`、`test_analyst` 或 `reviewer`，写清问题、证据与完成条件。Coordinator 按角色限制工具和预算，Worker 做只读分析，主 Agent 负责改动与验收。[Forge 设计](worker-delegation-proposal.md) · `src/agent/coordinator.py` · [Claude Code 子代理](https://code.claude.com/docs/en/sub-agents) · [Pi 扩展示例](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/examples/extensions/subagent/README.md) |
| CLI Markdown、Diff、主题与长输入 | **Codex CLI** 的高亮、主题、外部编辑器和屏幕模式是设计稿中的交互参考。 | Forge 在原终端滚动历史内用 Rich 显示 Markdown 和 Diff，保留 prompt_toolkit 输入和外部编辑器绑定。[Forge 设计合同](12-CLI-Terminal-UI-架构.md) · [CLI 实现](terminal-ui.md) · [Codex CLI](https://learn.chatgpt.com/docs/codex/cli) |
| CLI 状态、输入区与斜杠命令 | **Claude Code** 的状态栏，**Gemini CLI** 的稳定输入与刷新，**Aider** 的命令入口。 | Forge 底部状态显示审批模式、模型与会话用量。局部 Live 区域在确认或回到输入前撤下，`/diff`、`/status` 和模型选择沿用命令式入口。[Forge 设计合同](12-CLI-Terminal-UI-架构.md) · [CLI 实现](terminal-ui.md) · [Claude Code 状态栏](https://code.claude.com/docs/en/statusline) · [Gemini CLI 渲染设计](https://developers.googleblog.com/en/making-the-terminal-beautiful-one-pixel-at-a-time/) · [Aider 命令](https://aider.chat/docs/usage/commands.html) |

项目记忆还有一条**使用体验启发**。跨任务沿用工作区知识的需求影响了 Forge 的长期项目记忆设计。Forge 具体采用项目身份定位、候选写入、相关性检索及验收后晋升。Codex 的 `AGENTS.md`、Claude Code 的 `CLAUDE.md` 和 auto memory 可以用来比较注入时机和使用体验。DeepSeek 的项目记忆例子来自社区讨论，适合作为社区实现对照。[Forge 项目记忆](project-memory.md) · `src/project_memory/writer.py` · [Codex 项目指令](https://learn.chatgpt.com/docs/agent-configuration/agents-md) · [Claude Code 项目记忆](https://code.claude.com/docs/en/memory) · [DeepSeek 社区讨论](https://github.com/deepseek-ai/deepseek-harness/discussions/484)

## 按功能横向对比

表中外部机制用于解释同一工程问题的不同解法。Claude Code 一列依据官方公布的行为。留空表示本次没有为该格采集对应证据。

| 具体功能 | Forge 当前实现 | Codex | DeepSeek Harness | Pi Agent | Claude Code |
| --- | --- | --- | --- | --- | --- |
| 主循环与多入口复用 | Python `Agent` 执行模型和工具循环，`ExecutionRunner` 统一任务生命周期与验收，Chat 有独立会话层。 | App Server 对客户端暴露 Thread、Turn、Item、事件与审批请求。 | Session、System Prompt、工具管线和 Agent Loop 由不同插件及能力接口负责。 | `agent-loop` 管模型、工具、steering 和 follow-up，coding agent 用 `AgentSession` 接会话与交互。 | 公开工作流是收集上下文、执行、验证，CLI 和程序化模式提供不同入口。 |
| 子 Agent 生命周期 | Coordinator 配角色与预算，后台线程池执行，结果回到发起的 Run 或 Chat 轮次。Trace 分别记录结果就绪、摘要实际送达和显式领取。 | 子代理按角色启动并独立运行，主线程可等待、收集结果。 | Managed delegation 管子任务生命周期及异步投递。 | 仓库的子代理扩展示例以专用角色执行范围明确的任务。 | 可用专用 prompt、工具白名单与前台或后台运行来配置子代理。 |
| 工具校验、审批与 Hook | `ToolExecutor` 串起参数、Hook、权限和执行结果。交互审批与实际执行环境各有职责。 | 按审批策略、沙箱权限与执行规则决定是否询问用户和如何执行。 | 独立工具注册表，执行前、执行、执行后分别经过管线。 | 通过参数校验与 before/after tool 扩展点控制调用。 | Permissions 提供授权规则，`PreToolUse` 可干预工具调用，`PostToolUse` 可反馈结果。 |
| 计划、停机与验收 | Planning 与 Recovery 在运行时维护计划和恢复决策。Agent 完成门禁检查任务证据，Runner 还能单独运行路径验收和 Verifier。 | 旧审查核对了 turn loop 中自然准备结束时的 Stop Hook。 | 公开 turn flow 有 `src/agent/turn-stopping` 扩展点。 | 旧审查核对了工具轮结束后可由宿主参与决策的 `finishTurn`。 | `Stop` hook 可以阻止当前轮结束并要求继续。 |
| 上下文压缩 | 完整历史、发给模型的视图、原始归档分别保存。可先裁剪工具输出，再生成带来源的摘要。 | 会话可压缩。旧审查比较的是 turn 生命周期和注入位置。 | 公开 turn flow 从 Session Event Log 派生请求历史，包含压缩后的上下文重建。 | Session 层处理 compaction，同时保留 core loop 与宿主的分工。 | 官方说明会话长时进行 compaction，项目指令和记忆有各自加载机制。 |
| 会话恢复与外部副作用 | SQLite 保存检查点和操作日志。已提交结果可复用。命令或远端操作的效果未知时，进入单独的核查与处置路径。 | App Server 提供 thread resume/fork 与事件接口。可比较会话续接语义。 | Session Event Log 保留可重载的会话事实，并区分运行时事件。 | Session 层管理会话历史与交互状态。 | 支持继续、恢复和派生会话。可比较用户看到的会话恢复行为。 |
| Skills 与 MCP | Skill Catalog 发现元数据，Runtime 按需载入正文和引用。MCP Manager 发现工具，Adapter 接入 Forge 工具注册与执行。 | 用 `SKILL.md` 描述工作流程，可配置 MCP server 扩展工具。 | 官方架构用 capability 接口接入扩展，按作用域组织工具和 prompt。 | core 提供扩展点，coding agent 可通过扩展封装能力。 | Skills 提供按需加载的说明，MCP 可接外部工具。 |

用“派一个只读 Worker 审查 diff”来对照，DeepSeek 给 Forge 的参考是先派发、后送达。Claude Code 与 Pi 给的是怎样把审查任务和角色提示写清楚。Codex 是消息流和子代理生命周期的对照。Forge 侧可以沿同一个 Worker ID 核对结果就绪、摘要送入模型请求和完整结果领取，三个事件分别回答了结果能否取用、主模型是否收到、主 Agent 是否显式读取。[Forge Worker Trace](workers.md) · [Codex 子代理](https://learn.chatgpt.com/docs/agent-configuration/subagents)

对应的 Forge 设计和源码入口如下。

- 主循环、工具与计划。看 `Agent` 怎样交给执行器，以及 Runner 在什么时候调用独立验收。[执行设计](execution.md) · `src/agent/core.py` · `src/harness/executor.py` · [计划与恢复](planning-recovery.md) · `src/agent/runner.py`
- 会话、压缩与恢复。会话续接、模型视图压缩和外部操作恢复分别有自己的状态边界。即使能继续聊天，之前的外部操作仍需按日志状态判断是否复用或核查。[上下文设计](context.md) · `src/context/compaction.py` · [运行恢复](durable-runtime.md) · `src/durable_runtime/operation_journal.py`
- Skills 与 MCP。Skill 的激活和工具调用的执行授权分别由对应运行时处理。[扩展设计](extensions.md) · `src/skills/runtime.py` · `src/mcp_integration/adapter.py`

外部对照的原文入口如下。

- **Codex** 的程序化会话、子代理、执行控制和扩展。[App Server](https://github.com/openai/codex/blob/main/codex-rs/app-server/README.md) · [子代理](https://learn.chatgpt.com/docs/agent-configuration/subagents) · [审批与沙箱](https://learn.chatgpt.com/docs/agent-approvals-security) · [Skills](https://learn.chatgpt.com/docs/build-skills) · [MCP](https://learn.chatgpt.com/docs/extend/mcp?surface=cli) · [旧审查使用的 turn 快照](https://github.com/openai/codex/blob/1f1f6ebb6c156d5ab1d4745155f340b897b24f02/codex-rs/core/src/session/turn.rs#L642-L860)
- **DeepSeek Harness** 的模块边界、事件和 turn flow。[架构文档](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/architecture.md) · [Managed delegation](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/subagent/tool-subagent/README.md#managed-delegation)
- **Pi Agent** 的通用循环、会话层和扩展示例。[Agent loop](https://github.com/earendil-works/pi/blob/main/packages/agent/src/agent-loop.ts) · [AgentSession](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/src/core/agent-session.ts) · [子代理扩展](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/examples/extensions/subagent/README.md) · [旧审查使用的 loop 快照](https://github.com/earendil-works/pi/blob/b729499585bd7dacf6e9bc52994c6f157e35f9c9/packages/agent/src/agent-loop.ts#L254-L310)
- **Claude Code** 的会话、工具控制和扩展行为。[工作流](https://code.claude.com/docs/en/how-claude-code-works) · [程序化入口](https://code.claude.com/docs/en/headless) · [会话](https://code.claude.com/docs/en/sessions) · [上下文](https://code.claude.com/docs/en/context-window) · [Hooks](https://code.claude.com/docs/en/hooks) · [Skills](https://code.claude.com/docs/en/skills) · [MCP](https://code.claude.com/docs/en/mcp)

## 有专门对照项目的功能

| 具体功能 | 对照与取舍 |
| --- | --- |
| RepoMap 的符号选择和预算 | **Aider** 是旧审查给出的主要参照。它根据聊天文件和引用关系排序，按上下文调整地图规模。Forge 按任务查询选符号，并用 SQLite 持久索引跟踪仓库变更。相似之处是用有预算的符号摘要给模型导航，旧审查把动态地图规模列为研究方向。`src/context/repo_map.py` · `src/context/incremental_repo_map.py` · [Aider Repo Map](https://aider.chat/docs/repomap.html) |
| 隔离执行、独立验收与交付 | **Codex** 的沙箱和审批适合对照执行边界。Forge 还用 Git worktree 管理改动的生命周期，由 Runner 验收后经 Issue 入口交付。工具是否获准、文件改动落在哪、最终任务是否通过分别有独立证据。[Forge 隔离与交付](isolation-acceptance.md) · `src/runtime/worktree.py` · [Codex 执行边界](https://learn.chatgpt.com/docs/agent-approvals-security) |
| 测试反馈与评测 | **Aider** 的配置化 lint/test 用于编辑后反馈，**SWE-bench** 的固定任务和验证环境是评测参照。Forge 的工具测试反馈、Runner 独立验收和外部 Harbor 评分分别记录。Worker 效率等问题需在同任务、同模型、同预算的配对 Trial 中看独立评分、时间与用量。[Forge 评测](evaluation.md) · [Aider 测试](https://aider.chat/docs/usage/lint-test.html) · [SWE-bench](https://github.com/SWE-bench/SWE-bench) |
| MCP 工具发现和调用 | 跨实现的共同接口来自 **MCP 规范**。Forge 在协议的发现和调用之外负责本地命名空间、权限检查和记录，远端只读注解的采信由本地配置决定。[Forge 扩展设计](extensions.md) · [MCP 工具规范](https://modelcontextprotocol.io/specification/2025-06-18/server/tools) |
