import json
import unittest
from datetime import date, datetime

from enums.Event_Type import EventType
from location_handlers.PublicSchedules import Chaska
from location_handlers.WestStPaul import WestStPaul

TIMETABLE = """
<h2><span>No Public Skating or Open Hockey on the following dates:</span></h2>
<h3>November 26 &amp; 27<br>December 24, 25, 28, 29, and 31<br>January 1 &amp; 18<br>February 15</h3>
<h3>Public Skating</h3>
<p>Mondays, Tuesdays, Thursdays, and Fridays<br>9:30am - 11am</p>
<p><strong>$5.00 per person</strong></p>
<h3>Open Hockey</h3><p>Mondays<br>11:30am - 1pm</p>
"""


class ChaskaTests(unittest.TestCase):
    def test_event_type_and_rink_take_precedence_over_account(self):
        rows = [
            dict(EventTypeName=label, AccountName="Open Skate", FacilityName=f"Rink {i}",
                 Closed=i == 4, EventStartTime="2026-12-13T14:00:00",
                 EventEndTime="2026-12-13T15:00:00")
            for i, label in enumerate(["Open Skate", "Developmental Youth Hockey",
                                       "Open Skate 18+", "Developmental Figure Skate", "Open Skate"])
        ]
        events = Chaska().parse("_onlineScheduleList = " + json.dumps(rows) + ";")
        self.assertEqual([(e.event_type, e.cost.get_cost(), e.arena.notes) for e in events],
                         [(EventType.OPEN_SKATE, 7, "Rink 0"),
                          (EventType.STICK_AND_PUCK, 15, "Rink 1")])


class WestStPaulTests(unittest.TestCase):
    def test_only_public_skating_and_full_week(self):
        events = WestStPaul().parse(TIMETABLE, date(2026, 12, 15))
        self.assertEqual([e.start_time for e in events],
                         [datetime(2026, 12, day, 9, 30) for day in (15, 17, 18, 21, 22)])
        self.assertEqual(events[0].end_time, datetime(2026, 12, 15, 11))
        self.assertEqual(events[0].cost.get_cost(), 5)
        self.assertEqual(events[0].event_type, EventType.OPEN_SKATE)

    def test_holiday_exclusions_across_year_boundary(self):
        for day in (date(2026, 12, 24), date(2026, 12, 28), date(2026, 12, 31)):
            with self.subTest(day=day):
                events = WestStPaul().parse(TIMETABLE, day)
                self.assertTrue(all(e.start_time.date() >= date(2027, 1, 4) for e in events))

    def test_updated_timetable(self):
        html = TIMETABLE.replace("9:30am - 11am", "1 pm – 2:15 pm").replace("$5", "$6")
        event = WestStPaul().parse(html, date(2026, 12, 18))[0]
        self.assertEqual(event.start_time.hour, 13)
        self.assertEqual(event.end_time.hour, 14)
        self.assertEqual(event.cost.get_cost(), 6)

    def test_unknown_closures_do_not_create_false_sessions(self):
        with self.assertRaises(ValueError):
            WestStPaul().parse(TIMETABLE.replace("January 1", "January TBD"))
