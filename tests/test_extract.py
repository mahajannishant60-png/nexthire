"""Extract tests use a FAKE session so they never call the real API (fast, free, no keys needed)."""
import pytest

from src.extract import fetch_term

CFG = {"country": "in", "results_per_page": 2, "max_pages_per_term": 5, "max_days_old": 30, "pause_seconds": 0}


class FakeResponse:
    def __init__(self, status_code, payload=None):
        self.status_code = status_code
        self._payload = payload or {}

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


class FakeSession:
    """Returns pre-set responses in order and remembers which pages were asked for."""
    def __init__(self, responses):
        self.responses = list(responses)
        self.urls = []

    def get(self, url, params=None, timeout=None):
        self.urls.append(url)
        return self.responses.pop(0)


def no_sleep(_seconds):
    pass


def test_pagination_stops_on_short_page():
    session = FakeSession([
        FakeResponse(200, {"results": [{"id": 1}, {"id": 2}]}),  # full page -> ask for next
        FakeResponse(200, {"results": [{"id": 3}]}),             # short page -> stop
    ])
    postings = fetch_term(session, "data analyst", CFG, "id", "key", sleep=no_sleep)
    assert [p["id"] for p in postings] == [1, 2, 3]
    assert all(p["_search_term"] == "data analyst" for p in postings)
    assert session.urls[0].endswith("/search/1") and session.urls[1].endswith("/search/2")


def test_pagination_stops_on_empty_page():
    session = FakeSession([
        FakeResponse(200, {"results": [{"id": 1}, {"id": 2}]}),
        FakeResponse(200, {"results": []}),
    ])
    assert len(fetch_term(session, "x", CFG, "id", "key", sleep=no_sleep)) == 2


def test_retries_after_rate_limit():
    session = FakeSession([
        FakeResponse(429),                          # "too many requests"
        FakeResponse(200, {"results": [{"id": 1}]}),
    ])
    assert len(fetch_term(session, "x", CFG, "id", "key", sleep=no_sleep)) == 1


def test_gives_up_on_bad_key():
    session = FakeSession([FakeResponse(401)])     # wrong API key: no point retrying
    with pytest.raises(RuntimeError):
        fetch_term(session, "x", CFG, "id", "key", sleep=no_sleep)
