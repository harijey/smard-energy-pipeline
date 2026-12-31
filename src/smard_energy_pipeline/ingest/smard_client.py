from datetime import UTC, datetime
from typing import Self

import httpx
from pydantic import BaseModel

BASE_URL = "https://www.smard.de/app/chart_data"


class EnergyMeasurement(BaseModel):
    ts_utc: datetime
    filter_id: int
    region: str
    resolution: str
    value: float | None


class SmardClient:
    def __init__(self, timeout: float = 15.0) -> None:
        self._client = httpx.Client(base_url=BASE_URL, timeout=timeout)

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def fetch_timestamps(
        self, filter_id: int, region: str = "DE", resolution: str = "hour"
    ) -> list[int]:
        url = f"/{filter_id}/{region}/index_{resolution}.json"
        resp = self._client.get(url)
        resp.raise_for_status()
        return resp.json()["timestamps"]

    def fetch_series(
        self,
        filter_id: int,
        timestamp: int,
        region: str = "DE",
        resolution: str = "hour",
    ) -> list[EnergyMeasurement]:
        url = (
            f"/{filter_id}/{region}/{filter_id}_{region}_{resolution}_{timestamp}.json"
        )
        resp = self._client.get(url)
        resp.raise_for_status()

        raw_points = resp.json().get("series", [])
        return [
            EnergyMeasurement(
                ts_utc=datetime.fromtimestamp(ts_ms / 1000, tz=UTC),
                filter_id=filter_id,
                region=region,
                resolution=resolution,
                value=val,
            )
            for ts_ms, val in raw_points
        ]

    def fetch_latest(
        self,
        filter_id: int,
        region: str = "DE",
        resolution: str = "hour",
        chunks: int = 1,
    ) -> list[EnergyMeasurement]:
        timestamps = self.fetch_timestamps(filter_id, region, resolution)
        selected = timestamps[-chunks:]

        results: list[EnergyMeasurement] = []
        for ts in selected:
            results.extend(self.fetch_series(filter_id, ts, region, resolution))
        return results
