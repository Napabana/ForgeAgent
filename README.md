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

## 在 Chat 管理项目

第一次进入仓库时，输入 `trust` 允许加载项目 Skill 和逐级 AGENTS.md。输入 `/init` 可让 Agent 根据仓库实际内容创建或完善指引。

| 目的 | 在 `you >` 输入 |
|---|---|
| 找回会话 | `/sessions` 列出各项目会话，`/resume ID` 打开当前仓库保存的会话，`/workspace open PATH` 打开另一项目。首轮后台生成标题，也可用 `/rename NAME` 命名。 |
| 查询或修改配置 | `/config get KEY`、`/config set KEY VALUE`。保存的设置在新打开的 Chat 生效，当前配置见 `/status` 和 `/tokens`。 |
| 查看 Skill、MCP | `/skills` 区分可用与已加载，`/skills update NAME` 更新项目安装来源。`/mcp` 区分已配置、已连接、已发现和实际执行，`/mcp reload` 应用连接配置。 |
| 查历史与项目记忆 | `/memory search QUERY`、`/memory log`、`/log list`。压缩视图经过前缀校验后复用；开启持久化归档时，Agent 可用 `history_search` 找回原文 ID，再用 `archive_read` 引用原始消息。 |
| 续做中断任务 | `/recovery assess` 核查未决工具，`/resume` 续跑原 Run。写后摘要匹配可复用回执。Shell 结果不确定时，先确认旧进程已停止，再选择 `keep` 保留现场，让 Agent 核查并完成余下工作。 |

普通模式的 Linux 本地 workspace Shell 默认使用 `/usr/bin/bwrap`，也可在启动前用 `FORGE_AGENT_BWRAP` 指定受信任的绝对路径。该二进制必须位于被编辑的仓库之外。项目 pip 安装将源码只读挂载，依赖写入 `.forge-deps/site`。内置 `test` 优先运行 pytest；使用项目安装目录且未显式指定解释器时，它在同一隔离环境执行，可通过 `pip install pytest` 补齐测试依赖。Docker 模式使用自己的运行时。

Worker 默认分配额度受当前有效窗口 20%、Worker 模型窗口及剩余共享余额限制。Lead 在委派说明中指定问题、起始文件、需要返回的证据和停止条件。

## 阅读入口

[使用手册](USAGE.md) · [设计导航](docs/README.md) · [源码索引](docs/design/source-index.md) · [开发记录](docs/development/README.md) · [阶段变更](CHANGELOG.md)

## License

Forge Agent 采用 [MIT 许可证](LICENSE)。
