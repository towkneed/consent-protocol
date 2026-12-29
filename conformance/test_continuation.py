"""Synthetic checks. No live participant, system timer or external request."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reference-implementation/continuation"))
from discovery import discover
from returns import MAX_PER_DAY, Scheduler, WINDOW, unique_fields


class Returns(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.now = 100
        self.path = Path(folder.name) / "fixture.sqlite"
        self.host = self.open()
        self.other = self.open()
        self.request = dict(id="first", delay=0, source="local", query="ocean", history=True)

    def open(self):
        scheduler = Scheduler(self.path, clock=lambda: self.now)
        self.addCleanup(scheduler.db.close)
        return scheduler

    def ready(self, **changes):
        request = {**self.request, **changes}
        self.host.schedule(request)
        self.assertEqual("ready", self.host.tick()["state"])
        return request["id"]

    def test_restart_no_replay_or_successor(self):
        self.host.schedule(dict(self.request, delay=12))
        restarted = self.open()
        self.assertEqual("pending", restarted.tick()["state"])
        self.assertIsNone(restarted.take("first"))
        self.now += 12
        self.assertEqual(restarted.tick(), self.host.tick())
        self.assertEqual("return", restarted.take("first")["kind"])
        self.assertIsNone(self.host.take("first"))
        with self.assertRaises(ValueError):
            self.open().schedule(self.request)
        self.assertIsNone(self.open().tick())

    @patch("discovery.HTTPSConnection", side_effect=AssertionError("unexpected network"))
    def test_offline_surprise_exhaustion_and_forgetting(self, network):
        results = [self.host.take(self.ready(id=str(i))) for i in range(3)]
        self.assertNotEqual(results[0]["reading"], results[1]["reading"])
        self.assertEqual("exhausted", results[2]["discovery"])
        self.host.forget()
        self.assertIn("reading", self.host.take(self.ready(id="again", query="")))
        self.assertEqual("no-match", self.host.take(self.ready(id="none", query="xyz"))["discovery"])
        network.assert_not_called()

    def test_quiet_no_history(self):
        key = self.ready(source="quiet", history=False, query="")
        with patch("discovery.CARDS") as cards:
            self.assertEqual("quiet", self.host.take(key)["discovery"])
            cards.items.assert_not_called()
        self.assertIsNone(self.host.tick())

    def test_cancel_replace_conflict_and_expire(self):
        key = self.ready()
        with self.assertRaises(ValueError):
            self.host.schedule(dict(self.request, id="other"))
        self.assertTrue(self.other.cancel(key)["cancelled"])
        self.assertFalse(self.other.cancel(key)["cancelled"])
        new = self.ready(id="second", query="math")
        self.assertIsNone(self.host.take(key))
        self.now += WINDOW
        self.assertIsNone(self.host.take(new))

    def test_cancel_during_lookup(self):
        def lookup(*args):
            self.assertIsNone(self.other.take("first"))
            self.other.cancel("first")
            return "available", {"id": "late"}

        self.host.provider = lookup
        self.assertIsNone(self.host.take(self.ready(source="wikipedia"), True))
        self.assertIsNone(self.open().tick())

    def test_forget_during_lookup(self):
        def lookup(*args):
            self.other.forget()
            return "available", {"id": "late"}

        self.host.provider = lookup
        self.assertFalse(self.host.take(self.ready())["history"])
        self.assertEqual(0, self.host.db.execute("SELECT count(*) FROM seen").fetchone()[0])

    def test_crash_leaves_no_replay(self):
        def crash(*args):
            raise RuntimeError("interrupted")

        self.host.provider = crash
        with self.assertRaises(RuntimeError):
            self.host.take(self.ready())
        self.assertIsNone(self.open().take("first"))
        self.now += WINDOW
        self.assertIsNone(self.host.tick())

    @patch("discovery.HTTPSConnection")
    def test_search_opt_in_and_failure(self, connection):
        result = self.host.take(self.ready(source="wikipedia"))
        self.assertEqual("disabled", result["discovery"])
        connection.assert_not_called()
        response = connection.return_value.getresponse.return_value
        response.status = 200
        response.read.return_value = b'{"query":{"search":[{"pageid":1,"title":"Sea"}]}}'
        result = self.host.take(self.ready(id="second", source="wikipedia"), True)
        self.assertEqual("Sea", result["reading"]["text"])
        response.status = 302
        self.assertEqual(("unavailable", {}), discover("wikipedia", "sea", True))
        connection.side_effect = TimeoutError
        result = self.host.take(self.ready(id="third", source="wikipedia"), True)
        self.assertEqual("unavailable", result["discovery"])
        self.assertEqual("return", result["kind"])

    def test_bad_requests(self):
        for change in [dict(id=""), dict(source="file"), dict(history=1), dict(delay=True),
                       dict(delay=-1), dict(delay=9999999), dict(source="quiet"),
                       dict(query="x"*161), dict(query="a\nb"), dict(work=True)]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.host.schedule({**self.request, **change})
        with self.assertRaises(ValueError):
            json.loads('{"source":"quiet","source":"wikipedia"}', object_pairs_hook=unique_fields)

    def test_atomic_revision_and_quota_rollback(self):
        first = self.ready()
        second = dict(id="second", delay=12, source="quiet")
        with self.assertRaises(ValueError):
            self.host.schedule(second, replace="unknown")
        self.assertEqual("ready", self.other.status(first)["state"])
        self.host.schedule(second, replace=first)
        self.assertEqual("revised", self.other.status(first)["state"])
        self.assertIsNone(self.other.take(first))
        self.host.limit = 2
        with self.assertRaises(ValueError):
            self.host.schedule(dict(second, id="third"), replace="second")
        self.assertEqual("pending", self.other.status("second")["state"])
        self.assertTrue(self.host.cancel("second")["cancelled"])

    def test_finite_budget(self):
        for i in range(MAX_PER_DAY):
            self.host.cancel(self.ready(id=str(i)))
        with self.assertRaises(ValueError):
            self.host.schedule(self.request)
        self.now += 86400
        self.ready()
