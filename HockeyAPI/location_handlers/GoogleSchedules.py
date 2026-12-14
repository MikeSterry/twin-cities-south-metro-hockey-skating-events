"""Public Google Calendar exports for Eden Prairie and Mariucci."""
import re
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from enums.Event_Type import EventType
from location_handlers.PublicSchedules import PublicSchedule
from models.Address import Address

CENTRAL = ZoneInfo("America/Chicago")


def calendar_url(identifier):
    return f"https://calendar.google.com/calendar/ical/{identifier}%40group.calendar.google.com/public/basic.ics"


class GoogleSchedule(PublicSchedule):
    def rows(self, text):
        # Google exports UTC timestamps or date-only entries. Read only these
        # fields locally because the ics grammar shares state across workers.
        text = re.sub(r"\r?\n[ \t]", "", text).strip()
        if not text.startswith("BEGIN:VCALENDAR") or not text.endswith("END:VCALENDAR"):
            raise ValueError("Incomplete Google calendar")
        for block in text.split("BEGIN:VEVENT")[1:]:
            body, separator, _ = block.partition("END:VEVENT")
            if not separator:
                raise ValueError("Incomplete Google event")
            fields = {}
            for line in body.splitlines():
                if line == "BEGIN:VALARM":
                    break
                key, _, value = line.partition(":")
                fields[key] = value.strip()
            if fields.get("STATUS") == "CONFIRMED":
                yield fields


class EdenPrairie(GoogleSchedule):
    name = "Eden Prairie Community Center"
    address = Address("16700 Valley View Road", "Eden Prairie", "MN", "55346")
    url = calendar_url("50e55563d5dd79375df46bbb6f8fc148ce03498bee95c541a833a4d71ab26688")
    admission = "Members and RAAP participants free. Family $25 (up to 5, same address). Rentals $5."
    sessions = {"Open Skate": (EventType.OPEN_SKATE, 8, admission)}

    def rows(self, text):
        for row in super().rows(text):
            if row.get("SUMMARY") in self.sessions and "DTSTART" in row:
                yield row

    def fields(self, row):
        def local(value):
            utc = datetime.strptime(value, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
            return utc.astimezone(CENTRAL).replace(tzinfo=None)

        return (local(row["DTSTART"]), local(row["DTEND"]),
                row["SUMMARY"], row.get("LOCATION", ""))


class EdenPrairieKids(EdenPrairie):
    source_key = "Eden Prairie Kids"
    url = calendar_url("6df13df7b0c2750d56b5503acc9c58df871d050be7fd2454037374eaba4b76a0")
    sessions = {"Kids Open Skate": (EventType.OPEN_SKATE, 8, "Ages 3–11 only. " + EdenPrairie.admission)}


class Mariucci(GoogleSchedule):
    source_key = "Minneapolis Mariucci"
    name = "3M Arena at Mariucci"
    address = Address("1901 4th Street SE", "Minneapolis", "MN", "55455")
    url = calendar_url("c_ru5bbmhgmlfsb5ktcb8ngt1dfo")
    sessions = {"Open Skate": (EventType.OPEN_SKATE, 3.50,
                               "Ages 12 and under $2.50. Students $2. Staff/faculty $3. Rentals $3.")}
    interval = re.compile(r"Open Skate\s+(\d{1,2}(?::\d{2})?[ap])m?\s*[-–]\s*(\d{1,2}(?::\d{2})?[ap])m?", re.I)

    def rows(self, text):
        for row in super().rows(text):
            match = self.interval.fullmatch(row.get("SUMMARY", ""))
            if match and "DTSTART;VALUE=DATE" in row:
                yield row["DTSTART;VALUE=DATE"], match

    def fields(self, row):
        # The calendar uses date-only entries with local hours in the title.
        day, match = row
        date = datetime.strptime(day, "%Y%m%d").date()

        def at(clock):
            fmt = "%I:%M%p" if ":" in clock else "%I%p"
            return datetime.combine(date, datetime.strptime(clock + "m", fmt).time())

        return at(match[1]), at(match[2]), "Open Skate", ""
