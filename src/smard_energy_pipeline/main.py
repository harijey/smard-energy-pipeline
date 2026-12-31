import logging

from smard_energy_pipeline.ingest.smard_client import EnergyMeasurement, SmardClient

# Core German grid metrics (DE, hourly)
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


def run_ingestion(region: str = "DE", resolution: str = "hour", chunks: int = 1) -> list[EnergyMeasurement]:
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
            logger.info("Fetched %d/%d valid rows for %s (%d)", len(valid_rows), len(raw_rows), name, filter_id)

    # TODO: replace with upsert_measurements(all_rows) once postgres.py is wired up
    return all_rows


def main() -> None:
    rows = run_ingestion(region="DE", resolution="hour", chunks=1)
    logger.info("Pipeline complete. Total valid records ready for DB: %d", len(rows))


if __name__ == "__main__":
    main()