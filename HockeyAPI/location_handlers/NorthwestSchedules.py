"""Maple Grove and Minnetonka public Google calendars and Brooklyn Park's FinnlyConnect schedule."""
from datetime import datetime, timedelta

import recurring_ical_events
from icalendar import Calendar

from enums.Event_Type import EventType
from location_handlers.GoogleSchedules import CENTRAL, calendar_url
from location_handlers.PublicSchedules import FinnlyPublicSchedule, PublicSchedule
from models.Address import Address
from models.Arena import Arena
from models.Cost import Cost
from models.Event import Event


class BrooklynPark(FinnlyPublicSchedule):
    name = "Brooklyn Park Community Activity Center"
    address = Address("5600 85th Ave N", "Brooklyn Park", "MN", "55443")
    url = "https://bpcac.finnlyconnect.com/schedule/591"
    sessions = {
        "Open Skate": (EventType.OPEN_SKATE, 4,
                       "Ages 18 and under or 55+ $3. Ages 4 and under free with paying adult. "
                       "Family $11. Skates and trainers free."),
    }

    def rows(self, text):
        # The provider groups open skate and closures under the same event type.
        return (row for row in super().rows(text)
                if not row.get("Closed") and (row.get("AccountName") or "").strip() in self.sessions)


class RecurringSkateSchedule(PublicSchedule):
    def session_notes(self, item):
        return self.notes

    def parse(self, text, now=None):
        # Expand local recurrences with exceptions. Include tomorrow's new
        # seventh day for cached results that straddle midnight.
        first = (now or datetime.now(CENTRAL)).replace(hour=0, minute=0, second=0, microsecond=0)
        calendar = Calendar.from_ical(text)
        events = []
        for item in recurring_ical_events.of(calendar).between(first, first + timedelta(days=8)):
            if item.get("STATUS") != "CONFIRMED" or str(item.get("SUMMARY", "")).strip() not in self.labels:
                continue
            start, end = item.start, item.end
            if not all(isinstance(t, datetime) and t.tzinfo for t in (start, end)):
                continue
            start, end = (t.astimezone(CENTRAL).replace(tzinfo=None) for t in (start, end))
            if end > start:
                notes = self.session_notes(item)
                events.append(Event(self.kind, Arena(self.name, self.address), start, end,
                                    Cost(self.price(start)), notes))
        return events


class MapleGrove(RecurringSkateSchedule):
    name = "Maple Grove Community Center"
    address = Address("12951 Weaver Lake Road", "Maple Grove", "MN", "55369")
    url = calendar_url("9b8a801985b58adc2d74b2b6fa721ee8459a0967e842fd0dd31f2b32860f3f78")
    labels = {"Open Skate"}
    kind = EventType.OPEN_SKATE
    notes = "Friday–Sunday and non-school days $6.50. Rentals $4.50."

    def price(self, start):
        return 6.50 if start.weekday() >= 4 else 4.50


class MapleGroveYouth(MapleGrove):
    source_key = "Maple Grove Youth"
    url = calendar_url("7b177e877c60148d61cba269b9c888221f0c69e7e1814589563c133abe9607fe")
    labels = {"Youth Stick and Puck", "Youth Stick and Puuck"}
    kind = EventType.STICK_AND_PUCK
    notes = "Ages 17 and under. Full gear required. Pucks provided. Parents of small children may join free with a helmet."

    def price(self, start):
        return 8.50


class Minnetonka(RecurringSkateSchedule):
    name = "Minnetonka Ice Arena"
    address = Address("3401 Williston Road", "Minnetonka", "MN", "55345")
    url = calendar_url("cf8d581033f3db107744d522f395bcaa5d6233567ef0d89ceaeef25c9c3c5ba7")
    labels = {"Public Skating", "Public Skating *LAST DAYTIME PUBLIC SKATING OF THE SEASON*"}
    kind = EventType.OPEN_SKATE
    notes = "Ages 60+ $3. Rentals $3. No sticks or pucks."

    def price(self, start):
        return 5

    def session_notes(self, item):
        description = str(item.get("DESCRIPTION", ""))
        for rink in ("Arena A", "Arena B"):
            if rink in description:
                return f"{rink}. {self.notes}"
        return self.notes
