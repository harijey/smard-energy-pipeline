# SMARD Energy Pipeline

![CI](https://github.com/harijey/smard-energy-pipeline/actions/workflows/ci.yml/badge.svg)

End-to-end data engineering pipeline that ingests hourly German electricity grid data from the **Bundesnetzagentur SMARD API**, stores it idempotently in **MySQL**, and visualizes load vs. renewable generation in **Streamlit**.

## Architecture

```text
SMARD API (JSON) ──▶ Python (httpx + Pydantic) ──▶ MySQL (smard_energy) ──▶ Streamlit + Plotly
```

- **Ingestion (`src/smard_energy_pipeline/ingest/smard_client.py`):** Fetches hourly time-series chunks for Total Grid Load (`410`), Solar PV (`4068`), Wind Onshore (`4067`), and Wind Offshore (`1225`) with UTC timestamp alignment.
- **Storage (`src/smard_energy_pipeline/db/mysql.py`):** Idempotent batch upserts (`ON DUPLICATE KEY UPDATE`) into `energy_measurements`.
- **Dashboard (`src/smard_energy_pipeline/app.py`):** Interactive Streamlit + Plotly view showing hourly load, stacked renewables, renewable share (%), and residual load.
- **CI (`.github/workflows/ci.yml`):** Automated `ruff` linting and formatting checks via GitHub Actions.

## Quickstart

### 1. Database Setup
Run in MySQL:
```sql
CREATE DATABASE IF NOT EXISTS smard_energy
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE smard_energy;

CREATE TABLE IF NOT EXISTS energy_measurements (
    ts_utc      DATETIME     NOT NULL,
    filter_id   INT          NOT NULL,
    region      VARCHAR(16)  NOT NULL,
    resolution  VARCHAR(16)  NOT NULL,
    value       DOUBLE,
    PRIMARY KEY (ts_utc, filter_id, region, resolution)
);
```

### 2. Environment Setup
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

Create a `.env` file in the project root:
```env
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_password_here
MYSQL_DATABASE=smard_energy
```

### 3. Run Pipeline & Dashboard
```powershell
# Fetch & upsert latest SMARD chunks
python -m smard_energy_pipeline.main

# Launch Streamlit dashboard
streamlit run src/smard_energy_pipeline/app.py
```

## Roadmap
- [x] Add MySQL analytics views (`sql/analytics.sql`) for renewable share and daily peak demand
- [x] Add `pytest` unit test suite (`tests/test_smard_client.py`) and re-enable in CI
- [x] Containerize with Docker Compose (MySQL + pipeline + dashboard)

## Dashboard Preview

![SMARD Energy Dashboard](docs/dashboard.png)