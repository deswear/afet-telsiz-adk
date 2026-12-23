-- BigQuery GIS Schema for AfetTelsiz / EvacDispatch ADK
-- Run with: bq query --project_id=gen-lang-client-0887542530 --use_legacy_sql=false < sql/bigquery_schema.sql

CREATE SCHEMA IF NOT EXISTS `evac_dispatch`
OPTIONS (location = 'EU');

CREATE OR REPLACE TABLE `evac_dispatch.evac_shelters` (
  shelter_id STRING NOT NULL,
  name STRING NOT NULL,
  district STRING NOT NULL,
  side STRING NOT NULL, -- 'europe' | 'anatolia'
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

-- 12 real Istanbul AFAD/IBB assembly parks (European & Anatolian shores)
INSERT INTO `evac_dispatch.evac_shelters` (shelter_id, name, district, side, location, capacity, accessible)
VALUES
  ('SH-IST-001', 'Taksim Gezi Parkı Toplanma Alanı', 'Beyoğlu', 'europe', ST_GEOGPOINT(28.9870, 41.0383), 3500, TRUE),
  ('SH-IST-002', 'Kadıköy Yoğurtçu Parkı Toplanma Alanı', 'Kadıköy', 'anatolia', ST_GEOGPOINT(29.0372, 40.9855), 2800, TRUE),
  ('SH-IST-003', 'Beşiktaş Abbasağa Parkı Toplanma Alanı', 'Beşiktaş', 'europe', ST_GEOGPOINT(29.0079, 41.0468), 1900, TRUE),
  ('SH-IST-004', 'Maçka Demokrasi Parkı Toplanma Alanı', 'Şişli', 'europe', ST_GEOGPOINT(28.9942, 41.0445), 4200, TRUE),
  ('SH-IST-005', 'Üsküdar Meydanı Açık Alan', 'Üsküdar', 'anatolia', ST_GEOGPOINT(29.0155, 41.0260), 2200, FALSE),
  ('SH-IST-006', 'Üsküdar Fethi Paşa Korusu Toplanma Alanı', 'Üsküdar', 'anatolia', ST_GEOGPOINT(29.0248, 41.0312), 2400, TRUE),
  ('SH-IST-007', 'Gülhane Parkı Toplanma Alanı', 'Fatih', 'europe', ST_GEOGPOINT(28.9815, 41.0128), 5200, TRUE),
  ('SH-IST-008', 'Yıldız Parkı Toplanma Alanı', 'Beşiktaş', 'europe', ST_GEOGPOINT(29.0150, 41.0489), 6500, TRUE),
  ('SH-IST-009', 'Bebek Parkı Toplanma Alanı', 'Beşiktaş', 'europe', ST_GEOGPOINT(29.0439, 41.0764), 1600, TRUE),
  ('SH-IST-010', 'Göztepe 60. Yıl Parkı Toplanma Alanı', 'Kadıköy', 'anatolia', ST_GEOGPOINT(29.0598, 40.9682), 4800, TRUE),
  ('SH-IST-011', 'Fenerbahçe Parkı Toplanma Alanı', 'Kadıköy', 'anatolia', ST_GEOGPOINT(29.0358, 40.9680), 4100, TRUE),
  ('SH-IST-012', 'Nakkaştepe Millet Bahçesi Toplanma Alanı', 'Üsküdar', 'anatolia', ST_GEOGPOINT(29.0422, 41.0332), 3600, TRUE);
