from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from models.Event import Event
from location_handlers.AppleValley import AppleValley
from location_handlers.Bloomington import Bloomington
from location_handlers.Burnsville import Burnsville
from location_handlers.Eagan import Eagan
from location_handlers.Edina import Edina
from location_handlers.Farmington import Farmington
from location_handlers.InverGroveHeights import InverGroveHeights
from location_handlers.Lakeville import Lakeville
from location_handlers.PriorLake import PriorLake
from location_handlers.PublicSchedules import Hastings, Minneapolis, Woodbury
from location_handlers.Richfield import Richfield
from location_handlers.Rosemount import Rosemount
from location_handlers.Shakopee import Skakopee
from location_handlers.SouthStPaul import SouthStPaul

class EventHandler:
    """
    Handles event processing including filtering, sorting, and removing duplicates.
    """

    def __init__(self):
        self.apple_valley_handler = AppleValley()
        self.bloomington_handler = Bloomington()
        self.burnsville_handler = Burnsville()
        self.eagan_handler = Eagan()
        self.edina_handler = Edina()
        self.farmington_handler = Farmington()
        self.inver_grove_heights_handler = InverGroveHeights()
        self.lakeville_handler = Lakeville()
        self.public_schedules = (PriorLake(), Minneapolis(), Woodbury(), Hastings())
        self.richfield_handler = Richfield()
        self.rosemount_handler = Rosemount()
        self.shakopee_handler = Skakopee()
        self.south_st_paul_handler = SouthStPaul()

    def get_events(self) -> list[Event]:
        events = self.get_location_events()
        print(f'Total events fetched: {len(events)}')
        filtered_events = self.filter_events_next_48_hours(events)
        non_duplicate_events = self.remove_duplicates(filtered_events)
        print(f'Total events after filtering: {len(non_duplicate_events)}')
        ordered_events = self.sort_events(non_duplicate_events)

        if ordered_events:
            events_json = []
            for event in ordered_events:
                event_data = {
                    "arena": {
                        "name": event.arena.name,
                        "address": {
                            "street": event.arena.address.street,
                            "city": event.arena.address.city,
                            "state": event.arena.address.state,
                            "zip_code": event.arena.address.zip_code
                        },
                        "notes": event.arena.notes
                    },
                    "event_type": event.event_type.value,
                    "start_time": event.start_time.strftime("%Y-%m-%d %H:%M"),
                    "end_time": event.end_time.strftime("%Y-%m-%d %H:%M"),
                    "notes": event.notes,
                    "cost": {
                        "cost": event.cost.get_cost()
                    }
                }
                events_json.append(event_data)
            return events_json
        else:
            return []

    def get_location_events(self) -> list[Event]:
        events = []
        events.extend(self.apple_valley_handler.get_events())
        events.extend(self.bloomington_handler.get_events())
        events.extend(self.burnsville_handler.get_events())
        events.extend(self.eagan_handler.get_events())
        events.extend(self.edina_handler.get_events())
        events.extend(self.farmington_handler.get_events())
        events.extend(self.inver_grove_heights_handler.get_events())
        events.extend(self.lakeville_handler.get_events())
        events.extend(self.richfield_handler.get_events())
        events.extend(self.rosemount_handler.get_events())
        events.extend(self.shakopee_handler.get_events())
        events.extend(self.south_st_paul_handler.get_events())

        with ThreadPoolExecutor(max_workers=4) as pool:
            schedules = [pool.submit(source.get_events) for source in self.public_schedules]
            for schedule in schedules:
                events.extend(schedule.result())

        return events

    def filter_events_next_48_hours(self, events: list[Event]) -> list[Event]:
        # Schedule providers use naive Minnesota wall times, even on UTC hosts.
        now = datetime.now(ZoneInfo("America/Chicago")).replace(tzinfo=None)
        return self.filter_events_by_date_range(events, now, now + timedelta(hours=48))

    """
    Filter events by date range
    """

    @staticmethod
    def filter_events_by_date_range(events: list[Event], start_date, end_date) -> list[Event]:
        filtered_events = []
        for event in events:
            # print(f'Event start time: {event.start_time}, Filter range: {start_date} - {end_date}')
            if start_date <= event.start_time <= end_date:
                # print(f'{event.start_time} is greater than {start_date} and less than {end_date}')
                filtered_events.append(event)
        return filtered_events

    """
    Sort events by start time
    """

    @staticmethod
    def sort_events(events: list[Event]) -> list[Event]:
        return sorted(events, key=lambda event: event)

    """
    Remove duplicate events
    Args:
        events (list[Event]): List of events to remove duplicates from.
    Returns:
        list[Event]: List of events with duplicates removed.
    """

    @staticmethod
    def remove_duplicates(events: list[Event]) -> list[Event]:
        return list(dict.fromkeys(events))