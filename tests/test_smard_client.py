from datetime import UTC, datetime

import httpx
import pytest

from smard_energy_pipeline.ingest.smard_client import BASE_URL, SmardClient


def _client_with_handler(handler) -> SmardClient:
    client = SmardClient()
    client._client = httpx.Client(
        base_url=BASE_URL,
        transport=httpx.MockTransport(handler),
    )
    return client


def test_fetch_timestamps_returns_list():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/app/chart_data/410/DE/index_hour.json"
        return httpx.Response(200, json={"timestamps": [1700000000000, 1700604800000]})

    with _client_with_handler(handler) as client:
        assert client.fetch_timestamps(410) == [1700000000000, 1700604800000]


def test_fetch_series_parses_utc_and_preserves_none():
    ts_ms = 1700000000000

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == f"/app/chart_data/410/DE/410_DE_hour_{ts_ms}.json"
        return httpx.Response(
            200,
            json={"series": [[ts_ms, 51234.5], [ts_ms + 3600000, None]]},
        )

    with _client_with_handler(handler) as client:
        rows = client.fetch_series(410, ts_ms)

    assert len(rows) == 2
    assert rows[0].ts_utc == datetime.fromtimestamp(ts_ms / 1000, tz=UTC)
    assert rows[0].value == 51234.5
    assert rows[0].filter_id == 410
    assert rows[1].value is None


def test_fetch_latest_selects_last_n_chunks():
    timestamps = [1000, 2000, 3000]
    requested_paths: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requested_paths.append(request.url.path)
        if request.url.path.endswith("index_hour.json"):
            return httpx.Response(200, json={"timestamps": timestamps})
        ts = int(request.url.path.rsplit("_", 1)[1].removesuffix(".json"))
        return httpx.Response(200, json={"series": [[ts, 100.0]]})

    with _client_with_handler(handler) as client:
        rows = client.fetch_latest(4068, chunks=2)

    assert [r.ts_utc for r in rows] == [
        datetime.fromtimestamp(2.0, tz=UTC),
        datetime.fromtimestamp(3.0, tz=UTC),
    ]
    assert "/app/chart_data/4068/DE/4068_DE_hour_1000.json" not in requested_paths


def test_fetch_timestamps_raises_on_http_error():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503)

    with _client_with_handler(handler) as client, pytest.raises(httpx.HTTPStatusError):
        client.fetch_timestamps(410)
