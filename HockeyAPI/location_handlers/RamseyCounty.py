"""All-ages open skating from the county's public schedule panels."""
import json
import re
from datetime import datetime

from bs4 import BeautifulSoup

from enums.Event_Type import EventType
from location_handlers.PublicSchedules import PublicSchedule
from models.Address import Address
from models.Arena import Arena
from models.Cost import Cost
from models.Event import Event
from utils.FetchLog import report_failure


ARENAS = {
    "Aldrich Arena (all skaters)": Arena(
        "Aldrich Arena", Address("1850 White Bear Ave", "Maplewood", "MN", "55109")),
    "Harding Arena": Arena(
        "Harding Arena", Address("1496 6th St E", "St. Paul", "MN", "55106")),
    "Highland Arena": Arena(
        "Charles M. Schulz-Highland Arena", Address("800 Snelling Ave S", "St. Paul", "MN", "55116")),
    "TCO Sports Garden": Arena(
        "TCO Sports Garden", Address("1490 County Road E East", "Vadnais Heights", "MN", "55110")),
    "West Side Arena": Arena(
        "Ken Yackel-West Side Arena", Address("44 Isabel St E", "St. Paul", "MN", "55107")),
}


def parse_slot(text):
    # The county uses both commas and colons after the year.
    clean = " ".join(text.replace(".", "").replace("–", "-").split())
    day, times = re.split(r"(?<=\d{4})[,:]\s*", clean, maxsplit=1)
    day = day.split(",", 1)[-1].strip()
    try:
        when = datetime.strptime(day, "%b %d, %Y").date()
    except ValueError:
        when = datetime.strptime(day, "%B %d, %Y").date()

    def at(value):
        clock = value.strip().replace(" ", "")
        fmt = "%I:%M%p" if ":" in clock else "%I%p"
        return datetime.combine(when, datetime.strptime(clock, fmt).time())

    start, end = map(at, times.split("-"))
    if end <= start:
        raise ValueError("Invalid skating interval")
    return start, end


class RamseyCounty(PublicSchedule):
    url = ("https://www.ramseycountymn.gov/residents/parks-recreation/"
           "ice-arenas-fieldhouse/skating-programs/open-skate")
    source_key = "Ramsey County"

    def parse(self, text):
        script = BeautifulSoup(text, "html.parser").select_one("script#__NEXT_DATA__")
        if not script:
            raise ValueError("Missing county schedule data")
        sections = json.loads(script.string)["props"]["pageProps"]["nodeResource"]["content"]
        events = []
        for section in sections:
            for panel in section.get("textItems") or []:
                arena = ARENAS.get(panel.get("title"))
                if not arena:
                    continue  # Exclude senior-only sessions and unrelated panels.
                body = BeautifulSoup(panel["body"]["processed"], "html.parser")
                heading = body.find("h4", string=re.compile(r"^\s*Schedule\s*$", re.I))
                schedule = heading and heading.find_next_sibling("ul")
                if not schedule:
                    report_failure(ValueError("Missing arena schedule"))
                    continue
                for item in schedule.select("li"):
                    try:
                        start, end = parse_slot(item.get_text(" ", strip=True))
                    except ValueError as error:
                        report_failure(error)
                        continue
                    events.append(Event(EventType.OPEN_SKATE, arena, start, end, Cost(0),
                                        "Free all-ages skating. No sticks or pucks."))
        if not events:
            raise ValueError("No recognizable county open skating sessions")
        return events
