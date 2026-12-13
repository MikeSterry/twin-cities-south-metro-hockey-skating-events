import json
import unittest
from unittest.mock import patch

from enums.Event_Type import EventType
from location_handlers.InverGroveHeights import InverGroveHeights
from location_handlers.Shakopee import Skakopee
from utils.FetchLog import fetch_result


def row(label, facility="East Rink", closed=False):
    return {
        "EventTypeName": label, "AccountName": "IGH Parks & Recreation",
        "FacilityName": facility, "Closed": closed,
        "EventStartTime": "2026-12-15T09:20:00", "EventEndTime": "2026-12-15T10:20:00",
    }


def schedule(*rows):
    html = f"<script>var eventTypeResourceList = [];\nvar _onlineScheduleList = {json.dumps(rows)};</script>"
    return patch("handlers.FinnlyConnectHandler.fetch_body", return_value=html)


class FinnlySchedules(unittest.TestCase):
    def test_igh_programs_and_rinks(self):
        with schedule(row("55+ Open Public Skating"), row("Open Public Skating", "West Rink"),
                      row("Stick & Puck"), row("Developmental Ice"), row("Open Hockey: Men Ages 16+"),
                      row("Open Public Skating", closed=True)):
            senior, public, hockey = InverGroveHeights().get_events()
        self.assertIn("55+", senior.notes)
        self.assertEqual(senior.arena.notes, "East Rink")
        self.assertEqual(public.arena.notes, "West Rink")
        self.assertEqual(public.event_type, EventType.OPEN_SKATE)
        self.assertEqual(hockey.event_type, EventType.STICK_AND_PUCK)
        self.assertEqual(hockey.cost.cost, 7)
        self.assertIn("Full gear", hockey.notes)

    def test_shakopee_labels_and_admission(self):
        with schedule(row("Open Skate "), row("Youth Open Hockey"), row("Open Hockey"),
                      row("Freestyle Figure Skating")):
            skate, youth, hockey = Skakopee().get_events()
        self.assertEqual(skate.event_type, EventType.OPEN_SKATE)
        self.assertIn("membership", skate.notes)
        self.assertIn("Youth", youth.notes)
        for event in (youth, hockey):
            self.assertEqual(event.event_type, EventType.STICK_AND_PUCK)
            self.assertNotIn("membership", event.notes)
        for event in (skate, youth, hockey):
            self.assertEqual(event.cost.cost, 11)
            self.assertIn("$16 nonresident", event.notes)

    def test_unmatched_schedule_warns_without_retry(self):
        with schedule(row("New Program")), self.assertLogs("handlers.FinnlyConnectHandler", "WARNING") as log:
            self.assertEqual(fetch_result("Shakopee", Skakopee()), ([], "success"))
        self.assertIn("Shakopee", log.output[0])

    def test_empty_schedule_is_valid(self):
        with schedule(), self.assertNoLogs("handlers.FinnlyConnectHandler", "WARNING"):
            self.assertEqual(fetch_result("Shakopee", Skakopee()), ([], "success"))

    def test_missing_schedule_triggers_retry(self):
        with patch("handlers.FinnlyConnectHandler.fetch_body", return_value="<html></html>"):
            self.assertEqual(fetch_result("Shakopee", Skakopee()), ([], "failed"))
