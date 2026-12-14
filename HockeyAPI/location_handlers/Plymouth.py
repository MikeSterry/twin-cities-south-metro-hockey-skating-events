"""Plymouth publishes starts in a monthly grid and end times on detail pages."""
import json
import logging
import re
from datetime import datetime, timedelta
from time import monotonic
from urllib.parse import urljoin
from zoneinfo import ZoneInfo

import requests
from bs4 import BeautifulSoup

from enums.Event_Type import EventType
from models.Address import Address
from models.Arena import Arena
from models.Cost import Cost
from models.Event import Event
from utils.FetchLog import report_failure

logger = logging.getLogger(__name__)
CENTRAL = ZoneInfo("America/Chicago")
HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-Dest": "document",
    "Accept-Language": "en-US,en;q=0.9",
    "Sec-Fetch-Mode": "navigate",
    "User-Agent": ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
                   "(KHTML, like Gecko) Version/27.2 Safari/605.1.15"),
    "Priority": "u=0, i",
}


def local_time(value):
    dt = datetime.fromisoformat(value)
    return dt.astimezone(CENTRAL).replace(tzinfo=None) if dt.tzinfo else dt


class Plymouth:
    url = "https://www.plymouthmn.gov/departments/parks-recreation/ice-center/open-skate-open-hockey"
    address = Address("3650 Plymouth Blvd", "Plymouth", "MN", "55447")

    @staticmethod
    def download(url):
        response = requests.get(url, headers=HEADERS, timeout=(2, 4))
        response.raise_for_status()
        return response.content

    def listings(self, html, month):
        soup = BeautifulSoup(html, "html.parser")
        title = soup.select_one("table.calendar_grid .current_month_title")
        if not title or title.get_text(strip=True) != month.strftime("%B %Y"):
            raise ValueError("Missing or stale Plymouth calendar")
        for link in soup.select("table.calendar_grid a.calendar_eventlink"):
            if link.get_text(strip=True).casefold() != "open skate":
                continue
            day = link.find_parent("td")["aria-label"].split(", ", 2)[-1]
            time = link.parent.select_one(".calendar_eventtime").get_text(strip=True)
            start = datetime.strptime(day + " " + time.replace(".", ""), "%B %d, %Y %I:%M %p")
            path = link.get("href", "")
            detail = urljoin(self.url, path) if re.fullmatch(r"/Home/Components/Calendar/Event/\d+/\d+", path) else None
            yield start, detail

    @staticmethod
    def end_time(html, start):
        # A denial page can also return HTTP 200. Require the matching event.
        for script in BeautifulSoup(html, "html.parser").select('script[type="application/ld+json"]'):
            data = json.loads(script.get_text())
            if not isinstance(data, dict) or data.get("@type") != "Event" or data.get("name") != "Open Skate":
                continue
            status = str(data.get("eventStatus", "")).split("/")[-1]
            if status in {"EventCancelled", "EventPostponed"}:
                return None
            if local_time(data["startDate"]) != start:
                return None  # Do not publish a stale grid entry after a move.
            end = local_time(data["endDate"])
            if start < end < start + timedelta(days=1):
                return end
        raise ValueError("No usable Plymouth event details")

    def get_events(self, now=None):
        now = now or datetime.now(CENTRAL).replace(tzinfo=None)
        # Include one extra day for the hourly cache across midnight.
        last = now + timedelta(days=7)
        rows = dict(self.listings(self.download(self.url), now))
        if last.month != now.month:
            url = f"{self.url}/-curm-{last.month}/-cury-{last.year}"
            try:
                rows.update(self.listings(self.download(url), last))
            except (requests.RequestException, ValueError, KeyError, AttributeError) as error:
                # Keep current-month sessions while the cache retries next month.
                report_failure(error)

        events = []
        estimated = 0
        deadline = monotonic() + 6
        for start, url in sorted(rows.items()):
            if start < now or start.date() > last.date():
                continue
            notes = "Skate rental $5. Trainer $2."
            if url and monotonic() < deadline:
                try:
                    end = self.end_time(self.download(url), start)
                    if end is None:
                        continue
                except (requests.RequestException, ValueError, TypeError, KeyError, AttributeError):
                    deadline = 0
                    end = None
            else:
                end = None
            if end is None:
                end = start + timedelta(minutes=90)
                notes = "Estimated end time (90 minutes). " + notes
                estimated += 1
            events.append(Event(EventType.OPEN_SKATE, Arena("Plymouth Ice Center", self.address),
                                start, end, Cost(5), notes))
        if estimated:
            logger.warning("Plymouth: estimated end times for %d of %d sessions", estimated, len(events))
        return events
