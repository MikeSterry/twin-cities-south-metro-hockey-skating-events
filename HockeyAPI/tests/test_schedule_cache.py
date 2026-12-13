import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from unittest.mock import Mock, patch

from utils.ScheduleCache import ScheduleCache


class ScheduleCacheTests(unittest.TestCase):
    def setUp(self):
        self.cache = ScheduleCache()

    def test_retry_after_batch_only_for_failures(self):
        first_attempt = Event()
        other_finished = Event()
        order = []

        def flaky():
            if not first_attempt.is_set():
                first_attempt.set()
                raise TimeoutError()
            order.append(other_finished.is_set())
            return [1]

        def empty():
            first_attempt.wait(2)
            other_finished.set()
            return []

        good, bad = Mock(), Mock()
        good.get_events.side_effect = empty
        bad.get_events.side_effect = flaky
        with self.assertLogs(level="ERROR"):
            results = self.cache.load([("A", bad), ("B", good)])
        self.assertEqual(results, [1])
        self.assertEqual(order, [True])
        good.get_events.assert_called_once()
        self.assertEqual(bad.get_events.call_count, 2)

    @patch("utils.ScheduleCache.monotonic")
    def test_stale_deadline_and_retry_cooldown(self, clock):
        source = Mock()
        source.get_events.side_effect = [[1], TimeoutError(), TimeoutError(),
                                         TimeoutError(), TimeoutError()]
        sources = [("A", source)]
        clock.return_value = 0
        self.assertEqual(self.cache.load(sources), [1])
        with self.assertLogs(level="ERROR"):
            clock.return_value = 3601
            self.assertEqual(self.cache.load(sources), [1])
            clock.return_value = 3602
            self.assertEqual(self.cache.load(sources), [1])
            self.assertEqual(source.get_events.call_count, 3)
            clock.return_value = 43200
            self.assertEqual(self.cache.load(sources), [])
            self.assertEqual(source.get_events.call_count, 5)

    @patch("utils.ScheduleCache.fetch_result")
    def test_partial_retained_on_retry_failure(self, fetch):
        fetch.side_effect = [([1], "partial"), ([], "failed")]
        self.assertEqual(self.cache.load([("A", Mock())]), [1])

    def test_concurrent_calls_share_refresh_and_clear_forces_reload(self):
        source = Mock()
        source.get_events.return_value = [1]
        sources = [("A", source)]
        with ThreadPoolExecutor(max_workers=4) as pool:
            self.assertEqual(list(pool.map(self.cache.load, [sources] * 4)), [[1]] * 4)
        source.get_events.assert_called_once()
        self.cache.clear()
        self.cache.load(sources)
        self.assertEqual(source.get_events.call_count, 2)
