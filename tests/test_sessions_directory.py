from pathlib import Path

from agent.session_store import JsonChatSessionStore
from agent.session import ChatRoundState


def test_directory_tracks_run_time_independently_of_renaming(tmp_path):
    store = JsonChatSessionStore(tmp_path / "state")
    for name in ("alpha", "beta"):
        repo = tmp_path / name
        repo.mkdir()
        store.create(repo)
        state = store.create(repo)
        state.title = name
        state.rounds.append(ChatRoundState(1, "task", "first", "success", "log", "2026-01-01"))
        store.save(state)
    rows = store.directory()
    assert len(rows) == 4
    assert {Path(row[3]).name for row in rows} == {"alpha", "beta"}
    assert {row[4] for row in store.directory(tmp_path / "beta")} == {"-", "2026-01-01"}
