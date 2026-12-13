"""Read Cottage Grove's public sessions from its monthly Sunday-first PDFs."""
import calendar
import re
from datetime import datetime, timedelta
from io import BytesIO
from urllib.parse import urljoin, urlparse
from zoneinfo import ZoneInfo

import pdfplumber
import requests
from bs4 import BeautifulSoup
from pdfminer.pdfparser import PDFSyntaxError

from enums.Event_Type import EventType
from models.Address import Address
from models.Arena import Arena
from models.Cost import Cost
from models.Event import Event
from utils.FetchLog import report_failure


LABEL = re.compile(r"(?:Open Skate|Cosmic Skate|Stick\s*&\s*Puck)\b", re.I)
SLOT = re.compile(
    r"(\d{1,2}:\d{2})([ap])?\s*[-–]\s*(\d{1,2}:\d{2})([ap])"
    r"\s*\(([A-Z &]+)\)", re.I
)
RINKS = {"S": "South", "W": "West", "LR": "Logistics"}


def slot_times(day, start, suffix, end, meridiem):
    def at(clock, half):
        return datetime.combine(day, datetime.strptime(clock + half + "m", "%I:%M%p").time())

    finish = at(end, meridiem)
    begin = at(start, suffix or meridiem)
    # The calendar abbreviates 11:30 AM to 12:30 PM as 11:30-12:30p.
    if not suffix and begin > finish:
        begin -= timedelta(hours=12)
    if not timedelta(0) < finish - begin <= timedelta(hours=4):
        raise ValueError("Unexpected calendar duration")
    return begin, finish


class CottageGrove:
    name = "Cottage Grove Ice Arena"
    address = Address("8020 80th Street South", "Cottage Grove", "MN", "55016")
    url = "https://www.cottagegrovemn.gov/371/Public-Skate-Sessions"

    @staticmethod
    def download(url):
        response = requests.get(url, timeout=(3, 7), headers={
            "User-Agent": "TwinCitiesHockeyEvents/1.0 (+https://hockey.mikesterry.com)"
        })
        response.raise_for_status()
        return response.content

    def links(self, html):
        links = {}
        for anchor in BeautifulSoup(html, "html.parser").select("a[href]"):
            label = anchor.get_text(" ", strip=True)
            url = urljoin(self.url, anchor["href"])
            if not re.search("public skate sessions", label, re.I):
                continue
            if urlparse(url).hostname not in {"www.cottagegrovemn.gov", "cottagegrovemn.gov"}:
                continue
            if not urlparse(url).path.startswith("/DocumentCenter/View/"):
                continue
            for month in range(1, 13):
                if calendar.month_name[month].lower() in label.lower():
                    links[month] = url
        return links

    def get_events(self):
        events = []
        today = datetime.now(ZoneInfo("America/Chicago")).date()
        months = sorted({day.replace(day=1) for day in (today, today + timedelta(days=7))})
        try:
            links = self.links(self.download(self.url))
            for month in months:
                document = self.download(links[month.month])
                events.extend(self.parse_pdf(document, month))
        except (requests.RequestException, KeyError, ValueError, PDFSyntaxError) as error:
            report_failure(error)
        return events

    def parse_pdf(self, data, month):
        with pdfplumber.open(BytesIO(data)) as pdf:
            page = pdf.pages[0]
            text = page.extract_text()
            if month.strftime("%B %Y").upper() not in text.upper():
                raise ValueError("Unexpected calendar month")
            price = re.search(r"Cosmic Skate\s*\$(\d+(?:\.\d+)?)", text, re.I)
            if not price:
                raise ValueError("Unknown public skate admission")
            grid = page.extract_table({
                "vertical_strategy": "lines_strict", "horizontal_strategy": "lines_strict",
                "edge_min_length": min(page.width, page.height) * 0.35,
            })
            return self.parse_grid(grid, month, float(price[1]))

    def parse_grid(self, grid, month, price):
        weeks = calendar.Calendar(calendar.SUNDAY).monthdayscalendar(month.year, month.month)
        if not grid or len(grid) != len(weeks) or any(len(row) != 7 for row in grid):
            raise ValueError("Unexpected calendar grid")
        events = []
        for week, row in zip(weeks, grid):
            for day, cell in zip(week, row):
                if not day:
                    continue
                # Printed day numbers can interrupt a session label and time.
                clean, found = re.subn(rf"(?<!\S){day}(?!\S)(?!\s+Rinks)", "", cell or "", count=1)
                if not found:
                    raise ValueError("Calendar day mismatch")
                events.extend(self.parse_cell(clean, month.replace(day=day), price))
        return events

    def parse_cell(self, cell, day, price):
        events = []
        pending = None
        for line in cell.splitlines():
            line = line.strip()
            if not line:
                continue
            if LABEL.match(line):
                pending = line
            slot = SLOT.search(line)
            if pending and slot:
                start, end = slot_times(day, *slot.groups()[:4])
                rink = " & ".join(RINKS[key.strip()] for key in slot[5].upper().split("&"))
                notes = SLOT.sub("", pending).strip()
                hockey = notes.lower().startswith("stick")
                kind = EventType.STICK_AND_PUCK if hockey else EventType.OPEN_SKATE
                if hockey:
                    notes += ". Bring pucks. Helmets required."
                events.append(Event(kind, Arena(self.name, self.address, rink), start, end,
                                    Cost(price), f"{notes} — {rink}"))
                pending = None
            elif not LABEL.match(line):
                pending = None
        return events
