"""Exercise the local participant boundary without an account or network."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SRC = Path(__file__).resolve().parents[1] / "reference-implementation/continuation"
sys.path.insert(0, str(SRC))
from adapter import MAX_TURNS, ash, read_choice, run
from returns import Scheduler, WINDOW


class Adapter(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.state = Path(tmp.name)
        self.now = 100
        self.host = self.connect()
        self.other = self.connect()
        self.records = []
        self.host.schedule(dict(id="start", source="local", delay=0, query="ocean"))

    def connect(self):
        host = Scheduler(self.state / "returns.sqlite", clock=lambda: self.now)
        self.addCleanup(host.db.close)
        return host

    def drive(self, decide, **options):
        run(self.host, "start", decide, output=self.records.append, **options)

    @patch("discovery.HTTPSConnection", side_effect=AssertionError("no network"))
    def test_associations_and_no_replay(self, network):
        for request, card, topic, delay in [("start", "ocean", "math", 2),
                                            ("other", "ocean-night", "sky", 3)]:
            if request == "other":
                self.host.schedule(dict(id=request, source="local", delay=0, query="ocean"))
            self.host.tick()
            with patch("returns.secrets.choice", return_value=card):
                result = self.host.participate(request, ash)
            key = result["next"]["id"]
            self.assertEqual(self.now + delay, result["next"]["due"])
            self.assertIsNone(self.other.take(request))
            self.now += delay
            run(self.connect(), key, ash, output=self.records.append)
            self.assertEqual(topic, self.records[-2]["reading"]["id"])
            self.assertEqual("ended", self.records[-1]["outcome"])
            self.assertIsNone(self.host.tick())
        network.assert_not_called()

    def test_cancel_while_deciding(self):
        def decide(event):
            self.assertIsNone(self.other.take(event["id"]))
            self.assertTrue(self.other.cancel(event["id"])["cancelled"])
            self.other.schedule(dict(id="different", delay=0, source="quiet"))
            return dict(source="quiet", delay=0)

        self.drive(decide)
        self.assertEqual("suppressed", self.records[-1]["outcome"])
        self.assertEqual("pending", self.other.status("different")["state"])
        self.assertEqual("cancelled", self.host.status("start")["state"])

    def test_expiry_during_decision(self):
        def decide(event):
            self.now += WINDOW
            return dict(source="local", delay=1)

        self.drive(decide)
        self.assertEqual("expired", self.host.status("start")["state"])
        self.assertIsNone(self.host.tick())

    def test_hard_cap(self):
        self.drive(lambda event: dict(source="quiet", delay=0))
        events = [item for item in self.records if "kind" in item]
        self.assertEqual(MAX_TURNS, len(events))
        self.assertEqual(0, events[-1]["remaining"])
        self.assertIsNone(self.host.tick())

    def test_external_poll_never_ticks(self):
        self.drive(self.fail, external=True, wait=0)
        self.assertEqual("pending", self.host.status("start")["state"])

    def test_provider_scope(self):
        self.host.cancel("start")
        self.host.schedule(dict(id="web", delay=0, source="wikipedia", query="sky"))
        self.host.tick()
        self.assertIsNone(self.host.participate("web", self.fail))
        self.assertEqual("ready", self.host.status("web")["state"])

    def test_fail_closed(self):
        for i, choice in enumerate([dict(source="wikipedia", query="sky", delay=1),
                                    dict(source="local", history=True, delay=0),
                                    dict(source="quiet", delay=-1), False]):
            key = "start" if not i else str(i)
            if i:
                self.host.schedule(dict(id=key, delay=0, source="quiet"))
            self.host.tick()
            with self.assertRaises(ValueError):
                self.host.participate(key, lambda event: choice)
            self.assertIsNone(self.other.take(key))
            self.assertIsNone(self.other.tick())

    def test_quota_cannot_reopen_parent(self):
        self.host.limit = 1
        with self.assertRaises(ValueError):
            self.drive(ash)
        self.assertIsNone(self.other.tick())
        self.assertEqual("taken", self.other.status("start")["state"])

    def test_no_response_and_invalid_replies(self):
        reader, writer = os.pipe()
        self.addCleanup(os.close, reader)
        self.addCleanup(os.close, writer)
        self.assertIsNone(read_choice("start", reader, seconds=0))
        for line in [b'{"id":"wrong","next":null}', b'{"id":"start","next":null,"next":{}}']:
            os.write(writer, line + b"\n")
            with self.assertRaises(ValueError):
                read_choice("start", reader)

    def test_lower_limit_during_decision(self):
        self.host.policy = self.state / "daily-limit"

        def decide(event):
            self.host.policy.write_text("1", encoding="ascii")
            return dict(source="local", delay=1)

        with self.assertRaises(ValueError):
            self.drive(decide)
        self.assertIsNone(self.other.tick())

    def test_json_peer(self):
        # Keep the subprocess on wall time using a fresh fixture.
        with tempfile.TemporaryDirectory() as directory:
            peer = Scheduler(Path(directory) / "returns.sqlite")
            peer.schedule(dict(id="first", source="local", query="ocean", delay=0))
            peer.db.close()
            reply = dict(id="first", next=dict(source="quiet", delay=0))
            proc = subprocess.run([sys.executable, "-B", str(SRC / "adapter.py"),
                                   "--state", directory, "--stdio", "first"],
                                  input=json.dumps(reply) + "\n", text=True, timeout=5,
                                  capture_output=True, check=True)
            first, result, second, end = map(json.loads, proc.stdout.splitlines())
            self.assertEqual("first", first["id"])
            self.assertEqual(result["next"]["id"], second["id"])
            self.assertEqual("quiet", second["discovery"])
            self.assertEqual("ended", end["outcome"])
