# Skills 与 MCP

## 为什么实现

Skills 提供按需载入的工作方法，MCP 适配外部工具，使扩展能进入统一调用链。

## 怎么使用

用 `forgeAgent skill add PATH` 安装 Skill，随后通过 `skill list`、`inspect`、`update`、`remove` 管理。用 `forgeAgent mcp add ID --url https://example.com/mcp` 注册服务，并用 `mcp test ID` 检查发现结果。

Run 从配置读取 `agent.skills_enabled` 和 `mcp.enabled`，内置默认均关闭。`--skills` 和 `--mcp` 覆盖本次 Run 的配置。启用后模型可以按任务选择加载 Skill 或调用已经发现的 MCP 工具。

## 怎样实现

Skill Catalog 扫描作用域，Skill Runtime 加载正文及受限引用。安装记录来源和内容摘要，按根目录串行执行并恢复中断的目录更新。MCP Client Manager 管 stdio 与 Streamable HTTP 的连接、发现和超时。适配器把服务器工具注册为带命名空间的 Forge 工具。

## 预期效果

扩展可以独立维护，工具 schema、事件和结果仍用现有执行机制观察。

## 使用边界

项目 Skill 受 Workspace Trust 控制。MCP 只读注解的采信需显式配置。效果未知时只查询同一服务上已配置的只读回执工具。


## GitHub Issue 与 PR 只读示例

仓库提供独立的 [Docker stdio 配置](../../examples/github-readonly.yaml)。在运行 Forge 的环境中设置 `GITHUB_PERSONAL_ACCESS_TOKEN`，令牌需拥有目标仓库的 Issues 和 Pull requests 读取权限。配置中只保存变量引用。如需沿用自己的模型配置，将示例的 MCP 段放入该配置的一份本地副本。

```bash
forgeAgent --config examples/github-readonly.yaml mcp test github
forgeAgent --config examples/github-readonly.yaml run --mcp --repo . --task "读取 github/github-mcp-server 的 Issue #1 和 PR #2，分别报告标题和状态"
docker image inspect ghcr.io/github/github-mcp-server --format '{{index .RepoDigests 0}}'
```

将编号替换为已知存在的 Issue 和 PR。检查发现输出中的 `tool_names`，再从 Run 的 Trace 核对 `mcp__github__issue_read` 和 `mcp__github__pull_request_read` 的 Observation。Docker 未安装、daemon 未启动或镜像无法拉取时，`mcp test` 会报告连接或发现失败。令牌缺失可能导致服务启动失败，令牌无效或权限不足时读取可能返回 401、403 或 404。使用环境变量名向 Docker 转交令牌。

[GitHub 官方 Server 与只读模式](https://github.com/github/github-mcp-server#read-only-mode)

每个 Server 可指定 `allowed_tools: [issue_read, pull_request_read]`，使用远端原名。省略时公开发现的全部工具，空列表公开零项。添加 `on_demand: true` 后，Forge 仍在启动时发现工具，模型通过 `mcp_search` 按名称或描述检索，每次至多加载五个工具。匹配项从下一次模型请求起可用，作用域持续到本次 Run 结束；调用仍经过常规校验、审批和 Hook。

追踪一次发现请求可从 `src/mcp_integration/manager.py` 的服务过滤进入 `src/mcp_integration/registry.py` 的任务内加载。回归用例在 `tests/test_mcp_integration.py` 中分别核对白名单对发现和调用的限制，以及搜索前后模型请求中可见的工具。
A workspace-scoped file tool may inspect or edit project Skill sources. Runtime loading remains on demand; the loaded text stays in the existing round. The next discovery sees the edited source. Document trust grants neither MCP nor hook execution.
Chat suppresses identical capability snapshots across rounds. Verbose output and the per-run trace retain discovery events. Reload establishes the new configuration before replacing the active manager and its registered tools.
