from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from enums.Event_Type import EventType
from location_handlers.PublicSchedules import PublicSchedule
from models.Address import Address


class PriorLake(PublicSchedule):
    name = "Dakotah Ice Center"
    address = Address("2100 Trail of Dreams", "Prior Lake", "MN", "55372")
    url = "https://www.dakotahsport.com/explore/ice-center/open-skate-adult-hockey/"
    sessions = {
        "open skate": (EventType.OPEN_SKATE, 5, "Members free. Guest rate ages 4+. Guest rentals $3."),
    }

    def rows(self, text):
        return BeautifulSoup(text, "html.parser").select(".schedule_item .data-row")

    def fields(self, row):
        label = row.select_one("span").get_text(strip=True).casefold()
        day, times = row.strong.get_text(strip=True).split("|")
        start, end = times.lower().replace("–", "-").split("-")
        today = datetime.now(ZoneInfo("America/Chicago")).date()
        # The upcoming list omits years and can span December and January.
        year = today.year
        if today.month == 12 and day.strip().startswith("January"):
            year += 1
        elif today.month == 1 and day.strip().startswith("December"):
            year -= 1
        date = datetime.strptime(f"{day.strip()} {year}", "%B %d %Y").date()
        begin, finish = [
            datetime.combine(date, datetime.strptime(t.strip(), "%I:%M %p").time())
            for t in (start, end)
        ]
        if finish < begin:
            finish += timedelta(days=1)
        return begin, finish, label, ""
