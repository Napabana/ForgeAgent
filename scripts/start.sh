#!/usr/bin/env bash
set -euo pipefail
REPO="${FORGE_AGENT_REPO:-$(cd -- "$(dirname -- "$0")/.." && pwd)}"
VENV="${FORGE_AGENT_VENV:-$REPO/.venv}"
ENV_FILE="${FORGE_ENV_FILE:-$HOME/.config/forge-agent/env}"

# 1. 激活虚拟环境
# shellcheck disable=SC1091
source "$VENV/bin/activate"

# 2. 注入 .env（仅设置未在 shell 中导出的变量）
if [ -f "$ENV_FILE" ]; then
  set -a; . "$ENV_FILE"; set +a
else
  echo "⚠ 未找到 $ENV_FILE —— LLM 配置（api_key/model/base_url）将缺失" >&2
fi

# 3. 进入仓库
cd "$REPO"

# 4. 透传参数给 agent CLI
exec python -m entry.cli "$@"
