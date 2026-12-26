"""Evaluate a bounded synthetic trace. No I/O beyond local files and CLI output."""
from dataclasses import dataclass, field
import json
from pathlib import Path
import sys

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "schemas/exchange.json").read_text(encoding="utf-8"))
Draft202012Validator.check_schema(SCHEMA)
VALIDATOR = Draft202012Validator(SCHEMA)
GRANTS = frozenset({"contact", "share"})


@dataclass
class Participant:
    state: str = "unissued"
    revision: int = 0
    grants: set[str] = field(default_factory=set)

    def decide(self, revision, choice):
        """Apply an attributed decision within this scope. Ignore stale grants."""
        if self.state == "closed" or revision > self.revision:
            return
        fresh = revision == self.revision
        if self.state == "unissued":
            if choice != "invite" or not fresh:
                return
            self.state = "offered"
        elif choice in {"decline", "withdraw"}:
            self.state = "closed"
            self.grants.clear()
        elif choice in {"pause", "question", "condition"} and self.state != "paused":
            self.state = "paused"
            self.grants.clear()
        elif choice.startswith("revoke-") and choice[7:] in self.grants:
            self.grants.remove(choice[7:])
        elif not fresh:
            return
        elif choice == "reopen" and self.state == "paused":
            self.state = "offered"
        elif choice == "accept" and self.state == "offered":
            self.state = "accepted"
        elif self.state == "accepted" and choice in GRANTS - self.grants:
            self.grants.add(choice)
        else:
            return
        self.revision += 1


def evaluate(trace):
    """Return ordered reserve/complete outcomes. Reject malformed traces entirely."""
    if not VALIDATOR.is_valid(trace):
        raise ValueError("invalid trace shape")
    actors = {key: Participant() for key in trace["scope"]["audience"]}
    now = 0
    pending = {}
    used = set()
    outcomes = []

    def eligible(revisions):
        return (now < trace["expires"]
                and revisions == [p.revision for p in actors.values()]
                and all(p.state == "accepted" and p.grants == GRANTS for p in actors.values()))

    for event in trace["events"]:
        kind = event["type"]
        if kind == "decision":
            actors[event["actor"]].decide(event["revision"], event["choice"])
        elif kind == "advance":
            if event["to"] < now:
                raise ValueError("clock moved backwards")
            now = event["to"]
        elif kind == "reserve":
            key = event["id"]
            if (key not in used and len(used) < trace["budget"]
                    and event["scope"] == trace["scope"] and eligible(event["revisions"])):
                used.add(key)
                pending[key] = event["revisions"]
                outcomes.append("reserved")
            else:
                outcomes.append("blocked")
        elif kind == "complete":
            revisions = pending.pop(event["id"], None)
            outcomes.append("eligible" if eligible(revisions) else "blocked")
    return outcomes


def unique_object(pairs):
    """Reject ambiguous duplicate keys at every nesting level."""
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def read_trace(path):
    with path.open("rb") as stream:
        raw = stream.read(1_048_577)
    if len(raw) > 1_048_576:
        raise ValueError("trace too large")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: protocol.py TRACE.json")
    try:
        print(json.dumps(evaluate(read_trace(Path(sys.argv[1])))))
    except (ValueError, OSError, RecursionError):
        sys.exit("Trace rejected. Check file access, JSON, schema and event order.")
