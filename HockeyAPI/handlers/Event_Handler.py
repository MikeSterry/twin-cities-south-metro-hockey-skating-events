from time import perf_counter
from utils.ScheduleCache import ScheduleCache
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from models.Event import Event
from location_handlers.CityIcePDF import NewHope, Roseville
from location_handlers.AppleValley import AppleValley
from location_handlers.Bloomington import Bloomington
from location_handlers.Burnsville import Burnsville
from location_handlers.CottageGrove import CottageGrove
from location_handlers.Eagan import Eagan
from location_handlers.Edina import Edina
from location_handlers.Farmington import Farmington
from location_handlers.GoogleSchedules import EdenPrairie, EdenPrairieKids, Mariucci
from location_handlers.NorthwestSchedules import BrooklynPark, MapleGrove, MapleGroveYouth, Minnetonka
from location_handlers.InverGroveHeights import InverGroveHeights
from location_handlers.Lakeville import Lakeville
from location_handlers.MetroSchedules import Northfield, StLouisPark, Victoria
from location_handlers.Plymouth import Plymouth
from location_handlers.PriorLake import PriorLake
from location_handlers.PublicSchedules import Chaska, Hastings, Minneapolis, TRIA, Woodbury
from location_handlers.RamseyCounty import RamseyCounty
from location_handlers.Richfield import Richfield
from location_handlers.Rosemount import Rosemount
from location_handlers.Shakopee import Skakopee
from location_handlers.SouthStPaul import SouthStPaul
from location_handlers.WestStPaul import WestStPaul

class EventHandler:
    """
    Handles event processing including filtering, sorting, and removing duplicates.
    """

    def __init__(self, cache=None):
        self.cache = cache if cache is not None else ScheduleCache()
        self.apple_valley_handler = AppleValley()
        self.bloomington_handler = Bloomington()
        self.burnsville_handler = Burnsville()
        self.eagan_handler = Eagan()
        self.edina_handler = Edina()
        self.farmington_handler = Farmington()
        self.inver_grove_heights_handler = InverGroveHeights()
        self.lakeville_handler = Lakeville()
        self.public_schedules = (PriorLake(), Minneapolis(), Woodbury(), Hastings(),
                                 Chaska(), WestStPaul(), CottageGrove(), TRIA(), RamseyCounty(),
                                 Northfield(), StLouisPark(), Victoria(),
                                 EdenPrairie(), EdenPrairieKids(), Mariucci(),
                                 BrooklynPark(), MapleGrove(), MapleGroveYouth(), Minnetonka(),
                                 NewHope(), Roseville(), Plymouth())
        self.richfield_handler = Richfield()
        self.rosemount_handler = Rosemount()
        self.shakopee_handler = Skakopee()
        self.south_st_paul_handler = SouthStPaul()

    def get_events(self) -> list[Event]:
        started = perf_counter()
        events = self.get_location_events()
        print(f"Total retrieval time: {perf_counter() - started:.3f}s", flush=True)
        print(f'Total events fetched: {len(events)}')
        filtered_events = self.filter_events_next_seven_days(events)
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
        sources = [
            ("Apple Valley", self.apple_valley_handler),
            ("Bloomington", self.bloomington_handler),
            ("Burnsville", self.burnsville_handler),
            ("Eagan", self.eagan_handler),
            ("Edina", self.edina_handler),
            ("Farmington", self.farmington_handler),
            ("Inver Grove Heights", self.inver_grove_heights_handler),
            ("Lakeville", self.lakeville_handler),
            ("Richfield", self.richfield_handler),
            ("Rosemount", self.rosemount_handler),
            ("Shakopee", self.shakopee_handler),
            ("South St. Paul", self.south_st_paul_handler),
        ]
        for source in self.public_schedules:
            key = getattr(source, "source_key", None) or source.address.city
            sources.append((key, source))
        return self.cache.load(sources)

    def filter_events_next_seven_days(self, events: list[Event]) -> list[Event]:
        # Schedule providers use naive Minnesota wall times, even on UTC hosts.
        now = datetime.now(ZoneInfo("America/Chicago")).replace(tzinfo=None)
        end = now.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=7)
        return [event for event in events if now <= event.start_time < end]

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