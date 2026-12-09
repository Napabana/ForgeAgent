# 命令查阅

用 `forgeAgent config get durable_runtime.enabled` 查询有效值，用
`forgeAgent config set durable_runtime.enabled true` 写入用户 YAML。
布尔值使用小写 true/false。全局 `--config PATH` 可选择其他文件。
已运行的 Chat 需重新启动。可设置的键还包括 `agent.skills_enabled`、
`agent.context_budget_cap`、`agent.context_safety_margin_tokens`、
`context.compaction_threshold`、`context.compaction_target_ratio` 和
`context.compaction_keep_recent_tokens`。

| 查阅目标 | 命令或入口 |
| --- | --- |
| CLI 命令与参数 | `forgeAgent --help` 和 `forgeAgent COMMAND --help` |
| 终端显示与 Chat 命令 | [CLI 终端界面](design/terminal-ui.md) |
| GitHub Issue 交付 | `python -m entry.github_issue --help` |
| 评测参数 | `python -m evals.coding_agent --help` 和 `python -m evals.long_horizon --help` |
| 模型和配置 | [配置、模型与用量](design/configuration.md) |
| 恢复、归档与接管 | [长时运行与恢复](design/durable-runtime.md) |
| 本地验证 | [评测与经验迭代](design/evaluation.md) |
