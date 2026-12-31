$readme = @'
# SMARD Energy Pipeline

![CI](https://github.com/harijey/smard-energy-pipeline/actions/workflows/ci.yml/badge.svg)

End-to-end data engineering pipeline that ingests hourly German electricity grid data from the **Bundesnetzagentur SMARD API**, stores it idempotently in **MySQL**, and visualizes load vs. renewable generation in **Streamlit**.

## Architecture

```text
SMARD API (JSON) ──▶ Python (httpx + Pydantic) ──▶ MySQL (smard_energy) ──▶ Streamlit + Plotly