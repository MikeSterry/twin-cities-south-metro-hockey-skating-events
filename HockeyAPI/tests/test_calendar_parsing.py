import json
import unittest
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import patch

from location_handlers.Eagan import Eagan
from location_handlers.Lakeville import Lakeville
from location_handlers.Rosemount import Rosemount


class CalendarParsingTests(unittest.TestCase):
    def test_eagan_skips_missing_descriptions_and_invalid_dates(self):
        description = "Open Skate - All Ages\nAdmission: $5"
        valid = SimpleNamespace(
            name=None, description=description,
            begin=SimpleNamespace(datetime=datetime(2026, 12, 13, 12)),
            end=SimpleNamespace(datetime=datetime(2026, 12, 13, 13)),
        )
        calendar = SimpleNamespace(events=[
            SimpleNamespace(description=None),
            SimpleNamespace(description=description, begin=None),
            valid,
        ])
        event, = Eagan().parse_ics_to_events(calendar)
        self.assertEqual(event.cost.get_cost(), 5)
        self.assertEqual(event.start_time, valid.begin.datetime)

    def test_lakeville_preserves_equals_and_skips_bad_records(self):
        notes = "Prime Ice = $290hr w/Tax = 313.56"
        records = [
            {"AccountName": "PUBLIC OPEN SKATING"},
            {"AccountName": "PUBLIC OPEN SKATING",
             "FacilityName": "2.Ames Arena-Genz-Ryan Rink",
             "EventStartTime": "2026-12-13T13:00:00",
             "EventEndTime": "2026-12-13T14:00:00",
             "ScheduleNotes": notes},
        ]
        html = f"<script>var eventTypeResourceList = [];\n_onlineScheduleList = {json.dumps(records)};</script>"
        with patch("location_handlers.Lakeville.fetch_body", return_value=html):
            event, = Lakeville().get_events()
        self.assertIn(notes, event.notes)
        self.assertIn("Genz-Ryan", event.arena.name)

    @patch("location_handlers.Rosemount.datetime", wraps=datetime)
    def test_rosemount_special_event_and_new_year(self, clock):
        clock.now.return_value = datetime(2026, 12, 13)
        table = [[None, "13\nSunday Open Skate:\n1:30-3:00pm",
                  "14\nOpen Skate", "15\nOpen Skate\n25:00-3:00pm",
                  "20\nSunday Open Skate:\nFree Open Skate\nSkate with Santa\n1:30-3:00pm",
                  "1/1\nVacation Open Skate\n11:30a - 1:00p"]]
        regular, santa, vacation = Rosemount().extract_events_from_pdf_table(table)
        self.assertEqual(regular.cost.get_cost(), 2)
        self.assertEqual(santa.cost.get_cost(), 0)
        self.assertIn("Skate with Santa", santa.notes)
        self.assertEqual(santa.start_time, datetime(2026, 12, 20, 13, 30))
        self.assertEqual(vacation.start_time, datetime(2027, 1, 1, 11, 30))
        self.assertEqual(vacation.cost.get_cost(), 6)


if __name__ == "__main__":
    unittest.main()
