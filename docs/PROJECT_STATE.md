# 当前项目状态

Forge Agent 提供命令行和评测入口。CLI 支持单次运行、交互 Chat、任务恢复和 GitHub Issue 交付。核心能力包括可校验的工具执行、隔离工作树、受监督 Worker、项目记忆及可持久化的任务恢复。

| 能力 | 当前入口 |
| --- | --- |
| 单次和交互编码 | `forgeAgent run`、`forgeAgent chat` |
| 终端显示 | [紧凑界面、流式输出、模型选择和 Chat 审批切换](design/terminal-ui.md) |
| 持久化和恢复 | `forgeAgent runtime`、Chat `/resume` 与 `/rewind` |
| 归档共享 | 同项目内的 `archive-export` 与 `archive-import` |
| 独立验收与交付 | 路径契约、Verifier、`python -m entry.github_issue` |
| 评测 | `python -m evals.coding_agent`、`python -m evals.long_horizon` |

## 当前 Run 和工具行为

| 行为 | 核查入口 |
| --- | --- |
| Run 按子句推断改动和测试要求，显式测试请求进入完成条件 | [任务执行](design/execution.md) |
| 可信读取复用工作区基线，测试前后比对内容，FINISH 复核 | [工具执行与证据](design/agent-tools.md) |
| 文件查找在遍历时剪枝并按序返回前 50 项 | `src/tools/search_tool.py` |
| MCP 白名单按远端原名过滤，发现命令列出工具名 | [扩展与配置](design/extensions.md) |
| 按需 MCP 工具通过搜索加入当前任务的可用工具 | `src/mcp_integration/registry.py` |

[阶段性验证记录](development/README.md) · [源码索引](design/source-index.md)
Chat management and recovery now share the same project and session scope as the CLI. See the context, extensions, project-memory, workers and durable-runtime design topics for the 1209 changes.
