import json
import unittest
from datetime import datetime
from unittest.mock import patch

from enums.Event_Type import EventType
from location_handlers.PublicSchedules import TRIA
from location_handlers.RamseyCounty import ARENAS, RamseyCounty
from utils.FetchLog import fetch_result
from utils.ScheduleCache import ScheduleCache


def county_html(titles, extra=""):
    body = ("<ul><li>Free skate rental. Limited availability.</li></ul>"
            "<h4>Schedule</h4><ul><li>Wednesday, Jan. 6, 2027: 11 a.m.- 12:30 p.m.</li>"
            "<li>Friday, Dec. 18, 2026, 3:10 p.m. – 4:10 p.m.</li>" + extra + "</ul>")
    panels = [{"title": title, "body": {"processed": body}} for title in titles]
    node = {"content": [{"textItems": panels}]}
    data = {"props": {"pageProps": {"nodeResource": node}}}
    return '<script id="__NEXT_DATA__" type="application/json">' + json.dumps(data) + "</script>"


def tria_page():
    rows = [dict(AccountName="TRIA Rink", EventTypeName=label, Closed=closed,
                 EventStartTime="2026-12-18T14:00:00", EventEndTime="2026-12-18T15:00:00")
            for label, closed in [("Open Skate", False), ("Open Skate", True),
                                  ("Holiday", True), ("Private Rental", False)]]
    return "_onlineScheduleList = " + json.dumps(rows) + ";"


class RamseyTests(unittest.TestCase):
    def test_all_ages_only_with_real_municipalities(self):
        titles = [*ARENAS, "Aldrich Arena (Open Senior Skate for ages 55+)"]
        events = RamseyCounty().parse(county_html(titles))
        self.assertEqual(len(events), 10)
        self.assertEqual({e.arena.address.city for e in events},
                         {"St. Paul", "Maplewood", "Vadnais Heights"})
        self.assertEqual(events[0].end_time, datetime(2027, 1, 6, 12, 30))
        self.assertEqual(events[1].start_time, datetime(2026, 12, 18, 15, 10))
        self.assertTrue(all(e.event_type == EventType.OPEN_SKATE and e.cost.get_cost() == 0
                            for e in events))

    @patch("location_handlers.PublicSchedules.requests.request")
    def test_partial_and_missing_calendar(self, request):
        request.return_value.text = county_html(["Harding Arena"], "<li>Bad date</li>")
        with self.assertLogs(level="ERROR"):
            events, status = fetch_result("Ramsey County", RamseyCounty())
            self.assertEqual((len(events), status), (2, "partial"))
            request.return_value.text = "<html></html>"
            self.assertEqual(fetch_result("Ramsey County", RamseyCounty()), ([], "failed"))

    @patch("location_handlers.PublicSchedules.requests.request")
    def test_independent_cache_entries_for_saint_paul(self, request):
        def response(method, url, **kwargs):
            from unittest.mock import Mock
            return Mock(text=tria_page() if url == TRIA.url else county_html(["Highland Arena"]))

        request.side_effect = response
        cache = ScheduleCache()
        sources = [("St. Paul", TRIA()), ("Ramsey County", RamseyCounty())]
        events = cache.load(sources)
        self.assertEqual(len(events), 3)
        self.assertEqual(events[0].arena.name, "TRIA Rink")
        self.assertEqual(events[0].cost.get_cost(), 7)
        self.assertEqual(cache.load(sources), events)
        self.assertEqual(request.call_count, 2)
