import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch

import requests

from handlers.Event_Handler import EventHandler
from location_handlers.PublicSchedules import Hastings
from utils.FetchLog import fetch_events, report_failure


def summaries(output):
    return [json.loads(line) for line in output.getvalue().splitlines() if line.startswith("{")]


class FetchLogTests(unittest.TestCase):
    def test_empty_success_and_timeout_are_distinct(self):
        source = Mock()
        source.get_events.return_value = []
        with redirect_stdout(io.StringIO()) as output, self.assertLogs(level="ERROR"):
            with patch("location_handlers.PublicSchedules.requests.request",
                       side_effect=requests.Timeout("private details")):
                self.assertEqual(fetch_events("Hastings", Hastings()), [])
            self.assertEqual(fetch_events("Edina", source), [])
        failed, empty = summaries(output)
        self.assertEqual(failed["status"], "failed")
        self.assertEqual(failed["error"], "Timeout")
        self.assertNotIn("private details", output.getvalue())
        self.assertEqual(empty["status"], "success")
        self.assertEqual(empty["count"], 0)
        self.assertNotIn("error", empty)

    def test_partial_results_preserved(self):
        def partial():
            report_failure(ValueError())
            return ["first event"]

        source = Mock()
        source.get_events.side_effect = partial
        with redirect_stdout(io.StringIO()) as output, self.assertLogs(level="ERROR"):
            self.assertEqual(fetch_events("Lakeville", source), ["first event"])
        row, = summaries(output)
        self.assertEqual((row["status"], row["count"]), ("partial", 1))

    def test_all_sources_logged_even_if_one_worker_fails(self):
        handler = EventHandler()
        for name, source in vars(handler).items():
            if name.endswith("_handler"):
                source.get_events = Mock(return_value=[])
        for source in handler.public_schedules:
            source.get_events = Mock(return_value=[])
        handler.public_schedules[0].get_events.side_effect = RuntimeError()
        with redirect_stdout(io.StringIO()) as output, self.assertLogs(level="ERROR"):
            self.assertEqual(handler.get_events(), [])
        attempts = summaries(output)
        self.assertEqual([r["city"] for r in attempts if r["attempt"] == 2], ["Prior Lake"])
        rows = [r for r in attempts if r["attempt"] == 1]
        self.assertEqual(len(rows), 34)
        statuses = {row["city"]: row["status"] for row in rows}
        self.assertEqual(len(statuses), 34)
        self.assertEqual(statuses["Prior Lake"], "failed")
        for city in ("Minneapolis", "Woodbury", "Hastings", "Rosemount", "Chaska", "West St. Paul",
                     "Cottage Grove", "St. Paul", "Ramsey County", "Northfield", "St. Louis Park", "Victoria",
                     "Eden Prairie", "Eden Prairie Kids", "Minneapolis Mariucci",
                     "Brooklyn Park", "Maple Grove", "Maple Grove Youth", "Minnetonka", "New Hope", "Roseville", "Plymouth"):
            self.assertEqual(statuses[city], "success")
        self.assertTrue(all(row["duration_ms"] >= 0 for row in rows))
        self.assertIn("Total retrieval time:", output.getvalue())
