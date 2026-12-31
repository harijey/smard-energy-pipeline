USE smard_energy;

-- 1. Hourly pivoted grid balance (load vs. renewables)
CREATE OR REPLACE VIEW vw_hourly_grid_balance AS
SELECT
    ts_utc,
    region,
    resolution,
    MAX(CASE WHEN filter_id = 410  THEN value END) AS total_load_mwh,
    MAX(CASE WHEN filter_id = 4068 THEN value END) AS solar_mwh,
    MAX(CASE WHEN filter_id = 4067 THEN value END) AS wind_onshore_mwh,
    MAX(CASE WHEN filter_id = 1225 THEN value END) AS wind_offshore_mwh,
    COALESCE(MAX(CASE WHEN filter_id = 4068 THEN value END), 0)
        + COALESCE(MAX(CASE WHEN filter_id = 4067 THEN value END), 0)
        + COALESCE(MAX(CASE WHEN filter_id = 1225 THEN value END), 0) AS total_renewables_mwh,
    MAX(CASE WHEN filter_id = 410 THEN value END)
        - (
            COALESCE(MAX(CASE WHEN filter_id = 4068 THEN value END), 0)
            + COALESCE(MAX(CASE WHEN filter_id = 4067 THEN value END), 0)
            + COALESCE(MAX(CASE WHEN filter_id = 1225 THEN value END), 0)
        ) AS residual_load_mwh,
    CASE
        WHEN MAX(CASE WHEN filter_id = 410 THEN value END) > 0 THEN
            ROUND(
                (
                    COALESCE(MAX(CASE WHEN filter_id = 4068 THEN value END), 0)
                    + COALESCE(MAX(CASE WHEN filter_id = 4067 THEN value END), 0)
                    + COALESCE(MAX(CASE WHEN filter_id = 1225 THEN value END), 0)
                ) / MAX(CASE WHEN filter_id = 410 THEN value END) * 100,
                2
            )
        ELSE NULL
    END AS renewable_share_pct
FROM energy_measurements
WHERE filter_id IN (410, 4068, 4067, 1225)
GROUP BY ts_utc, region, resolution;


-- 2. Daily summary: peak load, total generation, and average renewable share
CREATE OR REPLACE VIEW vw_daily_grid_summary AS
SELECT
    DATE(ts_utc) AS grid_date,
    region,
    COUNT(*) AS hours_recorded,
    ROUND(SUM(total_load_mwh), 2) AS total_load_mwh,
    ROUND(MAX(total_load_mwh), 2) AS peak_load_mwh,
    ROUND(SUM(solar_mwh), 2) AS total_solar_mwh,
    ROUND(SUM(wind_onshore_mwh), 2) AS total_wind_onshore_mwh,
    ROUND(SUM(wind_offshore_mwh), 2) AS total_wind_offshore_mwh,
    ROUND(SUM(total_renewables_mwh), 2) AS total_renewables_mwh,
    ROUND(AVG(renewable_share_pct), 2) AS avg_renewable_share_pct,
    ROUND(
        CASE
            WHEN SUM(total_load_mwh) > 0 THEN SUM(total_renewables_mwh) / SUM(total_load_mwh) * 100
            ELSE NULL
        END,
        2
    ) AS weighted_renewable_share_pct
FROM vw_hourly_grid_balance
GROUP BY DATE(ts_utc), region;


-- 3. Daily peak demand hour (window function to isolate the exact peak timestamp)
CREATE OR REPLACE VIEW vw_daily_peak_demand AS
WITH ranked_hours AS (
    SELECT
        DATE(ts_utc) AS grid_date,
        ts_utc AS peak_ts_utc,
        region,
        total_load_mwh,
        total_renewables_mwh,
        renewable_share_pct,
        ROW_NUMBER() OVER (
            PARTITION BY DATE(ts_utc), region
            ORDER BY total_load_mwh DESC, ts_utc ASC
        ) AS rn
    FROM vw_hourly_grid_balance
    WHERE total_load_mwh IS NOT NULL
)
SELECT
    grid_date,
    region,
    peak_ts_utc,
    total_load_mwh AS peak_load_mwh,
    total_renewables_mwh AS renewables_at_peak_mwh,
    renewable_share_pct AS renewable_share_at_peak_pct
FROM ranked_hours
WHERE rn = 1;