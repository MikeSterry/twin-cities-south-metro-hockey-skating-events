"""Public sessions with explicit event allowlists and bounded network waits."""
import json
import logging
import re
from datetime import datetime

import requests

from enums.Event_Type import EventType
from models.Address import Address
from models.Arena import Arena
from models.Cost import Cost
from models.Event import Event
from utils.FetchLog import report_failure

logger = logging.getLogger(__name__)


class PublicSchedule:
    def get_events(self):
        try:
            response = requests.request(
                self.method, self.url, headers=self.headers, json=self.payload, timeout=(3, 6)
            )
            response.raise_for_status()
            return self.parse(response.text)
        except (requests.RequestException, ValueError, TypeError, KeyError, AttributeError) as error:
            report_failure(error)
            return []

    headers = None
    method = "GET"
    payload = None

    def parse(self, text):
        events = []
        for row in self.rows(text):
            try:
                start, end, label, rink = self.fields(row)
                if start.tzinfo or end.tzinfo or label not in self.sessions or end <= start:
                    continue
                kind, price, notes = self.sessions[label]
                arena = Arena(self.name, self.address, rink)
                events.append(Event(kind, arena, start, end, Cost(price), notes))
            except (ValueError, TypeError, KeyError, AttributeError, IndexError):
                logger.warning("Skipping malformed %s session", self.name)
        return events


class FinnlyPublicSchedule(PublicSchedule):
    label_field = "AccountName"

    def rows(self, text):
        # Decode only the embedded schedule, without executing provider scripts.
        marker = re.search(r"\b_onlineScheduleList\s*=\s*(?=\[)", text)
        if not marker:
            raise ValueError("Missing Finnly schedule")
        return json.JSONDecoder().raw_decode(text, marker.end())[0]

    def fields(self, row):
        return (datetime.fromisoformat(row["EventStartTime"]),
                datetime.fromisoformat(row["EventEndTime"]),
                row[self.label_field].strip(), row.get("FacilityName") or "")


class Minneapolis(FinnlyPublicSchedule):
    name = "Parade Ice Garden"
    address = Address("600 Kenwood Parkway", "Minneapolis", "MN", "55403")
    url = "https://parade.finnlyconnect.com/schedule/145"
    sessions = {
        "MPRB Open Skating": (EventType.OPEN_SKATE, 5, "Seniors $3. Under 5 free. Rentals $3."),
    }


class Woodbury(FinnlyPublicSchedule):
    name = "Fairview Sports Center"
    address = Address("4125 Radio Drive", "Woodbury", "MN", "55129")
    url = "https://sportscenter.finnlyconnect.com/schedule/1039"
    sessions = {
        "Paid Open Skate": (EventType.OPEN_SKATE, 9, ""),
        "Paid Open Stick & Puck": (EventType.STICK_AND_PUCK, 9, "Full equipment required."),
    }


class Hastings(PublicSchedule):
    name = "Hastings Civic Arena"
    address = Address("2801 Red Wing Blvd", "Hastings", "MN", "55033")
    url = ("https://anc.apm.activecommunities.com/hastingsmn/rest/"
           "onlinecalendar/multicenter/events?locale=en-US")
    method = "POST"
    sessions = {
        42: (EventType.OPEN_SKATE, 6, "Skate rentals $4."),
        43: (EventType.STICK_AND_PUCK, 8, "Helmets required. Under 18 requires full gear "
             "and a parent or guardian in the building."),
    }
    payload = {
        "calendar_id": 3, "center_ids": [3], "display_all": 0,
        "event_type_ids": list(sessions), "facility_ids": [],
        "search_start_time": "", "search_end_time": "",
        "activity_category_ids": [], "activity_sub_category_ids": [],
        "activity_ids": [], "activity_min_age": None, "activity_max_age": None,
    }

    def rows(self, text):
        for center in json.loads(text)["body"]["center_events"]:
            if center["center_id"] == 3:
                yield from center["events"]

    def fields(self, row):
        facilities = row.get("facilities") or []
        return (datetime.fromisoformat(row["start_time"]),
                datetime.fromisoformat(row["end_time"]),
                row["reservation_event_type_id"],
                facilities[0]["facility_name"] if facilities else "")


class Chaska(FinnlyPublicSchedule):
    name = "Chaska Community Center"
    address = Address("1661 Park Ridge Drive", "Chaska", "MN", "55318")
    url = "https://cityofchaska.finnlyconnect.com/schedule/1020"
    label_field = "EventTypeName"
    sessions = {
        "Open Skate": (EventType.OPEN_SKATE, 7, "Chaska/Carver residents $5. Under 12 must "
                       "be accompanied by someone 16 or older."),
        "Developmental Youth Hockey": (EventType.STICK_AND_PUCK, 15, "Under 18. Helmets required. "
                                       "Chaska/Carver residents $13."),
    }

    def rows(self, text):
        return (row for row in super().rows(text) if not row.get("Closed"))


class TRIA(FinnlyPublicSchedule):
    name = "TRIA Rink"
    address = Address("400 Wabasha St N", "St. Paul", "MN", "55102")
    url = "https://tria.finnlyconnect.com/schedule/405"
    label_field = "EventTypeName"
    sessions = {
        "Open Skate": (EventType.OPEN_SKATE, 7, "Plus tax. Fifth floor of Treasure Island Center. "
                       "No sticks or pucks."),
    }

    def rows(self, text):
        return (row for row in super().rows(text) if not row.get("Closed"))
