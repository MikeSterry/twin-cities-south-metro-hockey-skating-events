import json
import unittest
from datetime import datetime

from enums.Event_Type import EventType
from location_handlers.NorthwestSchedules import BrooklynPark, CENTRAL, MapleGrove, MapleGroveYouth, Minnetonka


def calendar(*entries):
    data = ["BEGIN:VCALENDAR", "VERSION:2.0"]
    for index, entry in enumerate(entries):
        data.extend(["BEGIN:VEVENT", f"UID:session-{index}", entry, "END:VEVENT"])
    return "\r\n".join(data + ["END:VCALENDAR"])


class NorthwestSchedulesTests(unittest.TestCase):
    def test_local_recurrence_exclusion_and_weekend_price(self):
        data = calendar("SUMMARY:Open Skate\nSTATUS:CONFIRMED\n"
                        "DTSTART;TZID=America/Chicago:20260306T130000\n"
                        "DTEND;TZID=America/Chicago:20260306T143000\n"
                        "RRULE:FREQ=DAILY;COUNT=4\n"
                        "EXDATE;TZID=America/Chicago:20260307T130000")
        dates = MapleGrove().parse(data, datetime(2026, 3, 6, tzinfo=CENTRAL))
        self.assertEqual(sorted((e.start_time.day, e.start_time.hour, e.cost.cost) for e in dates),
                         [(6, 13, 6.5), (8, 13, 6.5), (9, 13, 4.5)])

    def test_youth_calendar_rejects_adult_and_cancelled_sessions(self):
        times = "DTSTART:20261228T173000Z\nDTEND:20261228T183000Z"
        data = calendar("SUMMARY:Youth Stick and Puck\nSTATUS:CONFIRMED\n" + times,
                        "SUMMARY:Adult Open Hockey\nSTATUS:CONFIRMED\n" + times,
                        "SUMMARY:Youth Stick and Puck\nSTATUS:CANCELLED\n" + times)
        now = datetime(2026, 12, 28, tzinfo=CENTRAL)
        event, = MapleGroveYouth().parse(data, now)
        self.assertEqual(event.start_time, datetime(2026, 12, 28, 11, 30))
        self.assertEqual(event.event_type, EventType.STICK_AND_PUCK)
        self.assertEqual(event.cost.cost, 8.5)
        self.assertIn("17 and under", event.notes)
        self.assertEqual(MapleGrove().parse(data, now), [])

    def test_brooklyn_park_filters_by_account_and_closure(self):
        row = dict(AccountName="Open Skate ", EventTypeName="Ice Out, Closed, Open Skate",
                   EventStartTime="2026-12-14T12:00:00", EventEndTime="2026-12-14T14:00:00",
                   FacilityName="Ice Arena 2", Closed=False)
        rows = [row, dict(row, Closed=True), dict(row, AccountName="Open Hockey"),
                dict(row, AccountName=None)]
        event, = BrooklynPark().parse("_onlineScheduleList = " + json.dumps(rows) + ";")
        self.assertEqual(event.arena.notes, "Ice Arena 2")
        self.assertEqual(event.cost.cost, 4)
        self.assertEqual(event.event_type, EventType.OPEN_SKATE)

    def test_minnetonka_public_sessions_and_rink_notes(self):
        times = "DTSTART:20261216T173000Z\nDTEND:20261216T190000Z"
        feed = calendar("SUMMARY:Public Skating\nDESCRIPTION:Arena A.\nSTATUS:CONFIRMED\n" + times,
                        "SUMMARY:Adult Open Hockey\nSTATUS:CONFIRMED\n" + times,
                        "SUMMARY:Public Skating\nSTATUS:CANCELLED\n" + times)
        event, = Minnetonka().parse(feed, datetime(2026, 12, 14, tzinfo=CENTRAL))
        self.assertEqual(event.start_time, datetime(2026, 12, 16, 11, 30))
        self.assertEqual(event.end_time, datetime(2026, 12, 16, 13))
        self.assertEqual(event.arena.address.city, "Minnetonka")
        self.assertIn("Arena A", event.notes)
        self.assertEqual(event.cost.cost, 5)
