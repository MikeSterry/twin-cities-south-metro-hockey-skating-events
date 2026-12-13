"""Indoor public sessions from the Northfield, Victoria and St. Louis Park calendars."""
import calendar
import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup
from ics import Calendar

from enums.Event_Type import EventType
from location_handlers.PublicSchedules import FinnlyPublicSchedule, PublicSchedule
from models.Address import Address
from models.Arena import Arena
from models.Cost import Cost
from models.Event import Event

CENTRAL = ZoneInfo("America/Chicago")


class Northfield(PublicSchedule):
    name = "Ryt-Way Arena"
    address = Address("1900 Cannon Road", "Northfield", "MN", "55057")
    url = "https://www.northfieldmn.gov/common/modules/iCalendar/iCalendar.aspx?catID=39&feed=calendar"
    headers = {"User-Agent": "TwinCitiesHockeyEvents/1.0 (+https://hockey.mikesterry.com)"}
    sessions = {"Open Skate": (EventType.OPEN_SKATE, 5, "All ages. Skate rental $5.")}

    def rows(self, text):
        return (event for event in Calendar(text).events
                if event.status != "CANCELLED" and not event.all_day
                and "Ryt-Way Arena" in (event.location or ""))

    def fields(self, row):
        def local(value):
            return value.datetime.astimezone(CENTRAL).replace(tzinfo=None)
        return local(row.begin), local(row.end), row.name, ""


class Victoria(FinnlyPublicSchedule):
    name = "Victoria Recreation Center"
    address = Address("8475 Kochia Lane", "Victoria", "MN", "55386")
    url = "https://vrc.finnlyconnect.com/schedule/54"
    label_field = "EventTypeName"
    sessions = {
        "Open Skate": (EventType.OPEN_SKATE, 10, "Residents $8. Included with membership. No rentals."),
        "Developmental Hockey": (EventType.STICK_AND_PUCK, 10,
                                 "Residents $8. Not included in membership. Helmet with face mask required."),
    }

    def rows(self, text):
        return (row for row in super().rows(text) if not row.get("Closed"))


def skating_hours(hours):
    hours = hours.lower().replace(".", "").replace("noon", "12 pm")
    start, end = re.split(r"\s*[-–]\s*", hours.strip())

    def at(value):
        clock = value.replace(" ", "")
        return datetime.strptime(clock, "%I:%M%p" if ":" in clock else "%I%p").time()

    if not start.endswith(("am", "pm")):
        start += end[-2:]
    return at(start), at(end)


def exceptions(text):
    """Handle lists like Dec. 25 and 30, Jan. 1, without guessing unknown dates."""
    month = None
    closed = set()
    for part in re.split(r"\s*(?:,|\band\b)\s*", text.replace(".", "")):
        if not part:
            continue
        fields = part.split()
        if len(fields) == 2:
            month = datetime.strptime(fields[0][:3], "%b").month
        if not month or len(fields) > 2:
            raise ValueError("Missing month or unsupported closure")
        day = datetime(2000, month, int(fields[-1]))
        closed.add((day.month, day.day))
    return closed


class StLouisPark(PublicSchedule):
    name = "St. Louis Park Rec Center"
    address = Address("3700 Monterey Drive", "St. Louis Park", "MN", "55416")
    url = ("https://www.stlouisparkmn.gov/Government/Departments-Divisions/"
           "Parks-Recreation/Public-Ice-Skating-Hockey")

    def parse(self, text, today=None):
        today = today or datetime.now(CENTRAL).date()
        soup = BeautifulSoup(text, "html.parser")
        intro = soup.find(string=re.compile("Indoor public skating is available", re.I))
        if not intro:
            raise ValueError("Missing indoor skating section")
        heading = intro.find_next("h4")
        season = " ".join(heading.get_text().split())
        end = datetime.strptime(re.split("[-–]", season)[-1].strip(), "%B %d, %Y").date()
        if not season.lower().startswith("now"):
            raise ValueError("Check new skating season dates")
        table = heading.find_next_sibling("table")
        rows = table.select("tbody tr")
        if not rows:
            raise ValueError("Missing indoor schedule")
        events = []
        for row in rows:
            days, hours = [" ".join(td.stripped_strings) for td in row.select("td")]
            weekdays = {list(calendar.day_name).index(day.strip()) for day in days.split(",")}
            times, _, details = hours.partition("(")
            closed = set()
            if details:
                match = re.fullmatch(r"no skating (.+)\)", details.strip(), re.I)
                if not match:
                    raise ValueError("Unexpected skating exception")
                closed = exceptions(match[1])
            start, finish = skating_hours(times)
            if finish <= start:
                raise ValueError("Invalid indoor skating time")
            # Include one extra date for hourly cache entries spanning midnight.
            for offset in range(8):
                day = today + timedelta(days=offset)
                if day > end or day.weekday() not in weekdays or (day.month, day.day) in closed:
                    continue
                events.append(Event(EventType.OPEN_SKATE, Arena(self.name, self.address),
                                    datetime.combine(day, start), datetime.combine(day, finish),
                                    Cost(5), "Indoor public skating. Youth and seniors $4. Rentals $3."))
        return events
