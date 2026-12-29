"""Bounded offline CP-08 participant adapter. No subprocess or network access."""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import select
import sqlite3
import sys
import time

from returns import identifier, open_scheduler, unique_fields

MAX_TURNS = 3
RESPONSE_SECONDS = 30


def emit(record):
    print(json.dumps(record), flush=True)


def ash(event):
    """Fictional policy. Follow one association, then leave the schedule empty."""
    item = event.get("reading", {}).get("id")
    if item == "ocean":
        return {"source": "local", "query": "math", "delay": 2}
    if item == "ocean-night":
        return {"source": "local", "query": "sky", "delay": 3}
    return None


def read_choice(key, fd, seconds=RESPONSE_SECONDS):
    """Read a single correlated line. Silence, EOF and JSON null end the loop."""
    deadline = time.monotonic() + seconds
    raw = bytearray()
    while len(raw) <= 4096:
        left = deadline - time.monotonic()
        if left <= 0 or not select.select([fd], [], [], left)[0]:
            return None
        byte = os.read(fd, 1)
        if not byte:
            return None
        if byte == b"\n":
            if not raw.strip():
                return None
            reply = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields)
            if reply is None:
                return None
            if (not isinstance(reply, dict) or set(reply) != {"id", "next"}
                    or reply["id"] != key):
                raise ValueError("uncorrelated response")
            return reply["next"]
        raw.extend(byte)
    raise ValueError("decision too large")


def run(host, key, decide, *, external=False, wait=180, output=emit):
    """Follow only this request and its explicit successor. Never adopt other work."""
    deadline = time.monotonic() + wait
    for turn in range(MAX_TURNS):
        while True:
            current = host.status(key)
            if not current or current["source"] not in ("local", "quiet"):
                output({"id": key, "outcome": "unavailable"})
                return
            if current["state"] != "pending":
                break
            if time.monotonic() >= deadline:
                output({"id": key, "outcome": "pending"})
                return
            if not external and current["due"] <= int(host.clock()):
                host.tick(key)
            else:
                time.sleep(0.5)
        if current["state"] != "ready":
            output({"id": key, "outcome": current["state"]})
            return

        remaining = MAX_TURNS - turn - 1

        def receive(event):
            output({**event, "remaining": remaining})
            return decide(event) if remaining else None

        result = host.participate(key, receive, permit_successor=remaining > 0)
        output({"id": key, **(result or {"outcome": "unavailable"})})
        if not result or result["outcome"] != "scheduled":
            return
        key = result["next"]["id"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("id", type=identifier)
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--external-tick", action="store_true",
                        help="only observe readiness from a separate timer")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--ash", action="store_true", help="synthetic association demo")
    mode.add_argument("--stdio", action="store_true", help="JSON lines on stdin and stdout")
    args = parser.parse_args()
    decide = ash if args.ash else lambda event: read_choice(event["id"], sys.stdin.fileno())
    host = open_scheduler(args.state)
    with closing(host.db):
        run(host, args.id, decide, external=args.external_tick)


if __name__ == "__main__":
    try:
        main()
    except (OSError, sqlite3.Error, ValueError, RecursionError) as error:
        print("Adapter stopped:", error, file=sys.stderr)
        sys.exit(1)
