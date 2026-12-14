import json
import unittest
from datetime import datetime
from unittest.mock import Mock

from location_handlers.Plymouth import Plymouth


def month(date, label="Open Skate"):
    return f'''<table class="calendar_grid"><tr><td>
    <h2 class="current_month_title">{date:%B %Y}</h2></td></tr>
    <tr><td aria-label="Scheduled events, {date:%A, %B %d, %Y}">
    <div><span class="calendar_eventtime">6:30 p.m.</span>
    <a class="calendar_eventlink" href="/Home/Components/Calendar/Event/20580/2073">{label}</a>
    </div></td></tr></table>'''


def detail(status="EventScheduled"):
    data = {"@type": "Event", "name": "Open Skate", "eventStatus": status,
            "startDate": "2026-12-19T00:30+00:00", "endDate": "2026-12-19T02:15+00:00"}
    return '<script type="application/ld+json">' + json.dumps(data) + '</script>'


class PlymouthTests(unittest.TestCase):
    def setUp(self):
        self.source = Plymouth()
        self.day = datetime(2026, 12, 18)

    def test_published_duration_and_central_time(self):
        self.source.download = Mock(side_effect=[month(self.day), detail()])
        event, = self.source.get_events(self.day)
        self.assertEqual(event.start_time, datetime(2026, 12, 18, 18, 30))
        self.assertEqual(event.end_time, datetime(2026, 12, 18, 20, 15))
        self.assertNotIn("Estimated", event.notes)

    def test_rollover_and_blocked_details(self):
        first = datetime(2026, 12, 31)
        self.source.download = Mock(side_effect=[month(first), month(datetime(2027, 1, 1)), "<html>Privacy</html>"])
        with self.assertLogs("location_handlers.Plymouth", "WARNING") as logs:
            events = self.source.get_events(first)
        self.assertEqual(len(events), 2)
        self.assertIn("2 of 2", logs.output[0])
        self.assertTrue(self.source.download.call_args_list[1].args[0].endswith("/-curm-1/-cury-2027"))
        for event in events:
            self.assertEqual(event.end_time.hour, 20)
            self.assertIn("Estimated end time", event.notes)
        self.assertEqual(self.source.download.call_count, 3)

    def test_cancelled_and_moved_events_are_not_estimated(self):
        for status in ("EventCancelled", "EventPostponed", "https://schema.org/EventCancelled"):
            self.source.download = Mock(side_effect=[month(self.day), detail(status)])
            self.assertEqual(self.source.get_events(self.day), [])
        self.assertIsNone(self.source.end_time(detail(), self.day))

    def test_invalid_calendar_fails_and_adult_hockey_is_ignored(self):
        for html in ("<html>Privacy</html>", month(datetime(2026, 11, 1))):
            with self.assertRaises(ValueError):
                list(self.source.listings(html, self.day))
        self.assertEqual(list(self.source.listings(month(self.day, "Adult Open Hockey"), self.day)), [])
