"""Private lifecycle metadata. Publication never grants permission."""

from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import re
import stat
import sys
import time
import uuid


def now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def identifier():
    return uuid.uuid4().hex


def schema():
    return json.loads(Path(__file__).with_name("contracts").joinpath("event.json").read_text())


def validate(record):
    spec = schema()
    required = set(spec["required"])
    for rule in spec["allOf"]:
        if record.get("event") in rule["if"]["properties"]["event"]["enum"]:
            required.update(rule["then"]["required"])
    if required - record.keys():
        raise ValueError
    for key, value in record.items():
        field = spec["properties"][key]
        if "enum" in field and value not in field["enum"]:
            raise ValueError
        if field["type"] == "integer":
            if type(value) is not int or value < field["minimum"] or value > 2**53-1:
                raise ValueError
        elif not isinstance(value, str) or not re.fullmatch(field.get("pattern", ".*"), value):
            raise ValueError
        elif re.search("gh[pousr]_|github_pat_|^sk-|AKIA|password|secret|token", value, re.I):
            raise ValueError
    if "codex_session_id" in record and record["schema_version"] == "1.0":
        raise ValueError
    datetime.fromisoformat(record["timestamp"].replace("Z", "+00:00"))


def directory(create=True):
    root = Path(os.getenv("EW_EVENT_DIR", "~/.local/state/engineering-workflow/events")).expanduser()
    if not root.is_absolute() or root.is_symlink():
        raise ValueError
    root = root.resolve()
    for parent in (root, *root.parents):
        if (parent / ".git").exists() or (parent / "HEAD").is_file() and (parent / "objects").is_dir():
            raise ValueError
    if not create and not root.exists():
        return root
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    check_private(root.stat(), stat.S_IFDIR | 0o700)
    return root


def check_private(info, mode):
    if info.st_uid != os.getuid() or info.st_mode != mode:
        raise ValueError


def append(record):
    data = json.dumps(record, separators=(",", ":")).encode() + b"\n"
    path = directory() / (record["timestamp"][:10] + ".jsonl")
    flags = os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK
    with os.fdopen(os.open(path, flags, 0o600), "a+b", buffering=0) as stream:
        info = os.fstat(stream.fileno())
        check_private(info, stat.S_IFREG | 0o600)
        if info.st_nlink != 1:
            raise ValueError
        deadline = time.monotonic() + 2
        while True:
            try:
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    raise
                time.sleep(0.01)
        if stream.seek(0, 2):
            stream.seek(-1, 2)
            if stream.read(1) != b"\n":
                data = b"\n" + data
        if stream.write(data) != len(data):
            raise OSError


def warn():
    print("ew: event unavailable. Keep work and questions visible in the session.", file=sys.stderr)


def publish(event, **fields):
    if os.getenv("EW_EVENTS") == "0":
        return 0
    record = dict(timestamp=now(), event_id=identifier(), event=event)
    record.update(fields)
    # A Codex session can group several threads. Only the emitting thread identifies this agent.
    thread = os.getenv("CODEX_THREAD_ID", "")
    if record.get("schema_version") != "1.0" and re.fullmatch(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", thread):
        record.setdefault("codex_session_id", thread)
    record.setdefault("schema_version", "1.1" if "codex_session_id" in record else "1.0")
    try:
        validate(record)
    except (OSError, KeyError, TypeError, ValueError):
        print("ew: invalid event metadata. Check contracts/event.json.", file=sys.stderr)
        return 2
    try:
        append(record)
    except (OSError, ValueError, RuntimeError):
        warn()
        return 1
    return 0


def commands(parsers):
    emit = parsers.add_parser("event", help="Publish local lifecycle metadata").add_subparsers(required=True)
    command = emit.add_parser("emit", allow_abbrev=False)
    command.add_argument("event")
    command.add_argument("metadata", help="JSON object of contract fields")

    actions = parsers.add_parser("decision", help="Report a human decision").add_subparsers(required=True)
    for action, state in (("request", "required"), ("resolve", "resolved"), ("cancel", "cancelled")):
        decision = actions.add_parser(action, allow_abbrev=False)
        decision.set_defaults(event="decision_" + state)
        for key in ("project", "decision-id", "session-id"):
            decision.add_argument("--" + key, required=True)
        for key in ("task-id", "attempt-id", "assignment-id"):
            decision.add_argument("--" + key)
        for key in ("issue", "pr"):
            decision.add_argument("--" + key, type=int)
        decision.add_argument("--mode", default="interactive")
        if action == "request":
            decision.add_argument("--summary", required=True)


def run(args):
    if args.command == "decision":
        fields = {k: v for k, v in vars(args).items() if k != "command" and v is not None}
        fields.setdefault("task_id", fields["decision_id"])
        fields.setdefault("attempt_id", fields["decision_id"])
        return publish(producer="lead", **fields)

    try:
        fields = json.loads(args.metadata)
        if not isinstance(fields, dict) or "event" in fields:
            raise ValueError
    except (ValueError, RecursionError):
        print("ew: expected a metadata object", file=sys.stderr)
        return 2
    return publish(args.event, **fields)
