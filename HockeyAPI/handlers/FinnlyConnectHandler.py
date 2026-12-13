from utils.FetchLog import report_failure
from datetime import datetime
from models.Arena import Arena
from enums.Event_Type import EventType
from models.Cost import Cost
from models.Event import Event
import json
import logging

logger = logging.getLogger(__name__)

from utils.Web_Utils import get_query_selector, fetch_body


class FinnlyConnectHandler:

    def __init__(self, arena: Arena, open_skate_cost: Cost, developmental_hockey_cost: Cost,
                 url: str, open_skate_event_name: str="Open Skating",
                 developmental_hockey_event_name: str="Developmental Ice", *, event_types=None):
        self.arena = arena
        self.open_skate_cost = open_skate_cost
        self.developmental_hockey_cost = developmental_hockey_cost
        self.url = url
        self.event_types = event_types
        self.open_skate_event_name = open_skate_event_name
        self.developmental_hockey_event_name = developmental_hockey_event_name

    """
    Fetches public skate and developmental hockey events from website.
    Returns:
        list[Event]: A list of Event objects representing the fetched events.
    """
    def get_events(self) -> list[Event]:
        events = []

        try:
            online_schedule_json = self.get_json_objects_from_site()

            for row in online_schedule_json:
                if row.get("Closed"):
                    continue
                if self.event_types is not None:
                    # Some cities publish the program under a generic account.
                    name = (row["EventTypeName"] or "").strip()
                    event_type = self.event_types.get(name)
                    if event_type is None:
                        continue
                else:
                    name = (row["AccountName"] or "").strip()
                    if self.developmental_hockey_event_name in name:
                        event_type = EventType.STICK_AND_PUCK
                    elif self.open_skate_event_name in name:
                        event_type = EventType.OPEN_SKATE
                    else:
                        continue

                cost = (self.open_skate_cost if event_type == EventType.OPEN_SKATE
                        else self.developmental_hockey_cost)
                facility = row["FacilityName"]
                arena = Arena(self.arena.name, self.arena.address, facility)
                notes = f"{name} - {facility}"
                if cost.notes:
                    notes += f". {cost.notes}"
                events.append(Event(event_type, arena,
                                    datetime.fromisoformat(row["EventStartTime"]),
                                    datetime.fromisoformat(row["EventEndTime"]),
                                    cost, notes))

            if online_schedule_json and not events:
                logger.warning("%s: no eligible events recognized in %d FinnlyConnect rows",
                               self.arena.get_city_name(), len(online_schedule_json))
        except Exception as e:
            report_failure(e)

        return events

    def get_json_objects_from_site(self) -> list:
        """An empty list is valid. Missing schedule data should trigger a retry."""
        for script in get_query_selector(fetch_body(self.url), "script"):
            content = str(script.string)
            if "eventTypeResourceList" not in content:
                continue
            for line in content.splitlines():
                if "_onlineScheduleList = " in line:
                    rows = json.loads(line.partition("_onlineScheduleList = ")[2].strip().rstrip(";"))
                    if isinstance(rows, list):
                        return rows
        raise ValueError("Missing FinnlyConnect schedule list")
