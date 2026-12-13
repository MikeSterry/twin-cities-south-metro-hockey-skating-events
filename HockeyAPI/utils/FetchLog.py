"""One timed result per schedule attempt, including errors handled inside parsers."""
import json
import logging
import sys
from contextvars import ContextVar
from time import perf_counter

logger = logging.getLogger(__name__)
# Each concurrent fetch has its own error state, including nested provider calls.
_failure = ContextVar("fetch_failure", default=None)


def _write_line(message):
    # Keep each concurrent worker's JSON and newline in a single write.
    sys.stdout.write(message + "\n")
    sys.stdout.flush()


def report_failure(error):
    _failure.set(type(error).__name__)
    logger.error("Schedule error in %s: %s", error.__class__.__module__, type(error).__name__)


def fetch_events(city, source):
    return fetch_result(city, source)[0]


def fetch_result(city, source, attempt=1):
    token = _failure.set(None)
    started = perf_counter()
    try:
        _write_line(f"Fetching {city} events...")
        try:
            events = source.get_events()
        except Exception as error:
            report_failure(error)
            events = []

        failure = _failure.get()
        status = "success"
        if failure:
            status = "partial" if events else "failed"
        result = {
            "event": "arena_fetch",
            "attempt": attempt,
            "city": city,
            "status": status,
            "count": len(events),
            "duration_ms": round((perf_counter() - started) * 1000),
        }
        if failure:
            result["error"] = failure
        _write_line(json.dumps(result))
        return events, status
    finally:
        _failure.reset(token)
