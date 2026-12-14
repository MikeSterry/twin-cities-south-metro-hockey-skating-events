"""City-linked PDF schedules. Read published dates rather than weekly defaults."""
import calendar
import re
from datetime import datetime
from io import BytesIO
from urllib.parse import urljoin, urlsplit

import pdfplumber
import requests
from bs4 import BeautifulSoup

from enums.Event_Type import EventType
from models.Address import Address
from models.Arena import Arena
from models.Cost import Cost
from models.Event import Event


class CityIcePDF:
    headers = {"User-Agent": "HockeyEvents/1.0 (https://hockey.mikesterry.com)"}

    def links(self, html):
        urls = []
        for a in BeautifulSoup(html, "html.parser").select("a[href]"):
            title = " ".join(a.stripped_strings)
            if not re.search(self.link_label, title, re.I):
                continue
            url = urljoin(self.url, a["href"])
            target = urlsplit(url)
            if target.scheme == "https" and target.netloc == urlsplit(self.url).netloc:
                urls.append(url)
        if not urls:
            raise ValueError("Missing city skating schedule")
        return list(dict.fromkeys(urls))

    def download(self, url):
        response = requests.get(url, headers=self.headers, timeout=(3, 7))
        response.raise_for_status()
        return response.content

    def get_events(self):
        events = []
        for url in self.links(self.download(self.url)):
            with pdfplumber.open(BytesIO(self.download(url))) as pdf:
                for page in pdf.pages:
                    events.extend(self.parse_page(page))
        return events


class NewHope(CityIcePDF):
    url = "https://www.newhopemn.gov/city_hall/parks_and_recreation/ice_arena/"
    link_label = r"\bOpen Skating Schedule\b"
    address = Address("4949 Louisiana Ave N", "New Hope", "MN", "55428")
    row = re.compile(
        r"(\d+/\d+/\d{2,4})\s+(\w+)\s+((?:North|South) Rink)\s+"
        r"\$(\d+(?:\.\d+)?) per person\s+(\d+:\d+ [AP]M)\s+(\d+:\d+ [AP]M)", re.I
    )

    def parse_page(self, page):
        text = page.extract_text()
        if "Open Skating Schedule" not in text:
            raise ValueError("Unexpected New Hope document")
        events = []
        for date, day, rink, fee, start, end in self.row.findall(text):
            fmt = "%m/%d/%Y" if len(date.split("/")[-1]) == 4 else "%m/%d/%y"
            when = datetime.strptime(date, fmt)
            if when.strftime("%A").lower() != day.lower():
                continue  # The fall 2026 PDF prints 10/23/16 for a Friday.
            begin, finish = (datetime.combine(when.date(), datetime.strptime(t, "%I:%M %p").time())
                             for t in (start, end))
            if finish > begin:
                events.append(Event(EventType.OPEN_SKATE, Arena("New Hope Ice Arena", self.address, rink),
                                    begin, finish, Cost(float(fee)), f"{rink}. Rentals $4."))
        if not events:
            raise ValueError("No recognizable New Hope dates")
        return events


class Roseville(CityIcePDF):
    url = "https://www.cityofroseville.com/536/Public-Skating-Schedules"
    link_label = r"Indoor Arena\s*[-–]\s*Public Skating Schedule"
    address = Address("2661 Civic Center Drive", "Roseville", "MN", "55113")
    session = re.compile(r"^publicskating\n(?:o\n)?(\d+:\d+[ap]m)[-–](\d+:\d+[ap]m)$", re.M)

    @staticmethod
    def cells(page):
        # Vertical rules are thin filled rectangles. Isolate the seven day
        # columns before extracting text so adjacent sessions cannot mix.
        rows = {}
        for rect in page.rects:
            if rect["width"] < 2 and rect["height"] > 60:
                rows.setdefault(round(rect["top"]), {})[round(rect["x0"])] = round(rect["bottom"])
        for top, edges in sorted(rows.items()):
            xs = sorted(edges)
            if len(xs) != 8:
                continue
            for col, (left, right) in enumerate(zip(xs, xs[1:])):
                cell = page.crop((left + 1, top + 1, right - 1, edges[left] - 1))
                yield col, cell.extract_text(y_tolerance=1)

    def parse_page(self, page):
        header = page.crop((0, 0, page.width, 110)).extract_text().upper()
        if "INDOOR ARENA" not in header:
            raise ValueError("Expected Roseville indoor calendar")
        month = datetime.strptime(header.splitlines()[0].strip(), "%B %Y")
        return self.parse_cells(month, self.cells(page))

    def parse_cells(self, month, cells):
        events = []
        seen = set()
        for col, text in cells:
            text = text.lower().replace(" ", "").lstrip("o")
            day = text.partition("\n")[0]
            if not day.isdigit():
                continue  # rate legend or adjacent month
            date = month.replace(day=int(day))
            if (date.weekday() + 1) % 7 != col:
                raise ValueError("Roseville calendar day mismatch")
            seen.add(date.day)
            for start, end in self.session.findall(text):
                begin, finish = (datetime.combine(date.date(), datetime.strptime(t, "%I:%M%p").time())
                                 for t in (start, end))
                if finish <= begin:
                    raise ValueError("Invalid Roseville time range")
                events.append(Event(EventType.OPEN_SKATE, Arena("Roseville Ice Arena", self.address),
                                    begin, finish, Cost(8), "Indoor arena. Rentals $5."))
        if len(seen) != calendar.monthrange(month.year, month.month)[1]:
            raise ValueError("Incomplete Roseville calendar grid")
        return events
