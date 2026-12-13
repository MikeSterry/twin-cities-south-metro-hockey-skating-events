import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

from enums.Event_Type import EventType
from handlers.Event_Handler import EventHandler
from location_handlers.Lakeville import Lakeville


class LakevilleAddressTests(unittest.TestCase):
    def test_rinks_survive_deduplication_and_serialization(self):
        handler = EventHandler()
        lakeville = Lakeville()
        start = datetime.now() + timedelta(hours=1)
        for facility, name, street, zip_code in [
            ("4.Allina Health Pavilion Rink at Hasse Arena",
             "Allina Health Pavilion Rink at Hasse Arena", "8525 215th St W", "55044"),
            ("Future Rink", "Future Rink", "", ""),
        ]:
            with self.subTest(facility=facility):
                events = [
                    lakeville.create_event(
                        EventType.OPEN_SKATE, lakeville.create_arena(facility),
                        lakeville.cost, start, start + timedelta(hours=1), ""
                    )
                    for _ in range(2)
                ]
                with patch.object(handler, "get_location_events", return_value=events):
                    result, = handler.get_events()
                self.assertEqual(result["arena"]["name"], name)
                self.assertEqual(result["arena"]["address"], {
                    "street": street, "city": "Lakeville", "state": "MN", "zip_code": zip_code,
                })
