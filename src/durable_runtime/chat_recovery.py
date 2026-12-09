"""Inspect interrupted local tools and record bounded decisions under the session lock."""
import hashlib
import json
from pathlib import Path
import re
import time
import uuid

from .reconcilers import inspect_file_operation
from .run_manager import digest, encode
from .store import StoreFormatError


def pending_run(store, session):
    return store._conn.execute("""
        SELECT run_id,status FROM runs WHERE scope_id=? AND session_id=? AND entrypoint='chat'
        AND status IN ('interrupted','paused','reconciliation_required')
        ORDER BY CASE status WHEN 'reconciliation_required' THEN 0 ELSE 1 END, updated_at DESC LIMIT 1
        """, (session, session)).fetchone()


def inspect_pending(store, scope, run_id, workspace):
    rows = store._conn.execute("""SELECT * FROM operations WHERE scope_id=? AND run_id=?
                                AND state='outcome_unknown' ORDER BY created_at""", (scope, run_id))
    reports = []
    for row in rows:
        evidence = inspect_file_operation(row, store.identity) or {}
        kind = evidence.get("outcome", "unknown")
        if row["name"] in {"file_read", "file_view", "find_files", "search_text"} and row["effect"] == "read_only":
            kind = "repeat_read"
        report = {"operation": row["operation_id"], "step": row["step_id"], "tool": row["name"],
                  "finding": kind, "evidence": evidence}
        if row["name"] == "shell":
            params = json.loads(row["args_json"])
            paths = []
            root = Path(workspace).resolve()
            cwd = (root / (params.get("cwd") or ".")).resolve()
            for target in dict.fromkeys(re.findall(r"(?:^|\s)>>?\s*([\w./-]+)(?=\s|$)", params.get("cmd", ""))):
                path = (cwd / target).resolve()
                if not path.is_relative_to(root):
                    continue
                try:
                    if path.is_file():
                        with path.open("rb") as fh:
                            sample = fh.read(1024)
                        paths.append({"path": str(path.relative_to(root)), "size": path.stat().st_size,
                                      "prefix_sha256": hashlib.sha256(sample).hexdigest()})
                    elif not path.exists():
                        paths.append({"path": str(path.relative_to(root)), "absent": True})
                except OSError:
                    pass
            report["evidence"] = {"redirect_targets": paths, "process_exit_verified": False}
        reports.append(report)
    return reports


def reconcile(store, session, run_id, workspace, preview, *, retain=False):
    owner = store.claim(session)
    with store.transaction(owner, owner.revision) as db:
        reports = inspect_pending(store, session, run_id, workspace)
        if reports != preview:
            raise StoreFormatError("Recovery evidence changed; inspect again.")
        for report in reports:
            finding = report["finding"]
            if finding == "repeat_read":
                state = "intent_committed"
            elif finding == "applied":
                state = "verified_applied"
            elif retain:
                state = "retained_partial"
            else:
                raise StoreFormatError("Unverified effects still need a decision.")
            decision = uuid.uuid4().hex
            evidence = encode(report)
            now = time.time()
            db.execute("""INSERT INTO recovery_decisions VALUES (?,?,?,?,?,?,?,?,?,?)""",
                       (decision, run_id, report["operation"], state, "chat_user" if retain else "forge",
                        "Resume after checking the workspace", evidence, digest(evidence), now, owner.owner_epoch))
            db.execute("UPDATE operations SET state=?,updated_at=? WHERE operation_id=? AND state='outcome_unknown'",
                       (state, now, report["operation"]))
        db.execute("""UPDATE runs SET status='interrupted',updated_at=? WHERE run_id=? AND scope_id=?
                      AND status='reconciliation_required' AND NOT EXISTS
                      (SELECT 1 FROM operations WHERE run_id=? AND state='outcome_unknown')""",
                   (time.time(), run_id, session, run_id))
