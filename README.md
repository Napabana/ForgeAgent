# Forge Agent

用 `forgeAgent doctor` 查看模型上下文上限来源和压缩阈值，Chat 内可用 `/tokens` 查询。

跨项目找回对话用 `forgeAgent sessions`。从清单复制 ID，然后执行 `forgeAgent sessions --resume SESSION_ID`。
首轮消息自动生成会话标题，可用 `/rename` 修改。

Forge Agent 是用 Python 3.11+ 实现的命令行编码助手。Click 提供 Run 和 Chat 入口，Rich 显示工具进度，SQLite 保存可恢复的运行状态。当前仓库可从源码安装，模型服务和外部工具按需配置。

## 项目解决什么问题

模型可以提出补丁，也可能在测试前就宣布完成。Forge 把模型动作、工具回执、仓库版本和完成条件放进同一次运行，便于检查改动是否经过验证，也便于中断后找回上一步的证据。

## 核心能力

| 能力 | 在一次仓库任务中做什么 |
| --- | --- |
| [Agent Runtime / ReAct](docs/design/execution.md) | Run 和 Chat 共用执行循环。模型选择动作，工具返回观察，完成前检查任务要求。 |
| [Context Engineering / RepoMap](docs/design/context.md) | 用文件与符号定位代码，在预算内保留近期观察，较早的内容可通过归档回查。 |
| [Planning / Recovery](docs/design/planning-recovery.md) | 跟踪计划步骤和失败原因。持久化任务可以续接，对结果未知的外部操作保留核查点。 |
| [Skills / MCP](docs/design/extensions.md) | 按需读取 Skill 指令，发现 MCP 服务的工具，用白名单控制可见范围。 |
| [Project Memory](docs/design/project-memory.md) | 将经过验证的项目知识归属到仓库，在后续任务中检索。 |
| [Multi-Agent](docs/design/workers.md) | 主 Agent 委派只读探索、测试分析和审查，Worker 在分配的预算内交回证据。 |
| [Evaluation / Trajectory Evolution](docs/design/evaluation.md) | 独立评分器核对任务结果，经验模块从轨迹提取候选 Skill，交由验证流程决定是否晋升。 |

## 整体架构

```mermaid
flowchart TD
    CLI[Run / Chat] --> Runner[ExecutionRunner]
    Eval[EvaluationHarness] --> Runner
    Runner --> Agent[Agent 决策循环]
    Context[RepoMap / 上下文 / 项目记忆] --> Agent
    Agent <--> Model[模型后端]
    Agent --> Tools[工具校验与执行]
    Tools --> Repo[工作区 / 测试 / MCP]
    Repo -->|观察| Agent
    Agent <--> Workers[受监督 Worker]
    Agent --> Evidence[运行事件与检查点]
    Evidence --> Recovery[恢复与轨迹分析]
```

## 快速开始

在仓库根目录执行，使用 `forgeAgent init` 选择模型并配置凭据。

使用 `forgeAgent config get durable_runtime.enabled` 查询运行设置，
`forgeAgent config set durable_runtime.enabled true` 修改下一次启动使用的配置。

```bash
python -m pip install -e ".[dev]"
forgeAgent init
forgeAgent doctor
forgeAgent run --repo . --task "只读分析 CLI 入口，列出涉及的文件"
forgeAgent chat --repo .
```

## 阅读入口

[使用手册](USAGE.md) · [设计导航](docs/README.md) · [源码索引](docs/design/source-index.md) · [开发记录](docs/development/README.md) · [阶段变更](CHANGELOG.md)

## License

Forge Agent 采用 [MIT 许可证](LICENSE)。

Chat saves its compacted model view alongside the full conversation and checks its history prefix before reuse.
With the durable archive enabled, Chat can search earlier user messages with history_search and retrieve a matching source with archive_read.
On Linux, simple local pip install commands use /usr/bin/bwrap to install into .forge-deps/site with the project source mounted read-only. If isolation is unavailable the install reports the missing capability.
The same Bubblewrap binary is required for the local workspace Shell in normal approval modes. Docker uses its existing runtime. The built-in file and Git tools remain available without Bubblewrap.
For pytest, prefer the test tool with path, args and cwd. Direct unittest and pytest invocations can supply diagnostic test evidence when the process exit and runner summary agree.
Interactive Chat asks once for project document trust before the first prompt. Type trust to enable project guidance and on-demand Skill discovery. Use /skills list, inspect, update or reload while staying in Chat.
Worker assignments specify a question, bounded search scope, evidence and stopping condition. Each worker can spend up to one fifth of the effective context window, within the available shared allowance.
Use /mcp in Chat to distinguish configured servers, discovered and exposed tools, and actual tool executions. /mcp list, inspect, test, add, enable, disable, remove and reload manage connections between rounds.
Trusted AGENTS.md files load from repository root to the selected directory. Use /init to generate or update guidance. Chat also supports /workspace status, /workspace open PATH, /memory search QUERY, /memory log, /log list and /log show FILE.
For an interrupted Chat run, /recovery inspects the pending step; /resume checks it before continuing. Verified file writes need no replay. For ambiguous partial effects, keep records your decision to retain the workspace and hands the unfinished task back to the agent. Confirm the old process has stopped before choosing keep.
