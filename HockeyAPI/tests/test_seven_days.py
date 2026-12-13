import unittest
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import patch
from zoneinfo import ZoneInfo

from handlers.Event_Handler import EventHandler
from location_handlers.AppleValley import AppleValley
from location_handlers.Rosemount import Rosemount


class SevenDayTests(unittest.TestCase):
    @patch("handlers.Event_Handler.datetime")
    def test_seven_local_dates_exclude_past_and_day_eight(self, clock):
        clock.now.return_value = datetime(2026, 12, 27, 16, tzinfo=ZoneInfo("America/Chicago"))
        times = ["2026-12-27 15:59", "2026-12-27 16:00", "2027-01-02 23:59", "2027-01-03 00:00"]
        rows = [SimpleNamespace(start_time=datetime.fromisoformat(t)) for t in times]
        self.assertEqual(EventHandler().filter_events_next_seven_days(rows), rows[1:3])

    @patch("location_handlers.AppleValley.datetime", wraps=datetime)
    def test_apple_valley_sundays_are_distinct_and_use_current_season(self, clock):
        clock.now.return_value = datetime(2027, 1, 3, 9)
        events = AppleValley().get_events()
        self.assertEqual([e.start_time.day for e in events], [3, 10, 17, 24])

    def test_next_rosemount_calendar_uses_its_own_month(self):
        events = Rosemount().extract_events_from_pdf_table(
            [["2\nOpen Skate\n1:30-3:00pm"]], datetime(2027, 1, 1))
        self.assertEqual(events[0].start_time, datetime(2027, 1, 2, 13, 30))
