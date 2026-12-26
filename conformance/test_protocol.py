"""Synthetic checks. All traces are independent and have no live effects."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reference-implementation"))
from protocol import Participant, evaluate, read_trace, unique_object


def choice(action, revision=4, actor="b"):
    return dict(type="decision", actor=actor, revision=revision, choice=action)


class Exchange(unittest.TestCase):
    def setUp(self):
        self.trace = read_trace(ROOT / "examples/exchange.json")
        self.offer = self.trace["events"][:8]
        self.send, self.withdraw, self.finish = self.trace["events"][8:]

    def run_trace(self, *events):
        return evaluate(dict(self.trace, events=self.offer + list(events)))

    def test_reversing_participants_preserves_refusal_and_withdrawal(self):
        for sender, recipient in [("a", "b"), ("b", "a")]:
            request = dict(self.send, sender=sender)
            refusal = self.offer[:2] + [choice("decline", 1, recipient)]
            # Later decisions cannot reactivate the refused offer.
            refusal.extend(self.offer[2:] + [request])
            self.assertEqual(evaluate(dict(self.trace, events=refusal)), ["blocked"])
            self.assertEqual(self.run_trace(request, choice("withdraw", 4, recipient),
                                            self.finish), ["reserved", "blocked"])

    def test_published_example(self):
        self.assertEqual(evaluate(self.trace), ["reserved", "blocked"])

    def test_either_sender_can_complete_once(self):
        for sender in "ab":
            turn = dict(self.send, sender=sender)
            self.assertEqual(self.run_trace(turn, self.finish, self.finish, turn),
                             ["reserved", "eligible", "blocked", "blocked"])

    def test_silence_and_missing_grants(self):
        for i in range(8):
            self.assertEqual(evaluate(dict(self.trace, events=self.offer[:i]+[self.send])), ["blocked"])
        for actor in "ab":
            for scope in ["contact", "share"]:
                event = choice("revoke-"+scope, 0, actor)
                revisions = [5 if key == actor else 4 for key in "ab"]
                self.assertEqual(self.run_trace(event, dict(self.send, revisions=revisions)), ["blocked"])

    def test_stop_during_delivery_from_either_side(self):
        for actor in "ab":
            for action in ["question", "condition", "pause", "decline", "withdraw",
                           "revoke-share", "revoke-contact"]:
                self.assertEqual(self.run_trace(self.send, choice(action, 0, actor), self.finish),
                                 ["reserved", "blocked"])

    def test_regrant_does_not_revive_pending_delivery(self):
        self.assertEqual(self.run_trace(self.send, choice("revoke-share"), choice("share", 5),
                                        self.finish, dict(self.send, id="next", revisions=[4, 6])),
                         ["reserved", "blocked", "reserved"])

    def test_changed_scope(self):
        for key in ["room", "purpose", "sessions", "offers"]:
            request = deepcopy(self.send)
            request["scope"][key] = ["x", "y"] if key in ["sessions", "offers"] else "other"
            self.assertEqual(self.run_trace(request), ["blocked"])

    def test_expiry_and_clock_reversal(self):
        end = dict(type="advance", to=10)
        self.assertEqual(self.run_trace(self.send, end, self.finish, dict(self.send, id="next")),
                         ["reserved", "blocked", "blocked"])
        with self.assertRaises(ValueError):
            self.run_trace(end, dict(end, to=9))

    def test_budget_and_unknown_id(self):
        self.trace["budget"] = 1
        self.assertEqual(self.run_trace(self.finish, self.send, dict(self.send, id="other")),
                         ["blocked", "reserved", "blocked"])

    def test_stale_and_future_revisions(self):
        for n in [3, 5]:
            self.assertEqual(self.run_trace(dict(self.send, revisions=[n, 4])), ["blocked"])

    def test_schema_rejects_extensions_and_invalid_input(self):
        for bad in [choice("export"), choice("accept", True), choice("invite", actor="c"),
                    dict(self.send, id="x\n"), dict(self.send, secret="unexpected"),
                    dict(self.send, scope=dict(self.send["scope"], audience=["a","b","c"]))]:
            with self.assertRaises(ValueError):
                self.run_trace(bad)
        with self.assertRaises(ValueError):
            unique_object([("actor","a"),("actor","b")])

    def test_closed_offer_cannot_be_reissued(self):
        for action in ["decline", "withdraw"]:
            p = Participant()
            for decision in ["invite", action, "invite", "reopen", "accept", "contact", "share"]:
                p.decide(p.revision, decision)
            self.assertEqual((p.state, p.grants), ("closed", set()))

    def test_reopen_needs_fresh_decisions(self):
        p = Participant()
        for event in ["invite", "accept", "contact", "share", "pause", "accept", "reopen"]:
            p.decide(p.revision, event)
        self.assertEqual((p.state, p.grants), ("offered", set()))
        p.decide(1, "accept")
        self.assertEqual(p.state, "offered")
        p.decide(p.revision, "accept")
        p.decide(2, "contact")
        self.assertFalse(p.grants)
