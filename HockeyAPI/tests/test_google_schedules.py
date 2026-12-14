import unittest
from datetime import datetime
from unittest.mock import Mock

from handlers.Event_Handler import EventHandler
from location_handlers.GoogleSchedules import EdenPrairie, EdenPrairieKids, Mariucci


def calendar(*entries):
    return "\r\n".join(["BEGIN:VCALENDAR", *entries, "END:VCALENDAR"])


def entry(title, times="DTSTART:20261219T173000Z\nDTEND:20261219T184500Z", status="CONFIRMED"):
    return (f"BEGIN:VEVENT\nSTATUS:{status}\nSUMMARY:{title}\n{times}\n"
            "LOCATION:Eden Prairie Rink 2\nEND:VEVENT")


class GoogleSchedulesTests(unittest.TestCase):
    def test_separate_feeds_and_central_time(self):
        feed = calendar(entry("Open Skate"), entry("Kids Open Skate"),
                        entry("Adult Open Skate"), entry("Dev Figure"),
                        entry("Open Skate", status="CANCELLED"),
                        entry("Open Skate", "DTSTART:broken\nDTEND:broken"))
        public, = EdenPrairie().parse(feed)
        kids, = EdenPrairieKids().parse(feed)
        self.assertEqual(public.start_time, datetime(2026, 12, 19, 11, 30))
        self.assertEqual(public.end_time.hour, 12)
        self.assertEqual(public.arena.notes, "Eden Prairie Rink 2")
        self.assertEqual(kids.cost.get_cost(), 8)
        self.assertIn("3–11", kids.notes)

    def test_summer_offset_and_folded_lines(self):
        event, = EdenPrairie().parse(calendar(entry(
            "Open Sk\r\n ate", "DTSTART:20260710T170000Z\nDTEND:20260710T180000Z")))
        self.assertEqual(event.start_time.hour, 12)

    def test_mariucci_title_hours_and_exclusions(self):
        date = "DTSTART;VALUE=DATE:20261214"
        title = "Open Skate 12:15p-1:45p"
        event, = Mariucci().parse(calendar(
            entry(title, date), entry(title, date, "CANCELLED"),
            entry("No Open Skate", date), entry("Open Skate 3p-1p", date),
            entry("Open Skate 9am-10am")))
        self.assertEqual(event.start_time, datetime(2026, 12, 14, 12, 15))
        self.assertEqual(event.end_time.hour, 13)
        self.assertEqual(event.cost.get_cost(), 3.5)

    def test_invalid_feed_does_not_look_empty(self):
        with self.assertRaises(ValueError):
            EdenPrairie().parse("<html>Error</html>")

    def test_cache_keys_are_unique(self):
        cache = Mock()
        EventHandler(cache=cache).get_location_events()
        keys = [key for key, _ in cache.load.call_args.args[0]]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertTrue({"Minneapolis", "Minneapolis Mariucci", "Eden Prairie",
                         "Eden Prairie Kids"}.issubset(keys))
