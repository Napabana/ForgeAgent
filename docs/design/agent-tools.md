# Agent 与工具执行

交互审批在终端显示经过脱敏和转义的命令，等待输入前会暂停动态状态行。工具执行器收到原确认回调的决定。[终端界面](terminal-ui.md)

Chat 的 `/approval` 复用 Run 的审批方式。`ask` 和 `auto` 使用受限的 Shell 和 Git 工具集，`full` 启用完整 Shell 权限和 Git 暂存、提交工具。只读约束在审批判断前执行。

## 为什么实现

模型擅长选择下一步，工具执行层负责核验实际动作的执行条件和结果。

## 怎么使用

在任务中写清目标和验收要求。需要构建集成时，将实现注册到 `ToolRegistry`，由 `ToolExecutor` 接收调用。

## 怎样实现

Agent 循环执行 `LLM → Action → ToolCall → Observation`，并处理计划、反思、完成请求和退出。工具提供 schema、参数校验和结果结构。执行器串联 Hooks、Permission 和执行约束，并在持久化模式提交操作日志。文件、搜索、符号、测试、Shell 和 Git 等工具使用统一结果类型。Completion Guard 根据工作区变更和测试证据决定是否接受完成。

Shell 的进程状态与工具成败分别记录。只要收到了正常退出回执，Agent 就能看到原始输出和退出码，并决定下一步。审批和计划继续根据命令判断权限，持久化使用 Runtime 的执行证据。

`test` 工具分别记录调用状态和 pytest 的 `test_outcome`。断言失败（退出码 1）和未收集到用例（退出码 5）都能产生有效的工具观察。Trace 记录 `tool_execution_finished` 及测试结论，终端单独统计测试执行结果。只有通过的测试才能提供完成证据。参数无效、权限拒绝、超时和执行环境异常有各自的工具错误类型。

## 预期效果

工具调用可计量、可审计。独立的完成门禁使模型的 FINISH 请求具备可检查依据。

## 使用边界

工具权限、只读角色、文件边界和审批各自生效。仅在信任的环境授权扩大执行权限。

普通 Run 在任务开始记录内容基线，可信只读步骤可复用该状态。写入、Shell、测试、Hook 与持久化任务保留工作区检查。测试执行前后的内容指纹必须一致才能为最终版本作证，FINISH 再次核对当前内容。Trace 的 `workspace_checked` 标记每步是否执行了检查。

定位文件时，`find_files` 在进入子目录前检查排除规则，凑齐前 50 项后结束遍历。`tests/test_builtin_tools.py` 的 `test_find_files_prunes_and_preserves_path_order` 同时检查返回顺序和跳过的目录。测试回执的版本边界由 `tests/test_agent_completion_guards.py` 中的 `test_successful_test_that_changes_workspace_is_stale` 覆盖。
Shell test evidence requires an eligible direct invocation, completed process, runner count and exit status. The runner records the workspace fingerprint before testing; later edits invalidate the prior result for completion.
