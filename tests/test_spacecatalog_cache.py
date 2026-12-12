from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from multiprocessing import get_context
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from time import sleep
from unittest import TestCase
from unittest.mock import Mock, patch
from zoneinfo import ZoneInfo

import requests
from requests.structures import CaseInsensitiveDict

from astrolover.providers import spacecatalog as space
from astrolover.spacecatalog_cache import CalendarCache, CalendarUnavailable
from astrolover.events import format_api_response

D = date(2026, 12, 7)
JPL = {"covers_from": "2026-01-01", "covers_through": "2028-01-01",
       "refreshed_at": "2026-12-01"}


def response(events=(), *, status=200, headers=None, jpl=JPL):
    return Mock(status_code=status, headers=CaseInsensitiveDict(headers or {}),
                **{"json.return_value": {"events": list(events), "meta": {"close_approaches": jpl},
                                        "release": {"id": "DR1"}}})


def process(path, barrier, sends, outputs):
    def transport(*args, **kwargs):
        sends.put(kwargs["params"])
        sleep(0.05)
        return response()
    cache = CalendarCache(path)
    with patch.object(space, "calendar_cache", return_value=cache), patch.object(space.requests, "get", side_effect=transport):
        barrier.wait(5)
        outputs.put(space.fetch_events(D, D + timedelta(days=6), "Europe/Zurich")["calendar"]["status"])


class CalendarCacheTests(TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = directory.name
        self.now = 1800000000
        self.cache = CalendarCache(self.path, clock=lambda: self.now)
        mocked = patch.object(space, "calendar_cache", return_value=self.cache)
        mocked.start()
        self.addCleanup(mocked.stop)

    def week(self, date=D, zone="Europe/Zurich"):
        return space.fetch_events(date, date + timedelta(days=6), zone)

    def test_six_openings_and_next_week_reuse_grouped_month(self):
        with patch.object(space.requests, "get", side_effect=lambda *a, **k: response()) as http:
            for _ in range(6):
                data = self.week()
                self.assertEqual(data["calendar"]["status"], "complete")
                self.assertEqual(data["events"], [])
            self.assertEqual(http.call_count, 1)
            self.week(D + timedelta(days=7))
            self.assertEqual(http.call_count, 1)
            self.week(D)
            self.assertEqual(http.call_count, 1)

    def test_overlap_timezone_and_year_boundary_reuse_both_months(self):
        with patch.object(space.requests, "get", side_effect=lambda *a, **k: response()) as http:
            self.week(date(2026, 12, 28), "UTC")
            self.assertEqual(http.call_count, 2)
            self.week(date(2026, 12, 28), "Asia/Kathmandu")
            self.assertEqual(http.call_count, 2)
            self.week(date(2026, 12, 28), "Asia/Kathmandu")
            self.assertEqual(http.call_count, 2)

    def test_missing_jpl_coverage_distinct_from_empty(self):
        partial = {"covers_from": "2026-12-08", "covers_through": "2026-12-10",
                   "refreshed_at": "2026-12-06"}
        with patch.object(space.requests, "get", side_effect=lambda *a, **k: response(jpl=partial)):
            data = self.week()
        self.assertEqual(data["calendar"]["status"], "partial")
        self.assertTrue(data["calendar"]["coverage"]["flybys"]["missing"])
        self.assertEqual(data["meta"]["close_approaches"], partial)
        self.assertEqual(data["events"], [])

    def test_observed_vary_and_one_sided_jpl_coverage_are_cached_safely(self):
        headers = {"Vary": "Accept-Encoding, rsc, next-router-state-tree, next-router-prefetch, next-router-segment-prefetch",
                   "Cache-Control": "public, max-age=3600, s-maxage=18000"}
        jpl = {"fetched": "2026-09-08", "covers_through": "2028-04-10"}
        with patch.object(space.requests, "get", side_effect=lambda *a, **k: response(headers=headers, jpl=jpl)) as send:
            first = self.week()
            reused = self.week()
            self.assertEqual(send.call_count, 2)
        self.assertEqual(first["calendar"]["coverage"]["flybys"]["status"], "partial")
        self.assertEqual(reused["calendar"]["source"], "cache")
        self.assertEqual(reused["calendar"]["expires_at"], self.now + 18000)
        self.assertEqual(reused["meta"]["close_approaches"], jpl)
        self.assertEqual(len(reused["events"]), 0)

    def test_unknown_vary_and_wildcard_prevent_reuse(self):
        for vary in ("*", "Cookie"):
            with patch.object(space.requests, "get", return_value=response(headers={"Vary": vary})) as send:
                self.week()
                self.week()
                self.assertEqual(send.call_count, 2)

    def test_conditional_revalidation_respects_headers_and_never_reads_304(self):
        renew = response(status=304, headers={"Cache-Control": "max-age=60"})
        replies = [response(headers={"ETag": '"model"', "Cache-Control": "max-age=2"}), renew]
        def month():
            return space.fetch_events(date(2026, 12, 1), date(2026, 12, 31))
        with patch.object(space.requests, "get", side_effect=replies) as http:
            month()
            self.now += 1
            month()
            self.assertEqual(http.call_count, 1)
            self.now += 2
            self.assertEqual(month()["calendar"]["status"], "complete")
            self.assertEqual(http.call_count, 2)
            self.assertEqual(http.call_args.kwargs["headers"]["If-None-Match"], '"model"')
        renew.json.assert_not_called()

    def test_no_store_and_429_pause_with_expired_fallback(self):
        with patch.object(space.requests, "get", side_effect=lambda *a, **k: response(headers={"Cache-Control": "no-store"})) as http:
            self.week()
            self.week()
            self.assertEqual(http.call_count, 2)
        replies = [response(headers={"Cache-Control": "max-age=1"}),
                   response(status=429, headers={"Retry-After": "90"})]
        with patch.object(space.requests, "get", side_effect=replies) as http:
            self.week()
            self.now += 2
            self.assertEqual(self.week()["calendar"]["status"], "expired")
            self.now += 89
            self.assertEqual(self.week()["calendar"]["status"], "expired")
            self.assertEqual(http.call_count, 2)

    def test_bounded_subdivision_keeps_events_when_saturated(self):
        events = [{"id": str(i), "kind": "moon", "title": "Full Moon",
                   "time": "2026-12-08T00:00:00Z"} for i in range(500)]
        def transport(*args, **kwargs):
            return response(events if ("kind", "moon") in kwargs["params"] else ())
        with patch.object(space.requests, "get", side_effect=transport) as http:
            data = self.week()
            self.assertEqual(data["calendar"]["status"], "partial")
            self.assertEqual(len(data["events"]), 500)
            self.assertLessEqual(http.call_count, space.MAX_REQUESTS)
            sent = http.call_count
            self.week()
            self.assertEqual(http.call_count, sent)

    def test_grouped_saturation_falls_back_to_the_same_510_events_as_separate_windows(self):
        flybys = [{"id": f"flyby-{i}", "kind": "flyby", "title": "Encounter",
                   "time": "2026-12-08T12:00:00Z"} for i in range(520)]
        ordinary = [{"id": f"{kind}-{i}", "kind": kind, "title": "Fixture",
                     "time": f"2026-12-{7+i:02d}T08:00:00Z"}
                    for kind in ("moon", "shower") for i in range(5)]
        fixture = sorted(ordinary + flybys, key=lambda event: event["time"])
        expected = {event["id"] for event in ordinary + flybys[:500]}
        def transport(*args, **kwargs):
            params = kwargs["params"]
            kinds = {value for key, value in params if key == "kind"}
            left, right = (space._instant(dict(params)[key]) for key in ("from", "to"))
            events = [event for event in fixture if event["kind"] in kinds
                      and left <= space._instant(event["time"]) < right]
            return response(events[:500])
        with patch.object(space.requests, "get", side_effect=transport) as http:
            for _ in range(2):
                data = self.week(zone="UTC")
                self.assertEqual(data["calendar"]["status"], "partial")
                self.assertEqual({event["id"] for event in data["events"]}, expected)
            self.assertEqual(http.call_count, 7)

    def test_events_are_deduplicated_and_invalid_rows_do_not_discard_valid_rows(self):
        base = {"kind": "moon", "title": "Full Moon", "time": "2026-12-08T00:00:00Z"}
        def transport(*args, **kwargs):
            return response([base, base, {**base, "title": "New Moon"}, {**base, "kind": "unknown"}]
                            if ("kind", "moon") in kwargs["params"] else ())
        with patch.object(space.requests, "get", side_effect=transport):
            data = self.week()
        self.assertEqual(len(data["events"]), 2)
        self.assertEqual(data["calendar"]["status"], "partial")
        self.assertTrue(any(block["ignored"] for block in data["calendar"]["blocks"]))

    def test_clock_changes_sort_by_utc_and_include_fractional_boundary(self):
        def event(identifier, timestamp):
            return {"id": identifier, "kind": "moon", "title": "Full Moon", "time": timestamp}
        events = [event("first", "2026-10-25T00:45:00Z"), event("second", "2026-10-25T01:15:00Z")]
        day = date(2026, 10, 25)
        data = format_api_response({"events": events}, day, day, "Europe/Zurich")
        self.assertEqual([row["id"] for row in data["events"]], ["first", "second"])
        for zone, expected in (("Asia/Kathmandu", "2026-12-12"), ("Pacific/Kiritimati", "2026-12-12"),
                               ("Pacific/Pago_Pago", "2026-12-11")):
            result = format_api_response({"events": [event("cross", "2026-12-11T18:20:00.200Z")]},
                                         date(2026, 12, 11), date(2026, 12, 12), zone)
            self.assertEqual(result["events"][0]["date"], expected)

    def test_civil_bounds_on_dst_days_and_fractional_final_second(self):
        zone = ZoneInfo("Europe/Zurich")
        spring, autumn = date(2026, 3, 29), date(2026, 10, 25)
        for day, hours in ((spring, 23), (autumn, 25)):
            self.assertEqual(space._unix(day + timedelta(days=1), zone) - space._unix(day, zone), hours * 3600)

        last = {"id": "last", "kind": "flyby", "title": "Encounter",
                "time": "2026-12-07T22:59:59.950Z"}
        following = {**last, "id": "following", "time": "2026-12-07T23:00:00Z"}
        def transport(*args, **kwargs):
            return response([last, following] if ("kind", "flyby") in kwargs["params"] else ())
        with patch.object(space.requests, "get", side_effect=transport):
            reply = space.fetch_events(D, D, "Europe/Zurich")
        self.assertEqual([event["id"] for event in reply["events"]], ["last"])

    def test_default_ttls_are_independent_after_shared_monthly_fetch(self):
        with patch.object(space.requests, "get", side_effect=lambda *a, **k: response()) as http:
            self.week()
            self.now += 7 * 86400 + 1
            self.week()
            self.assertEqual(http.call_count, 2)
            params = http.call_args.kwargs["params"]
            self.assertCountEqual([value for key, value in params if key == "kind"], ["flyby", "shower"])
            self.assertEqual(dict(params)["from"], "2026-12-06T23:00:00+00:00")
            self.assertEqual(dict(params)["to"], "2026-12-13T23:00:00+00:00")

    def test_optional_browser_window_reuses_only_already_fetched_utc_coverage(self):
        adjacent = {"id": "adjacent", "kind": "moon", "title": "Full Moon",
                    "time": "2026-12-13T23:30:00Z"}
        with patch.object(space.requests, "get", return_value=response([adjacent])) as send:
            regular = self.week()
            data = space.fetch_events(D, D + timedelta(days=6), "Europe/Zurich",
                                      browser_window=True)
        self.assertEqual(send.call_count, 1)
        self.assertNotIn("utc_window", regular)
        self.assertEqual(data["events"], [])
        result = format_api_response(data, D, D + timedelta(days=6), "Europe/Zurich")
        window = result["utc_window"]
        self.assertEqual(window["events"][0]["time"], "2026-12-13T23:30:00+00:00")
        for family, ttl in space.TTLS.items():
            self.assertEqual(window["coverage"][family][0][2], self.now + ttl)

    def test_browser_window_never_promotes_partial_or_uncacheable_data(self):
        for reply in (response(jpl={"covers_through": "2026-12-10"}),
                      response(headers={"Cache-Control": "no-store"})):
            with self.subTest(reply=reply.headers):
                with TemporaryDirectory() as path:
                    cache = CalendarCache(path, clock=lambda: self.now)
                    with patch.object(space, "calendar_cache", return_value=cache), patch.object(
                        space.requests, "get", return_value=reply
                    ):
                        result = space.fetch_events(D, D + timedelta(days=6), browser_window=True)
                self.assertNotIn("utc_window", result)

    def test_threads_and_processes_coalesce_one_cold_request(self):
        def transport(*args, **kwargs):
            sleep(0.05)
            return response()
        with patch.object(space.requests, "get", side_effect=transport) as http, ThreadPoolExecutor(6) as pool:
            results = list(pool.map(lambda _: self.week()["calendar"]["status"], range(6)))
            self.assertEqual(results, ["complete"] * 6)
            self.assertEqual(http.call_count, 1)
        ctx = get_context("fork")
        with TemporaryDirectory() as path:
            CalendarCache(path)
            barrier, sends, outputs = ctx.Barrier(3), ctx.Queue(), ctx.Queue()
            children = [ctx.Process(target=process, args=(path, barrier, sends, outputs)) for _ in range(3)]
            for child in children:
                child.start()
            for child in children:
                child.join(8)
                self.assertEqual(child.exitcode, 0)
            self.assertEqual([outputs.get(timeout=1) for _ in children], ["complete"] * 3)
            sends.get(timeout=1)
            self.assertTrue(sends.empty())

    def test_shared_quota_and_fail_closed(self):
        other = CalendarCache(self.path, clock=lambda: self.now)
        for _ in range(40):
            self.cache.reserve()
        with self.assertRaisesRegex(CalendarUnavailable, "rate_limit"):
            other.reserve()
        self.now += 61
        other.reserve()
        with patch.object(self.cache, "connect", side_effect=sqlite3.OperationalError), patch.object(space.requests, "get") as http:
            with self.assertRaisesRegex(CalendarUnavailable, "coordination"):
                self.week()
            http.assert_not_called()

    def test_network_timeout_and_remaining_header_suspend_calls(self):
        with patch.object(space.requests, "get", side_effect=requests.Timeout) as http:
            self.assertEqual(self.week()["calendar"]["status"], "unavailable")
            self.assertEqual(self.week()["calendar"]["status"], "unavailable")
            http.assert_called_once()
        self.now += 31
        with patch.object(space.requests, "get", return_value=response(headers={"X-RateLimit-Remaining": "0"})) as http:
            self.assertEqual(self.week()["calendar"]["status"], "complete")
            self.week(D + timedelta(days=35))
            http.assert_called_once()

    def test_cache_eviction(self):
        self.cache.capacity = 2
        for i in range(3):
            self.cache.put("namespace", "computed", dict(start=i, end=i+1, fetched=i, expires=100))
        self.assertEqual(len(self.cache.rows("namespace", "computed", -1, 10)), 2)
        self.assertTrue((Path(self.path) / "events.sqlite3").is_file())
