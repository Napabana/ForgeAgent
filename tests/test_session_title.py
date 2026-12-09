import json
import threading
from types import SimpleNamespace

from agent.task import Action, ActionType
from llm.base import LLMResponse
from entry.session_title import start_title


def test_title_is_nonblocking_and_only_requested_once(tmp_path):
    path = tmp_path / "title.json"
    release = threading.Event()

    def complete(messages, tools):
        assert release.wait(3) and not tools
        return LLMResponse(Action(ActionType.FINISH, "", message="短标题"), "短标题")

    worker = start_title(path, "任务\n描述", SimpleNamespace(complete=complete))
    assert json.loads(path.read_text())["title"] == "任务 描述"
    assert start_title(path, "再次请求", None) is None
    release.set()
    worker.join(3)
    assert json.loads(path.read_text())["title"] == "短标题"
