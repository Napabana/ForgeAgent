# 配置、模型与用量

声明模型窗口后按该窗口计算可用输入；用户配置的 cap 可以调低它。两者都缺省时回退到 131072。doctor 和 Chat /tokens 显示生效来源、扣除预留后的输入额度和压缩起点。

Responses 的终止状态先于工具解析：failed、incomplete 或 cancelled 会结束该次请求。
SDK 派生文本无法读取时检查结构化内容；缺少供应商用量时沿用估算标记。

`config get` 返回指定键的有效值，`config set` 在文件锁内编辑用户 YAML 并保留注释。
写入前使用运行时 schema 校验完整候选配置。已启动进程在下次启动时载入新值。

终端显示使用独立的 `ui` 配置段。参数和降级规则见 [CLI 终端界面](terminal-ui.md)。

## 为什么实现

配置层把用户设置与模型、工具和运行时能力连接起来，Provider 适配器统一协议与用量语义。

## 怎么使用

安装项目后运行 `forgeAgent init`，或用 `forgeAgent --config PATH run --repo . --task '任务'`。`forgeAgent doctor` 检查环境，`forgeAgent config models` 查看模型档案。可选 `.[keyring]` 后使用 `init --keyring`。

## 怎样实现

`src/config/schema.py` 解析 YAML、环境引用、模型能力与运行开关。系统凭据通过 `src/config/credentials.py` 读取。`src/llm/` 提供 Anthropic Messages、OpenAI Chat Completions 和 OpenAI Responses 适配，统一消息、工具调用、流式输出、请求预算和用量。

## 预期效果

切换 Provider 时保持任务和工具行为稳定，并区分供应商返回用量、本地估算、缓存读取与未知值。

## 使用边界

凭据使用私有用户配置、环境变量或系统凭据库。实际模型窗口、协议及缓存字段取决于供应商返回和已配置能力。
Chat exposes the persisted settings via /config get, /config set and /config path. All three share the CLI key and value validation. Configuration inspection reports saved settings; /status and /tokens report active round settings.
