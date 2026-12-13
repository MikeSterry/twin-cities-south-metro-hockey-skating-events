"""Per-worker cache of unfiltered Minnesota schedules."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from threading import Lock
from time import monotonic

from utils.FetchLog import fetch_result


@dataclass
class Entry:
    events: list
    refresh_at: float
    expires_at: float


class ScheduleCache:
    # Do not extend the maximum age on repeated failures.
    REFRESH = 60 * 60
    RETRY = 5 * 60
    MAX_AGE = 12 * 60 * 60

    def __init__(self):
        self.entries = {}
        self.lock = Lock()

    def clear(self):
        with self.lock:
            self.entries.clear()

    def load(self, sources):
        # Serialize refresh batches per worker. Requests arriving during a cold
        # fetch reuse its results, while providers run in parallel inside it.
        with self.lock:
            now = monotonic()
            due = [(city, source) for city, source in sources
                   if city not in self.entries or self.entries[city].refresh_at <= now]
            if due:
                with ThreadPoolExecutor(max_workers=6) as pool:
                    results = self._batch(pool, due)
                    retry = [(city, source) for city, source in due
                             if results[city][1] != "success"]
                    if retry:
                        # Wait for the entire first pass before retrying only errors.
                        print("Retrying schedules: " + ", ".join(city for city, _ in retry),
                              flush=True)
                        for city, result in self._batch(pool, retry, attempt=2).items():
                            if result[1] != "failed" or results[city][1] != "partial":
                                results[city] = result
                    for city, (events, status) in results.items():
                        self._store(city, events, status, monotonic())

            return [event for city, _ in sources for event in self.entries[city].events]

    @staticmethod
    def _batch(pool, sources, attempt=1):
        jobs = {city: pool.submit(fetch_result, city, source, attempt) for city, source in sources}
        return {city: job.result() for city, job in jobs.items()}

    def _store(self, city, events, status, now):
        if status == "success":
            self.entries[city] = Entry(events, now + self.REFRESH, now + self.MAX_AGE)
            return

        previous = self.entries.get(city)
        if status == "failed" and previous and previous.expires_at > now:
            previous.refresh_at = min(previous.expires_at, now + self.RETRY)
            print(f"Using previous schedule for {city} until retry", flush=True)
        else:
            # Retain partial data only until the next retry.
            self.entries[city] = Entry(events, now + self.RETRY, now + self.RETRY)
