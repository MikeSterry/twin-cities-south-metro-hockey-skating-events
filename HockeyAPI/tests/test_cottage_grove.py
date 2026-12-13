import calendar
import unittest
from datetime import date, datetime
from unittest.mock import patch

from enums.Event_Type import EventType
from location_handlers.CottageGrove import CottageGrove


class CottageGroveTests(unittest.TestCase):
    def setUp(self):
        self.source = CottageGrove()

    def test_monthly_link_discovery(self):
        html = """
        <a href="/371/Public-Skate-Sessions">Public Skate Sessions</a>
        <a href="/DocumentCenter/View/7493">December Public Skate Sessions revised 12/7/26</a>
        <a href="/DocumentCenter/View/7496">January 2027 Public Skate Sessions (PDF)</a>
        <a href="https://example.org/DocumentCenter/View/1">March Public Skate Sessions</a>
        """
        links = self.source.links(html)
        self.assertEqual(set(links), {12, 1})
        self.assertTrue(links[12].endswith("/7493"))

    def test_mixed_sessions_and_noon(self):
        cell = """Contract Ice 6:00-8:15a
        Stick & Puck Mites-Squirts
        9:45-10:45a (W)
        Train for Skaters
        3:00-4:30p(W)
        Open Skate 11:15-12:15p (LR)
        Cosmic Skate
        6:00-7:00p (S)"""
        events = self.source.parse_cell(cell, date(2026, 12, 29), 7)
        self.assertEqual([e.start_time.hour for e in events], [9, 11, 18])
        self.assertEqual(events[1].end_time.hour, 12)
        self.assertEqual(events[0].event_type, EventType.STICK_AND_PUCK)
        self.assertIn("Mites-Squirts", events[0].notes)
        self.assertIn("Cosmic", events[2].notes)

    def test_sunday_first_grid_and_printed_dates(self):
        grid = [[str(day) if day else "" for day in week]
                for week in calendar.Calendar(calendar.SUNDAY).monthdayscalendar(2027, 1)]
        grid[0][0] = "Open Skate 1:00-2:00p (S)"
        grid[0][5] = "Stick & Puck- 2 Rinks\n1\n10:15-11:15a (LR&S)"
        grid[-1][0] = "Open Skate\n31\n3:00-4:00p (S)"
        january = date(2027, 1, 1)
        first, last = self.source.parse_grid(grid, january, 7)
        self.assertEqual(first.start_time.date(), january)
        self.assertEqual(first.arena.notes, "Logistics & South")
        self.assertEqual(last.start_time.day, 31)
        grid[-1][0] = "30"
        with self.assertRaises(ValueError):
            self.source.parse_grid(grid, january, 7)

    @patch("location_handlers.CottageGrove.datetime", wraps=datetime)
    def test_two_calendars_at_year_end(self, clock):
        clock.now.return_value = datetime(2026, 12, 31)
        with patch.object(self.source, "download", return_value=b""), \
             patch.object(self.source, "links", return_value={12: "dec", 1: "jan"}), \
             patch.object(self.source, "parse_pdf", return_value=[]) as parse:
            self.source.get_events()
        self.assertEqual([c.args[1] for c in parse.call_args_list],
                         [date(2026, 12, 1), date(2027, 1, 1)])
