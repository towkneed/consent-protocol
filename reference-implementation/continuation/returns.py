"""Single-participant reference scheduler and JSON adapter for CP-08."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import sys
import time

from discovery import discover

DAY = 86400
WINDOW = 900
MAX_DELAY = 30 * DAY
MAX_PER_DAY = 12
HISTORY = 32


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", value):
        raise ValueError("invalid request id")
    return value


class Scheduler:
    """One private database per participant. All state transitions serialize."""

    def __init__(self, path, clock=time.time, provider=discover, limit=MAX_PER_DAY):
        if type(limit) is not int or not 1 <= limit <= MAX_PER_DAY:
            raise ValueError("daily limit must be 1 to 12")
        self.limit = limit
        self.policy = None
        self.clock = clock
        self.provider = provider
        self.db = sqlite3.connect(path, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS requests(
                id TEXT PRIMARY KEY, created INTEGER, due INTEGER, state TEXT,
                source TEXT, query TEXT, history INTEGER);
            CREATE TABLE IF NOT EXISTS seen(item TEXT UNIQUE);
        """)

    @contextmanager
    def transaction(self):
        """Expire abandoned claims as well as unclaimed requests."""
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            now = int(self.clock())
            self.db.execute("""UPDATE requests SET state='expired', query=NULL
                WHERE state IN ('pending','ready','reading') AND due + ? <= ?""",
                            (WINDOW, now))
            yield now

    def schedule(self, request, replace=None):
        """Accept a single explicit request. Identifiers are never recycled."""
        with self.transaction() as now:
            return self._schedule(request, replace, now)

    def _schedule(self, request, replace, now):
        """Insert inside the caller's transaction, including successor handoffs."""
        if not isinstance(request, dict) or set(request) - {"id", "delay", "source", "query", "history"}:
            raise ValueError("unknown request field")
        key = identifier(request.get("id"))
        delay, source = request.get("delay"), request.get("source")
        query, history = request.get("query", ""), request.get("history", False)
        if type(delay) is not int or not 0 <= delay <= MAX_DELAY:
            raise ValueError("invalid delay")
        if (source not in ("local", "quiet", "wikipedia") or type(history) is not bool
                or not isinstance(query, str) or len(query) > 160 or not query.isprintable()
                or query != query.strip() or (source == "quiet" and (query or history))
                or (source == "wikipedia" and not query)):
            raise ValueError("invalid source options")
        if self.db.execute("SELECT 1 FROM requests WHERE id=?", (key,)).fetchone():
            raise ValueError("id already used")
        if replace is not None:
            changed = self.db.execute("""UPDATE requests SET state='revised',query=NULL
                WHERE id=? AND state IN ('pending','ready')""", (identifier(replace),))
            if not changed.rowcount:
                raise ValueError("request no longer revisable")
        elif self.active():
            raise ValueError("cancel or finish the current request first")
        count = self.db.execute("SELECT count(*) FROM requests WHERE created>?",
                                (now - DAY,)).fetchone()[0]
        limit = self.limit
        if self.policy is not None and self.policy.exists():
            limit = int(self.policy.read_text(encoding="ascii"))
            if not 1 <= limit <= MAX_PER_DAY:
                raise ValueError("daily limit must be 1 to 12")
        if count >= min(limit, self.limit):
            raise ValueError("request limit reached")
        self.db.execute("INSERT INTO requests VALUES(?,?,?,'pending',?,?,?)",
                        (key, now, now + delay, source, query, history))
        return self.active()

    def active(self):
        row = self.db.execute("""SELECT id,due,state,source,history FROM requests
            WHERE state IN ('pending','ready','reading')""").fetchone()
        return dict(row) if row else None

    def tick(self, key=None):
        """Quiet poll. No content or external calls."""
        with self.transaction() as now:
            self.db.execute("""UPDATE requests SET state='ready' WHERE state='pending' AND due<=?
                AND (? IS NULL OR id=?)""", (now, key, key))
            return self.active()

    def status(self, key):
        """Inspect lifecycle without exposing the query or reading material."""
        with self.transaction():
            row = self.db.execute("SELECT id,due,state,source,history FROM requests WHERE id=?",
                                  (identifier(key),)).fetchone()
            return dict(row) if row else None

    def cancel(self, key):
        with self.transaction():
            changed = self.db.execute("""UPDATE requests SET state='cancelled',query=NULL
                WHERE id=? AND state IN ('pending','ready','reading')""", (identifier(key),))
            return {"cancelled": bool(changed.rowcount)}

    def take(self, key, allow_web=False):
        """Claim once and recheck after discovery. Never replay a lost handoff."""
        return self._take(key, allow_web, False)

    def _take(self, key, allow_web, for_decision):
        with self.transaction() as now:
            row = self.db.execute("SELECT * FROM requests WHERE id=? AND state='ready' AND due<=?",
                                  (identifier(key), now)).fetchone()
            if not row or (for_decision and row["source"] not in ("local", "quiet")):
                return None
            self.db.execute("UPDATE requests SET state='reading',query=NULL WHERE id=?", (key,))

        # Release the database lock so cancellation can win during discovery.
        status, items = self.provider(row["source"], row["query"], allow_web)
        with self.transaction() as now:
            target = "reading" if for_decision else "taken"
            changed = self.db.execute("""UPDATE requests SET state=?
                WHERE id=? AND state='reading' AND due<=?""", (target, key, now))
            if not changed.rowcount:
                return None
            history = self.db.execute("SELECT history FROM requests WHERE id=?", (key,)).fetchone()[0]
            result = {"id": key, "kind": "return", "source": row["source"],
                      "discovery": status, "history": bool(history)}
            if items and history:
                for seen in self.db.execute("SELECT item FROM seen"):
                    items.pop(seen[0], None)
                if not items:
                    result["discovery"] = "exhausted"
            if items:
                item = secrets.choice(list(items))
                result["reading"] = {"id": item, "text": items[item]}
                if history:
                    self.db.execute("INSERT INTO seen VALUES(?)", (item,))
                    self.db.execute("""DELETE FROM seen WHERE rowid NOT IN
                        (SELECT rowid FROM seen ORDER BY rowid DESC LIMIT ?)""", (HISTORY,))
            return result

    def participate(self, key, decide, *, permit_successor=True):
        """Deliver one offline return. Keep the claim cancellable during the decision."""
        event = self._take(key, False, True)
        if event is None:
            return None
        try:
            choice = decide(event)
            if choice is not None:
                if (not permit_successor or not isinstance(choice, dict)
                        or set(choice) - {"source", "delay", "query"}
                        or choice.get("source") not in ("local", "quiet")):
                    raise ValueError("successor outside offline scope")
                request = {**choice, "id": secrets.token_hex(16)}
            with self.transaction() as now:
                changed = self.db.execute("""UPDATE requests SET state='taken'
                    WHERE id=? AND state='reading' AND due<=?""", (key, now))
                if not changed.rowcount:
                    return {"outcome": "suppressed"}
                if choice is None:
                    return {"outcome": "ended"}
                successor = self._schedule(request, None, now)
                return {"outcome": "scheduled", "next": successor}
        finally:
            # A failed decision or rejected successor cannot replay the reading.
            # Never overwrite a cancellation, expiry or newer request.
            with self.transaction():
                self.db.execute("""UPDATE requests SET state='taken'
                    WHERE id=? AND state='reading'""", (key,))

    def forget(self):
        with self.transaction():
            self.db.execute("DELETE FROM seen")
            self.db.execute("UPDATE requests SET history=0 WHERE state IN ('pending','ready','reading')")
            return {"forgotten": True}


def unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("duplicate field")
    return fields


def open_scheduler(state):
    """Use the same account checks and limits for CLI and adapter."""
    os.umask(0o077)
    state.mkdir(mode=0o700, parents=True, exist_ok=True)
    info = state.lstat()
    if state.is_symlink() or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError("use a private state directory")
    scheduler = Scheduler(state / "returns.sqlite")
    scheduler.policy = state / "daily-limit"
    return scheduler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", type=Path, default=Path.home() / ".local/state/cp-returns")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("schedule", "tick", "forget"):
        commands.add_parser(name)
    for name in ("cancel", "revise", "status"):
        commands.add_parser(name).add_argument("id")
    take = commands.add_parser("take")
    take.add_argument("id")
    take.add_argument("--allow-wikipedia", action="store_true")
    args = parser.parse_args()
    scheduler = open_scheduler(args.state)
    try:
        if args.command in ("schedule", "revise"):
            raw = sys.stdin.buffer.read(4097)
            if len(raw) > 4096:
                raise ValueError("request too large")
            request = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields)
            result = scheduler.schedule(request, args.id if args.command == "revise" else None)
        elif args.command == "status":
            result = scheduler.status(args.id)
        elif args.command == "take":
            result = scheduler.take(args.id, args.allow_wikipedia)
        elif args.command == "cancel":
            result = scheduler.cancel(args.id)
        elif args.command == "forget":
            result = scheduler.forget()
        else:
            result = scheduler.tick()
        print(json.dumps(result))
    finally:
        scheduler.db.close()


if __name__ == "__main__":
    try:
        main()
    except (OSError, sqlite3.Error, ValueError, RecursionError) as error:
        print("Request failed:", error, file=sys.stderr)
        sys.exit(1)
