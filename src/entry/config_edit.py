"""Round-trip edits for user-facing scalar configuration settings."""

import io
import json
from pathlib import Path

import click
import yaml
from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

from agent.session_store import JsonChatSessionStore
from config.schema import _expand_env, _parse
from entry.onboarding import _atomic_private_text


SETTINGS = {
    "durable_runtime.enabled": bool,
    "agent.skills_enabled": bool,
    "agent.context_budget_cap": int,
    "agent.context_safety_margin_tokens": int,
    "context.compaction_threshold": float,
    "context.compaction_target_ratio": float,
    "context.compaction_keep_recent_tokens": int,
}


def setting_parts(key):
    if key not in SETTINGS:
        raise click.BadParameter("Supported settings: " + ", ".join(SETTINGS))
    return key.split(".", 1)


def write_setting(path: Path, key: str, raw: str) -> None:
    section, field = setting_parts(key)
    codec = YAML(typ="rt")
    codec.preserve_quotes = True
    try:
        value = json.loads(raw)
        if type(value) is not SETTINGS[key]:
            raise ValueError(f"{key} requires {SETTINGS[key].__name__}")
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with JsonChatSessionStore._session_lock(path):
            source = path if path.exists() else Path(__file__).resolve().parents[1] / "config/default.yaml"
            document = codec.load(source.read_text(encoding="utf-8"))
            if document is None:
                document = {}
            if not isinstance(document, dict) or not isinstance(document.setdefault(section, {}), dict):
                raise ValueError("Expected a YAML mapping")
            document[section][field] = value
            buffer = io.StringIO()
            codec.dump(document, buffer)
            candidate = buffer.getvalue()
            _parse(yaml.safe_load(_expand_env(candidate)))
            _atomic_private_text(path, candidate)
    except (OSError, ValueError, TypeError, YAMLError, yaml.YAMLError) as exc:
        raise click.ClickException(f"Cannot save {key}: {type(exc).__name__}") from exc
