"""Public producers and a minimal offline consumer for the published examples."""

from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import ew_events

ROOT = Path(__file__).resolve().parents[1]
META = dict(project="demo/app", session_id="s1", producer="lead", task_id="t1",
            attempt_id="a1", mode="interactive")


class Events(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name) / "events"

    def cli(self, *args, enabled="1", code=0):
        result = subprocess.run([ROOT / "ew", *args], capture_output=True, text=True,
                                env=dict(os.environ, EW_EVENT_DIR=str(self.folder), EW_EVENTS=enabled))
        self.assertEqual(result.returncode, code, result.stderr)
        self.assertNotIn("secret", result.stderr)
        return result.stderr

    def test_concurrent(self):
        with ThreadPoolExecutor(6) as pool:
            list(pool.map(lambda i: self.cli("event", "emit", "task_started", json.dumps(META)), range(12)))
        self.assertEqual(self.folder.stat().st_mode & 0o777, 0o700)
        ids = set()
        for path in self.folder.glob("*.jsonl"):
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            for line in path.read_text().splitlines():
                row = json.loads(line)
                ew_events.validate(row)
                ids.add(row["event_id"])
        self.assertEqual(len(ids), 12)

    def test_reject_and_opt_out(self):
        for extra in [dict(answer="secret"), dict(schema_version="2"), dict(session_id="ghp_secret"),
                      dict(issue=True), dict(summary="secret")]:
            self.cli("event", "emit", "task_created", json.dumps(dict(META, **extra)), code=2)
        args = ("event", "emit", "task_created", json.dumps(META))
        self.cli(*args, enabled="0")
        self.assertFalse(self.folder.exists())
        self.folder.mkdir()
        self.folder.chmod(0o755)
        self.assertIn("unavailable", self.cli(*args, code=1))
        self.assertFalse(list(self.folder.iterdir()))

    def test_examples(self):
        folder = ROOT / "examples/events"
        expected = json.loads((folder / "expected.json").read_text())
        seen, agents, pending, known = set(), set(), set(), set()
        failed, resumed, delivered, unknown = [], [], [], []
        evidence = {}
        invalid = alerts = 0
        for day, path in enumerate(sorted(folder.glob("*.jsonl"))):
            for line in path.read_bytes().splitlines(keepends=True):
                try:
                    if not line.endswith(b"\n"):
                        raise ValueError
                    row = json.loads(line)
                    ew_events.validate(row)
                except ValueError:
                    invalid += 1
                    continue
                if row["event_id"] in seen:
                    continue
                seen.add(row["event_id"])
                task, event = row["task_id"], row["event"]
                attempt = task + "/" + row["attempt_id"]
                facts = evidence.setdefault(attempt, {})
                facts[row.get("stage", event)] = row
                if event == "task_failed":
                    failed.append(attempt)
                if event == "assignment_started":
                    agents.add(row["agent_id"])
                if event == "recovery_resumed" and "recovery_interrupted" in facts:
                    resumed.append(task)
                if event == "task_completed":
                    try:
                        merge = facts["pr_merged"]
                        valid = (all(facts[k]["head"] == merge["head"] for k in
                                     ("implementation_completed", "review_approved", "pre-merge", "post-merge"))
                                 and facts["post-merge"]["merge"] == merge["merge"]
                                 and all(facts[k]["event"] == "verification_passed"
                                         for k in ("pre-merge", "post-merge")))
                    except KeyError:
                        valid = False
                    (delivered if valid else unknown).append(task)
                if event.startswith("decision_"):
                    key = tuple(row[k] for k in ("project", "session_id", "task_id", "attempt_id", "decision_id"))
                    if event == "decision_required":
                        if key not in known:
                            known.add(key)
                            pending.add(key)
                            alerts += 1
                    else:
                        pending.discard(key)
            if day == 0:
                self.assertEqual(sorted(k[-1] for k in pending), expected["day_one_pending"])
        self.assertEqual(dict(delivered=delivered, failed_attempts=failed, unverified=sorted(unknown),
                              parallel_agents=sorted(agents), resumed=resumed, invalid=invalid,
                              day_one_pending=expected["day_one_pending"], pending=sorted(k[-1] for k in pending),
                              alerts_online=alerts, alerts_cold_start=len(pending)), expected)

    def test_decisions(self):
        args = ["--project", "demo/app", "--session-id", "s1", "--decision-id", "d1",
                "--task-id", "t1", "--attempt-id", "a1", "--assignment-id", "w1", "--pr", "42"]
        request = ["decision", "request", *args, "--summary", "Open follow-up PR?"]
        self.cli(*request, enabled="0")
        self.cli(*request[:-1], "verbatim secret", code=2)
        self.assertFalse(self.folder.exists())
        self.cli(*request)
        self.cli("decision", "resolve", *args)
        self.cli("decision", "cancel", *args, "--decision-id", "d2")
        rows = [json.loads(line) for path in self.folder.iterdir() for line in path.read_text().splitlines()]
        self.assertEqual([r["event"] for r in rows], ["decision_required", "decision_resolved", "decision_cancelled"])
        self.assertEqual([r["decision_id"] for r in rows], ["d1", "d1", "d2"])
        self.assertNotIn("summary", rows[1])
        self.assertNotIn("secret", str(rows))
        self.folder.chmod(0o755)
        self.assertIn("session", self.cli(*request, code=1))

    def test_torn_tail_and_unsafe_destination(self):
        args = ("event", "emit", "task_started", json.dumps(dict(META, task_id="task-42")))
        self.cli(*args)
        path, = self.folder.iterdir()
        with path.open("ab") as stream:
            stream.write(b'{"broken":')
        self.cli(*args)
        self.assertEqual(json.loads(path.read_bytes().splitlines()[-1])["task_id"], "task-42")
        path.chmod(0o644)
        self.cli(*args, code=1)
        self.folder = self.folder / "repo"
        (self.folder / ".git").mkdir(parents=True)
        self.folder = self.folder / "events"
        self.cli(*args, code=1)
        self.assertFalse(self.folder.exists())

    def test_codex_correlation(self):
        from unittest.mock import patch
        thread = "11111111-2222-4333-8444-555555555555"
        with patch.dict(os.environ, CODEX_THREAD_ID=thread, CODEX_SESSION_ID="group"):
            self.cli("event", "emit", "task_started", json.dumps(META))
            self.cli("decision", "request", "--session-id", "s1", "--project", "demo/app",
                     "--decision-id", "d1", "--summary", "Review blocker?")
            self.cli("event", "emit", "task_started", json.dumps(dict(META, schema_version="1.0")))
            self.cli("event", "emit", "task_started",
                     json.dumps(dict(META, schema_version="1.0", codex_session_id=thread)), code=2)
        for value in ("", "secret"):
            with patch.dict(os.environ, CODEX_THREAD_ID=value, CODEX_SESSION_ID=thread):
                self.cli("event", "emit", "task_started", json.dumps(META))
        rows = [json.loads(line) for path in sorted(self.folder.iterdir()) for line in path.read_text().splitlines()]
        self.assertEqual([r.get("codex_session_id") for r in rows], [thread, thread, None, None, None])
        self.assertEqual([r["session_id"] for r in rows], ["s1"] * 5)
        self.assertNotIn("secret", str(rows))
        self.assertEqual([r["schema_version"] for r in rows], ["1.1", "1.1", "1.0", "1.0", "1.0"])
