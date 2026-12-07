import pytest

from pricewatch.itad import ItadClient, ItadError


class FakeHttp:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def __call__(self, method, url, headers, body):
        self.calls.append((method, url, headers, body))
        return self.responses.pop(0)


def make(responses, max_retries=3):
    http = FakeHttp(responses)
    sleeps = []
    client = ItadClient("secret-key", http=http, sleep=sleeps.append, max_retries=max_retries)
    return client, http, sleeps


def test_sends_key_and_user_agent_in_headers_not_in_the_url():
    client, http, _ = make([(200, {}, {})])
    client.resolve(["app/1"])
    _, url, headers, _ = http.calls[0]
    assert headers["ITAD-API-Key"] == "secret-key"
    assert headers["User-Agent"] == "price-watch/0.1"
    assert "secret-key" not in url


def test_prices_request_uses_country_and_shops():
    client, http, _ = make([(200, {}, [])])
    client.fetch_prices(["u1"])
    assert "country=CA" in http.calls[0][1]
    assert "shops=61,16,35" in http.calls[0][1]


def test_prices_are_sent_in_chunks_of_200():
    client, http, _ = make([(200, {}, [{"id": "a"}])] * 3)
    games = client.fetch_prices([f"u{i}" for i in range(450)])
    assert [len(call[3]) for call in http.calls] == [200, 200, 50]
    assert len(games) == 3


def test_429_waits_for_retry_after_then_succeeds():
    client, http, sleeps = make([(429, {"Retry-After": "7"}, None), (200, {}, {"app/1": "u1"})])
    assert client.resolve(["app/1"]) == {"app/1": "u1"}
    assert sleeps == [7]
    assert len(http.calls) == 2


def test_retry_after_header_name_is_case_insensitive():
    client, _, sleeps = make([(429, {"retry-after": "2"}, None), (200, {}, {})])
    client.resolve(["app/1"])
    assert sleeps == [2]


def test_429_gives_up_after_max_retries():
    client, http, sleeps = make([(429, {"Retry-After": "1"}, None)] * 4)
    with pytest.raises(ItadError):
        client.resolve(["app/1"])
    assert len(http.calls) == 4
    assert len(sleeps) == 3


def test_other_errors_raise_without_retrying():
    client, http, sleeps = make([(500, {}, None)])
    with pytest.raises(ItadError):
        client.resolve(["app/1"])
    assert len(http.calls) == 1
    assert sleeps == []
