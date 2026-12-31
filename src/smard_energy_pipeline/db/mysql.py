import os
from collections.abc import Sequence

import pymysql
from dotenv import load_dotenv

from smard_energy_pipeline.ingest.smard_client import EnergyMeasurement

load_dotenv()

UPSERT_SQL = """
INSERT INTO energy_measurements (ts_utc, filter_id, region, resolution, value)
VALUES (%s, %s, %s, %s, %s)
ON DUPLICATE KEY UPDATE value = VALUES(value);
"""


def get_connection() -> pymysql.Connection:
    return pymysql.connect(
        host=os.getenv("MYSQL_HOST", "localhost"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", ""),
        database=os.getenv("MYSQL_DATABASE", "smard_energy"),
        autocommit=False,
    )


def upsert_measurements(rows: Sequence[EnergyMeasurement]) -> int:
    if not rows:
        return 0

    payload = [
        (
            r.ts_utc.replace(tzinfo=None),  # MySQL DATETIME is naive UTC
            r.filter_id,
            r.region,
            r.resolution,
            r.value,
        )
        for r in rows
    ]

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.executemany(UPSERT_SQL, payload)
        conn.commit()

    return len(payload)
