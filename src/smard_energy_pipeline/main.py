import logging

from smard_energy_pipeline.db.mysql import upsert_measurements
from smard_energy_pipeline.ingest.smard_client import EnergyMeasurement, SmardClient

METRICS: dict[int, str] = {
    410: "Total Grid Load",
    4068: "Solar (Photovoltaics)",
    4067: "Wind Onshore",
    1225: "Wind Offshore",
}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(message)s",
)
logger = logging.getLogger(__name__)


def run_ingestion(
    region: str = "DE", resolution: str = "hour", chunks: int = 2
) -> list[EnergyMeasurement]:
    all_rows: list[EnergyMeasurement] = []

    with SmardClient() as client:
        for filter_id, name in METRICS.items():
            raw_rows = client.fetch_latest(
                filter_id=filter_id,
                region=region,
                resolution=resolution,
                chunks=chunks,
            )
            valid_rows = [r for r in raw_rows if r.value is not None]
            all_rows.extend(valid_rows)
            logger.info(
                "Fetched %d/%d valid rows for %s (%d)",
                len(valid_rows),
                len(raw_rows),
                name,
                filter_id,
            )

    return all_rows


def main() -> None:
    rows = run_ingestion(region="DE", resolution="hour", chunks=2)
    written = upsert_measurements(rows)
    logger.info("Pipeline complete. Upserted %d records into MySQL.", written)


if __name__ == "__main__":
    main()
