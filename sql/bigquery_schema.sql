-- BigQuery GIS Schema for AfetTelsiz / EvacDispatch ADK
-- Run with: bq query --use_legacy_sql=false < sql/bigquery_schema.sql

CREATE SCHEMA IF NOT EXISTS `evac_dispatch`
OPTIONS (location = 'EU');

CREATE TABLE IF NOT EXISTS `evac_dispatch.evac_shelters` (
  shelter_id STRING NOT NULL,
  name STRING NOT NULL,
  district STRING NOT NULL,
  location GEOGRAPHY NOT NULL,
  capacity INT64 NOT NULL,
  accessible BOOL NOT NULL,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP()
);

CREATE TABLE IF NOT EXISTS `evac_dispatch.evac_vehicles` (
  vehicle_id STRING NOT NULL,
  plate STRING NOT NULL,
  status STRING NOT NULL, -- DURAKTAYIM | BOS | DOLU
  location GEOGRAPHY NOT NULL,
  seat_capacity INT64 NOT NULL,
  wheelchair_accessible BOOL NOT NULL,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP()
);

CREATE TABLE IF NOT EXISTS `evac_dispatch.evac_incidents` (
  incident_id STRING NOT NULL,
  priority STRING NOT NULL, -- P1_LIFE_THREAT | P2_VULNERABLE_EVAC | P3_GENERAL_EVAC
  people_count INT64 NOT NULL,
  report_text STRING NOT NULL,
  location GEOGRAPHY NOT NULL,
  assigned_shelter_id STRING,
  assigned_vehicle_id STRING,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP()
);

-- Synthetic sample shelters (Istanbul)
INSERT INTO `evac_dispatch.evac_shelters` (shelter_id, name, district, location, capacity, accessible)
VALUES
  ('SH-IST-001', 'Taksim Gezi Parki Toplanma Alani', 'Beyoglu', ST_GEOGPOINT(28.9870, 41.0383), 3500, TRUE),
  ('SH-IST-002', 'Kadikoy Yogurtcu Parki Toplanma Alani', 'Kadikoy', ST_GEOGPOINT(29.0372, 40.9855), 2800, TRUE),
  ('SH-IST-003', 'Besiktas Abbasaga Parki Toplanma Alani', 'Besiktas', ST_GEOGPOINT(29.0079, 41.0468), 1900, TRUE),
  ('SH-IST-004', 'Macka Demokrasi Parki Toplanma Alani', 'Sisli', ST_GEOGPOINT(28.9942, 41.0445), 4200, TRUE),
  ('SH-IST-005', 'Uskudar Meydani Acik Alan', 'Uskudar', ST_GEOGPOINT(29.0155, 41.0260), 2200, FALSE);

-- Synthetic sample vehicles
INSERT INTO `evac_dispatch.evac_vehicles` (vehicle_id, plate, status, location, seat_capacity, wheelchair_accessible)
VALUES
  ('drv-1', '34 TKS 101', 'DURAKTAYIM', ST_GEOGPOINT(28.9850, 41.0369), 4, FALSE),
  ('drv-2', '34 TKS 102', 'BOS', ST_GEOGPOINT(29.0292, 40.9901), 4, TRUE),
  ('drv-3', '34 TKS 103', 'BOS', ST_GEOGPOINT(29.0077, 41.0422), 6, TRUE);
