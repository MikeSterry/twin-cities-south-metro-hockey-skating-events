import json
import unittest
from datetime import date, datetime

from enums.Event_Type import EventType
from location_handlers.MetroSchedules import Northfield, StLouisPark, Victoria


INDOOR = """
<p>Indoor public skating is available at The Rec Center.</p>
<h4>Now – June 5, 2027</h4>
<table><tbody>
<tr><td>Monday, Wednesday, Friday</td><td>Noon – 1:30 p.m. (no skating Dec. 25 and 30, Jan. 1)</td></tr>
<tr><td>Saturday</td><td>11 a.m. – 12:30 p.m. (no skating Dec. 19, Feb. 13)</td></tr>
<tr><td>Sunday</td><td>2 – 3:30 p.m. (no skating March 21 and 28)</td></tr>
</tbody></table>
<h4>Outdoor skating</h4><table><tbody><tr><td>Friday</td><td>6 – 7 p.m.</td></tr></tbody></table>
"""


class MetroTests(unittest.TestCase):
    def test_northfield_local_time_and_cancellations(self):
        rows = []
        for i, (title, status) in enumerate([("Open Skate", "CONFIRMED"),
                                             ("Open Skate", "CANCELLED"),
                                             ("Open Hockey", "CONFIRMED")]):
            rows.append(f"""BEGIN:VEVENT
UID:{i}
SUMMARY:{title}
DTSTART:20261214T170000Z
DTEND:20261214T183000Z
LOCATION:<p>Ryt-Way Arena</p> - 1900 Cannon Road
STATUS:{status}
END:VEVENT""")
        calendar = "\n".join(["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:Test", *rows, "END:VCALENDAR"])
        event, = Northfield().parse(calendar)
        self.assertEqual(event.start_time, datetime(2026, 12, 14, 11))
        self.assertEqual(event.cost.get_cost(), 5)

    def test_indoor_weekdays_exceptions_and_season_end(self):
        source = StLouisPark()
        events = source.parse(INDOOR, date(2026, 12, 25))
        self.assertEqual(sorted(e.start_time for e in events), [
            datetime(2026, 12, 26, 11), datetime(2026, 12, 27, 14),
            datetime(2026, 12, 28, 12)])
        self.assertEqual(source.parse(INDOOR, date(2027, 6, 6)), [])
        with self.assertRaises(ValueError):
            source.parse(INDOOR.replace("Dec. 25", "TBD"))

    def test_victoria_sessions_only(self):
        rows = [dict(EventTypeName=kind, Closed=closed, FacilityName="Victoria East Rink",
                     EventStartTime="2026-12-14T06:00:00", EventEndTime="2026-12-14T08:00:00")
                for kind, closed in [("Open Skate", False), ("Developmental Hockey", False),
                                     ("Open Hockey", False), ("Open Skate", True)]]
        events = Victoria().parse("_onlineScheduleList = " + json.dumps(rows) + ";")
        self.assertEqual([e.event_type for e in events], [EventType.OPEN_SKATE, EventType.STICK_AND_PUCK])
        self.assertEqual(events[1].arena.notes, "Victoria East Rink")
