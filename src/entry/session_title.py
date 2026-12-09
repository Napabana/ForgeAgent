"""Persist best-effort generated titles separately from transactional chat state."""

import copy
import json
import threading
from dataclasses import asdict

from agent.task import ActionType
from entry.onboarding import _atomic_private_text
from llm.base import LLMMessage


def start_title(path, first_prompt, backend):
    fallback = " ".join(first_prompt.split())[:64]
    if not fallback:
        return
    # Exclusive creation makes retries and process restarts keep the initial decision.
    try:
        with path.open("x", encoding="utf-8") as out:
            json.dump({"title": fallback}, out, ensure_ascii=False)
    except FileExistsError:
        return

    def generate():
        try:
            client = copy.copy(backend)
            sdk = getattr(client, "_client", None)
            if sdk is not None:
                client._client = sdk.with_options(timeout=8, max_retries=0)
            if hasattr(client, "_max_tokens"):
                client._max_tokens = min(client._max_tokens, 96)
            reply = client.complete([
                LLMMessage("system", "Give a short chat title in the user's language. Output only the title."),
                LLMMessage("user", first_prompt[:800]),
            ], [])
            title = " ".join((reply.action.message or "").split())[:64]
            if reply.action.action_type != ActionType.FINISH or not title:
                title = fallback
            _atomic_private_text(path, json.dumps({"title": title, "usage": asdict(reply.usage)},
                                                  ensure_ascii=False))
        except (Exception, KeyboardInterrupt):
            # The persisted first-line title survives unavailable providers and shutdown.
            return

    thread = threading.Thread(target=generate, name="forge-chat-title", daemon=True)
    thread.start()
    return thread
