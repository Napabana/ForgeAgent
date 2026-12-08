# Forge Agent 使用手册

## 环境安装与模型配置

需要 Python 3.11 或更高版本。建议先运行 `python -m venv .venv`，在 Bash 中执行 `source .venv/bin/activate`，在 PowerShell 中执行 `.\.venv\Scripts\Activate.ps1`。

```bash
python -m pip install -e .
forgeAgent init
forgeAgent doctor --json
forgeAgent config models
forgeAgent run --repo /path/to/repo --task "实现改动并验证"
forgeAgent chat --repo /path/to/repo
```

`forgeAgent --config PATH` 选择用户配置。无人值守初始化使用 `init --non-interactive --provider PROVIDER --model MODEL --api-key-env ENV_NAME`。详见[配置、模型与用量](docs/design/configuration.md)。

公开默认配置保留上下文预算、压缩与工具限制，模型示例使用 Anthropic。个人设置存入用户目录，已有本地配置可通过 `forgeAgent --config config/default.yaml chat --repo .` 显式选择。

在 WSL 或 Linux 上，可从源码目录执行 `bash scripts/install_cli.sh` 安装或升级用户级的 `forgeAgent` 命令。安装完成后直接运行 `forgeAgent chat` 和 `forgeAgent run`。

## 执行与验收

```bash
forgeAgent run --repo /path/to/repo --isolate --sandbox --task "修复测试失败"
forgeAgent --multi-agent run --repo /path/to/repo --plan --task "审查实现，按需委派分析"
forgeAgent --multi-agent --worker-mode background run --repo /path/to/repo --task "委派审查当前补丁，同时运行测试"
python -m entry.github_issue --help
```

`--isolate` 使用 Git worktree，`--sandbox` 启用 Docker，默认成果策略 `keep-if-changed` 保留有变更的工作树。GitHub Issue 命令可在独立验收后交付 PR。

后台 Worker 完成或触及限额时会主动送回结论或已有证据。主 Agent 通过 `worker_status` 查看进度和剩余额度，通过 `worker_wait` 按需读取完整结果。启用多 Agent 后，简单工作仍可由主 Agent 直接完成。用 `--worker-mode sync` 执行同步对照。详情见 [Supervisor 与 Worker](docs/design/workers.md)。

Run 按子句判断完成条件。例如“修复解析器，但不要运行测试”要求提交实际改动，“只分析，但请运行测试”要求测试回执。可信只读工具可以复用基线。测试过程中内容发生变化时需要重新验证，FINISH 会再核对最终工作区。文件查找跳过排除目录和内部 Skill 目录，按路径组件顺序返回前 50 个匹配项。

## 终端显示与 Chat 输入

```bash
forgeAgent run --ui plain --no-stream --repo . --task "只读分析测试结构" > run.log
forgeAgent run --no-progress --verbose --repo . --task "检查失败测试"
```

`--no-stream` 关闭回答流，执行事件仍可见。默认隐藏模型推理，可用 `--reasoning-stream` 显式开启。交互终端使用内联 Rich，CI 和重定向自动使用纯文本。`NO_COLOR` 关闭颜色。

Chat 中按 Enter 提交，输入 `/` 会在输入区下方显示命令和说明。用方向键选择，Tab 补全，Enter 执行。输入 `@` 后用 Tab 补全路径。Meta+Enter（或先 Esc 再 Enter）换行，Ctrl+G 打开编辑器。

输入 `/model` 搜索已配置的模型。Enter 切换当前会话，Ctrl+S 保存为默认，Esc 取消。在默认用户配置下，直接运行 `/model NAME` 会切换并保存。用 `/status` 看会话与环境，`/tokens` 看用量，`/diff` 看最近一轮的 Git patch。完整命令和配置见 [CLI 终端界面](docs/design/terminal-ui.md)。

用 `/approval` 查看当前审批和三个模式的说明。用 `/approval ask` 在需要时询问，`/approval auto` 自动批准确认请求并保留拒绝规则，`/approval full` 启用完整工具权限。选择立即用于接下来的轮次，在当前 Chat 进程中生效，底栏和 `/status` 随之更新。`--profile safe` 的只读限制仍然生效。

## 暂停、续接和归档

在用户 YAML 中设置：

```yaml
durable_runtime:
  enabled: true
```

```bash
forgeAgent runtime --repo . runs
forgeAgent runtime --repo . inspect RUN_ID
forgeAgent runtime --repo . pause RUN_ID
forgeAgent run --repo . --resume-id RUN_ID
forgeAgent runtime --repo . recover list --run-id RUN_ID
forgeAgent runtime --repo . recover inspect OPERATION_ID
forgeAgent runtime --repo . archive-export SOURCE_SCOPE bundle.json --id ARCHIVE_ID
forgeAgent runtime --repo . archive-import TARGET_SCOPE bundle.json
forgeAgent runtime --repo . cache --run-id RUN_ID
```

Chat 的 `/resume` 续接中断轮，`/resume SESSION_ID` 打开会话，`/rewind ROUND` 从已结束轮次建立新会话，`/archive` 查询归档记录。跨 Scope 导入返回目标中的新 ID。用 `runtime archive SCOPE_ID ARCHIVE_ID` 或模型工具 `archive_read` 读取。恢复命令与参数见[长时运行与恢复](docs/design/durable-runtime.md)。

## Skills 和 MCP

```bash
forgeAgent workspace trust --repo . --scope project_skills
forgeAgent skill add --local --repo . /path/to/skill
forgeAgent skill list --repo .
forgeAgent run --skills --repo . --task "使用项目 Skill 梳理测试入口"
forgeAgent mcp add docs --url https://example.com/mcp
forgeAgent mcp test docs
```

单个 MCP 服务的 `allowed_tools` 使用远端工具原名，空列表会隐藏全部工具。`on_demand: true` 时模型通过 `mcp_search` 加载匹配项，每次最多五项，从下一次模型请求起可用。用 `forgeAgent mcp test NAME` 的 `tool_names` 检查发现结果。[GitHub 只读示例](examples/github-readonly.yaml)

## 项目记忆

在用户 YAML 中设置 `memory.enabled` 为 `true` 可在运行中使用项目记忆。`status` 显示项目身份、已确认条目和待审条目数，`show` 查看已保存的项目说明。按候选 ID 审核前，先核对内容及来源。

```bash
forgeAgent memory status --repo .
forgeAgent memory show --repo .
forgeAgent memory search "测试命令" --repo .
forgeAgent memory approve CANDIDATE_ID --repo .
```

## Evaluation 与本地验证

```bash
python -m pip install -e '.[dev]'
python -m pytest -q
python -m evals.long_horizon --output evals/results/runtime-reliability.json
python scripts/check_docs.py --validate
```

测试输出和 Benchmark 报告写入机器上的本地路径。详细设计见[评测与经验迭代](docs/design/evaluation.md)。

## 常见问题

- **模型无法连接时从哪里查起？** 运行 `forgeAgent doctor --json`，并核对所选模型、Provider 和凭据环境变量。
- **看不到 MCP 工具怎么办？** 先运行对应服务的 `mcp test`，核对远端原名和白名单。Docker stdio 服务还需要本机 daemon 可用。
- **如何保留隔离任务的改动？** 默认 `keep-if-changed` 会保留有变更的 worktree，可使用 `git worktree list` 查询。

## 使用边界

隔离执行、Provider、MCP 和 GitHub 需要对应环境与授权。恢复要求匹配原仓库、配置、工具及待核实状态。归档包保存正文和完整性摘要，应留在可信路径。Chat 回退保留工作区现状。
