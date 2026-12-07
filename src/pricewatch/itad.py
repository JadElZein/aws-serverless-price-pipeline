import json
import time
import urllib.error
import urllib.request

BASE = "https://api.isthereanydeal.com"
CHUNK = 200


class ItadError(Exception):
    pass


def default_http(method, url, headers, body):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status, dict(resp.headers.items()), json.load(resp)
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers.items()), None


class ItadClient:
    def __init__(self, api_key, country="CA", shop_ids=(61, 16, 35), http=default_http, sleep=time.sleep, max_retries=3):
        self.api_key = api_key
        self.country = country
        self.shop_ids = shop_ids
        self.http = http
        self.sleep = sleep
        self.max_retries = max_retries

    def _post(self, path, body):
        headers = {
            "Content-Type": "application/json",
            "ITAD-API-Key": self.api_key,
            "User-Agent": "price-watch/0.1",
        }
        for attempt in range(self.max_retries + 1):
            status, resp_headers, data = self.http("POST", BASE + path, headers, body)
            if status == 200:
                return data
            if status == 429 and attempt < self.max_retries:
                self.sleep(self._retry_after(resp_headers))
                continue
            raise ItadError(f"HTTP {status} from {path.split('?')[0]}")

    @staticmethod
    def _retry_after(headers):
        value = {k.lower(): v for k, v in headers.items()}.get("retry-after", "5")
        try:
            return int(value)
        except ValueError:
            return 5

    def resolve(self, ids):
        return self._post("/lookup/id/shop/61/v1", ids)

    def fetch_prices(self, uuids):
        shops = ",".join(str(s) for s in self.shop_ids)
        path = f"/games/prices/v3?country={self.country}&shops={shops}"
        games = []
        for i in range(0, len(uuids), CHUNK):
            games.extend(self._post(path, uuids[i : i + CHUNK]))
        return games
