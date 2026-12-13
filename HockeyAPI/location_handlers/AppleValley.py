from utils.FetchLog import report_failure
from zoneinfo import ZoneInfo

from models.Arena import Arena
from models.Address import Address
from enums.Event_Type import EventType
from models.Cost import Cost
from models.Event import Event
from datetime import datetime, timedelta

class AppleValley:
    """
    Initializes the Apple Valley Sports Arena open skate event handler.
    """
    def __init__(self) -> None:
        address = Address(
            street="14452 Hayes Rd",
            city="Apple Valley",
            state="MN",
            zip_code="55124"
        )
        self.arena = Arena(
            name="Apple Valley Sports Arena",
            address=address
        )

        self.event_type = EventType.OPEN_SKATE

        self.cost = Cost(cost=5.00)

        self.OPEN_SKATE_START_HOUR = 15
        self.OPEN_SKATE_START_MINUTE = 30
        self.OPEN_SKATE_END_HOUR = 18
        self.OPEN_SKATE_END_MINUTE = 0

    """
    Fetches upcoming open skate events at Apple Valley Sports Arena.
    Returns:
        list[Event]: A list of Event objects representing upcoming open skate sessions.
    """
    def get_events(self) -> list[Event]:

        events = []

        try:
            today = datetime.now(ZoneInfo("America/Chicago")).date()
            season_year = today.year - 1 if today.month <= 2 else today.year
            first = datetime(season_year, 10, 19)
            last = datetime(season_year + 1, 2, 22)
            sunday = self.create_next_sunday_datetime(first)
            while sunday <= last and len(events) < 4:
                if sunday.date() >= today:
                    events.append(Event(
                        event_type=self.event_type,
                        arena=self.arena,
                        start_time=self.get_next_sunday_start_time(sunday),
                        end_time=self.get_next_sunday_end_time(sunday),
                        cost=self.cost,
                    ))
                sunday += timedelta(weeks=1)
        except Exception as e:
            report_failure(e)

        return events

    """
    Calculates the start time for the next Sunday open skate session.
    Args:
        from_date (datetime): The date from which to calculate the next Sunday.
    Returns:
        datetime: The start time of the next Sunday open skate session.
    """
    def get_next_sunday_start_time(self, from_date: datetime) -> datetime:
        return from_date.replace(hour=self.OPEN_SKATE_START_HOUR, minute=self.OPEN_SKATE_START_MINUTE, second=0,
                                 microsecond=0)

    """
    Calculates the end time for the next Sunday open skate session.
    Args:
        from_date (datetime): The date from which to calculate the next Sunday.
    Returns:
        datetime: The end time of the next Sunday open skate session.
    """
    def get_next_sunday_end_time(self, from_date: datetime) -> datetime:
        return from_date.replace(hour=self.OPEN_SKATE_END_HOUR, minute=self.OPEN_SKATE_END_MINUTE, second=0,
                                 microsecond=0)

    """
    Creates a datetime object for the next Sunday from the given date.
    Args:
        datetime (datetime): The date from which to calculate the next Sunday.
    Returns:
        datetime: A datetime object representing the next Sunday.
    """
    @staticmethod
    def create_next_sunday_datetime(datetime: datetime) -> datetime:
        return datetime + timedelta((6 - datetime.weekday()) % 7)
