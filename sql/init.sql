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
