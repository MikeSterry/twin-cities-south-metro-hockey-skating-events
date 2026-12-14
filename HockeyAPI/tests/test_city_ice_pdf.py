import calendar
import unittest
from datetime import datetime
from unittest.mock import Mock

from location_handlers.CityIcePDF import NewHope, Roseville


class CityIceTests(unittest.TestCase):
    def test_new_hope_reads_published_rows_only(self):
        page = Mock()
        page.extract_text.return_value = """Open Skating Schedule
10/23/16 Friday North Rink $6 per person 6:30 PM 8:00 PM
12/21/26 Monday South Rink $6 per person 10:30 AM 11:45 AM
12/21/26 Monday South Rink Movie—free! 12:00 PM 2:00 PM
1/1/27 Friday North Rink $6 per person 6:30 PM 8:00 PM"""
        south, north = NewHope().parse_page(page)
        self.assertEqual(south.arena.notes, "South Rink")
        self.assertEqual(south.cost.cost, 6)
        self.assertEqual(south.end_time, datetime(2026, 12, 21, 11, 45))
        self.assertEqual(north.start_time, datetime(2027, 1, 1, 18, 30))
        self.assertEqual(north.arena.notes, "North Rink")

    def test_link_discovery(self):
        self.assertEqual(NewHope().links('<a href="/new.pdf">2027-28 Open Skating Schedule</a>'),
                         ["https://www.newhopemn.gov/new.pdf"])
        html = """<a href="/oval">OVAL PUBLIC SKATING</a>
        <a href="/walk">INDOOR WALKING TRACK</a>
        <a href="/indoor" aria-label="August">INDOOR ARENA - PUBLIC SKATING SCHEDULE</a>"""
        self.assertEqual(Roseville().links(html), ["https://www.cityofroseville.com/indoor"])
        with self.assertRaises(ValueError):
            Roseville().links('<a href="/oval">OVAL PUBLIC SKATING</a>')

    def test_indoor_calendar_ignores_other_programs(self):
        month = datetime(2026, 12, 1)
        cells = [((calendar.weekday(2026, 12, n) + 1) % 7, str(n)) for n in range(1, 32)]
        cells[15] = (3, """o16
Adult Open Hockey
8:30am - 9:45am
Public S kating
o
10:00am - 11:30am
Stick & Puck
Helmet required
11:30am - 12:45pm
Senior Public Skating
1:00pm - 2:30pm""")
        cells.append((5, "January 1\nPublic Skating\n10:00am-11:30am"))
        event, = Roseville().parse_cells(month, cells)
        self.assertEqual(event.start_time, datetime(2026, 12, 16, 10))
        self.assertEqual(event.end_time, datetime(2026, 12, 16, 11, 30))
        self.assertEqual(event.cost.cost, 8)
        with self.assertRaises(ValueError):
            Roseville().parse_cells(month, cells[1:])
