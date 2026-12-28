from collections.abc import Iterator
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

import main
from limits import RateLimiter

client = TestClient(main.app)


@pytest.fixture(autouse=True)
def fresh_limits(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setattr(main, "limiter", RateLimiter(limit=1000))
    yield


def test_search_pages_do_not_overlap() -> None:
    first = client.get("/v1/search", params={"q": "sorrow", "limit": 2}).json()
    second = client.get("/v1/search", params={"q": "sorrow", "limit": 2, "offset": 2}).json()
    names = [r["word"]["slug"] for r in first["results"] + second["results"]]
    assert len(names) == len(set(names))
    assert first["total"] == second["total"] >= 3


def test_word_accepts_the_apostrophe() -> None:
    assert client.get("/v1/words/qana'at").json()["english"] == "contentment"


def test_caching_headers() -> None:
    assert "s-maxage=86400" in client.get("/v1/words/gham").headers["cache-control"]
    assert client.get("/v1/random").headers["cache-control"] == "no-store"
    # A cached answer must not carry one visitor's remaining count.
    assert "x-ratelimit-remaining" not in client.get("/v1/words/gham").headers


@pytest.mark.parametrize(
    ("path", "status", "code"),
    [
        ("/v1/words/nothere", 404, "not_found"),
        ("/v1/missing", 404, "not_found"),
        ("/v1/search", 422, "invalid_request"),
        ("/v1/search?q=" + "a" * 81, 422, "invalid_request"),
        ("/v1/search?q=gham&limit=1000", 422, "invalid_request"),
        ("/v1/explain", 405, "method_not_allowed"),
    ],
)
def test_errors_share_one_shape(path: str, status: int, code: str) -> None:
    response = client.get(path)
    assert response.status_code == status
    assert response.json()["error"]["code"] == code
    assert response.headers["cache-control"] == "no-store"


def test_explain() -> None:
    body = client.post("/v1/explain", json={"text": "gham-e-hijr"}).json()
    assert set(body["words"]) == {"gham", "hijr"}
    assert client.post("/v1/explain", json={"text": "x" * 5001}).status_code == 422


def test_word_of_the_day_does_not_repeat_within_a_cycle() -> None:
    count = len(main.dictionary.entries)
    start = date.fromordinal((date(2026, 1, 1).toordinal() // count) * count)
    picks = {main.pick_for(start + timedelta(days=n))["slug"] for n in range(count)}
    assert len(picks) == count


def test_rate_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    now = [0.0]
    monkeypatch.setattr(main, "limiter", RateLimiter(limit=2, clock=lambda: now[0]))
    headers = {"origin": "https://example.com"}
    codes = [client.get("/v1/random", headers=headers).status_code for _ in range(3)]
    assert codes == [200, 200, 429]
    blocked = client.get("/v1/random", headers=headers)
    assert int(blocked.headers["retry-after"]) > 0
    assert blocked.headers["access-control-allow-origin"] == "*"
    now[0] = 61
    assert client.get("/v1/random").status_code == 200
