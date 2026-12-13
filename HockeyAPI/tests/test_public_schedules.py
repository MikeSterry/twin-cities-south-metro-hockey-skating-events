import json
import unittest
from datetime import datetime
from unittest.mock import patch
from zoneinfo import ZoneInfo

import requests

from enums.Event_Type import EventType
from handlers.Event_Handler import EventHandler
from location_handlers.PriorLake import PriorLake
from location_handlers.PublicSchedules import Hastings, Minneapolis, Woodbury


def finnly(*labels):
    rows = [dict(AccountName=label, FacilityName=f"Rink {i}",
                 EventStartTime="2026-12-13T16:15:00", EventEndTime="2026-12-13T17:15:00")
            for i, label in enumerate(labels)]
    return "<script>_onlineScheduleList = " + json.dumps(rows) + ";</script>"


class PublicScheduleTests(unittest.TestCase):
    def test_woodbury_filters_and_preserves_rinks(self):
        events = Woodbury().parse(finnly("Paid Open Skate", None, "Paid Open Freestyle",
                                         "Paid Adult Open Hockey", "Paid Open Stick & Puck"))
        self.assertEqual([(e.event_type, e.cost.get_cost(), e.arena.notes) for e in events],
                         [(EventType.OPEN_SKATE, 9, "Rink 0"),
                          (EventType.STICK_AND_PUCK, 9, "Rink 4")])

    def test_parade_public_sessions_only(self):
        event, = Minneapolis().parse(finnly("MPRB Open Skating", "Adult Open Hockey"))
        self.assertEqual(event.arena.name, "Parade Ice Garden")
        self.assertEqual(event.cost.get_cost(), 5)

    def test_hastings_filters_center_and_type(self):
        rows = [dict(reservation_event_type_id=code, facilities=[],
                     start_time="2026-12-13 16:15:00", end_time="2026-12-13 17:15:00")
                for code in (41, 42, 43)]
        centers = [dict(center_id=i, events=[{}, *rows]) for i in (2, 3)]
        events = Hastings().parse(json.dumps({"body": {"center_events": centers}}))
        self.assertEqual([(e.event_type, e.cost.get_cost()) for e in events],
                         [(EventType.OPEN_SKATE, 6), (EventType.STICK_AND_PUCK, 8)])

    @patch("location_handlers.PriorLake.datetime", wraps=datetime)
    def test_dakotah_rollover_and_adult_exclusion(self, clock):
        clock.now.return_value = datetime(2026, 12, 31)
        html = "".join(f'<div class="schedule_item"><div class="data-row">'
                       f'<strong>January 1 | 10:45 am - 12:00 pm</strong>'
                       f'<span>{label}</span></div></div>'
                       for label in ("open hockey", "open skate"))
        event, = PriorLake().parse(html)
        self.assertEqual(event.start_time, datetime(2027, 1, 1, 10, 45))
        self.assertEqual(event.end_time, datetime(2027, 1, 1, 12))
        self.assertEqual(event.cost.get_cost(), 5)

    @patch("handlers.Event_Handler.datetime")
    def test_local_window_and_serialization(self, clock):
        clock.now.return_value = datetime(2026, 12, 13, 12, tzinfo=ZoneInfo("America/Chicago"))
        handler = EventHandler()
        events = Minneapolis().parse(finnly("MPRB Open Skating"))
        with patch.object(handler, "get_location_events", return_value=events):
            item, = handler.get_events()
        clock.now.assert_called_once_with(ZoneInfo("America/Chicago"))
        self.assertEqual(item["start_time"], "2026-12-13 16:15")
        self.assertEqual(item["arena"]["address"]["city"], "Minneapolis")

    @patch("location_handlers.PublicSchedules.requests.request", side_effect=requests.Timeout)
    def test_timeout_isolated(self, request):
        with self.assertLogs(level="ERROR"):
            self.assertEqual(Hastings().get_events(), [])
        self.assertEqual(request.call_args.kwargs["json"]["event_type_ids"], [42, 43])
        self.assertIn("timeout", request.call_args.kwargs)
