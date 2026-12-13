"""Generate upcoming public skates from the city's weekly timetable."""
import calendar
import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from enums.Event_Type import EventType
from location_handlers.PublicSchedules import PublicSchedule
from models.Address import Address
from models.Arena import Arena
from models.Cost import Cost
from models.Event import Event


def parse_closures(heading):
    # The city lists month/day pairs across New Year, without years.
    closures = set()
    for line in heading.stripped_strings:
        month, dates = line.split(maxsplit=1)
        month_number = list(calendar.month_name).index(month)
        for day in re.split(r"(?:,|&|\band\b|\s)+", dates):
            date = datetime(2000, month_number, int(day))
            closures.add((date.month, date.day))
    if not closures:
        raise ValueError("Missing West St. Paul cancellation dates")
    return closures


def parse_time(value):
    value = value.strip().replace(" ", "")
    return datetime.strptime(value, "%I:%M%p" if ":" in value else "%I%p").time()


class WestStPaul(PublicSchedule):
    headers = {
        "User-Agent": "TwinCitiesHockeyEvents/1.0 (+https://hockey.mikesterry.com)",
        "Accept": "text/html",
    }
    name = "West St. Paul Ice Arena"
    address = Address("60 Emerson Ave W", "West St. Paul", "MN", "55118")
    url = "https://wspmn.gov/752/Ice-Arena"

    def parse(self, text, today=None):
        soup = BeautifulSoup(text, "html.parser")
        notice = soup.find(string=re.compile(r"No Public Skating", re.I))
        heading = soup.find("h3", string=re.compile(r"^\s*Public Skating\s*$", re.I))
        if not notice or not heading:
            raise ValueError("Missing West St. Paul timetable or cancellation notice")
        closures = parse_closures(notice.find_next("h3"))
        schedule = heading.find_next_sibling("p")
        days, hours = schedule.stripped_strings
        weekdays = {list(calendar.day_name).index(day.removesuffix("s"))
                    for day in re.split(r"(?:,|&|\band\b|\s)+", days)}
        start, end = map(parse_time, re.split(r"[-–]", hours))
        price = re.search(r"\$([\d.]+)", schedule.find_next_sibling("p").get_text())
        if not price or end <= start:
            raise ValueError("Invalid West St. Paul price or hours")

        today = today or datetime.now(ZoneInfo("America/Chicago")).date()
        events = []
        # Include both calendar boundaries of the API's 48-hour window.
        for offset in range(3):
            day = today + timedelta(days=offset)
            if day.weekday() in weekdays and (day.month, day.day) not in closures:
                events.append(Event(
                    EventType.OPEN_SKATE, Arena(self.name, self.address),
                    datetime.combine(day, start), datetime.combine(day, end),
                    Cost(float(price.group(1))), "No skate rentals. No sticks or pucks.",
                ))
        return events
