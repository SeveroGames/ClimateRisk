-- ============================================================================
-- ClimateRisk Data Warehouse - Modelo Dimensional + PostGIS (EPSG:4326)
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS postgis;

-- 1. DIMENSIÓN UBICACIÓN POLÍTICO-ADMINISTRATIVA
CREATE TABLE IF NOT EXISTS dim_location (
    location_id SERIAL PRIMARY KEY,
    dpa_province_code VARCHAR(4) NOT NULL,
    province_name VARCHAR(80) NOT NULL,
    canton_name VARCHAR(100) NOT NULL,
    region VARCHAR(50) DEFAULT 'Sierra Centro',
    UNIQUE (province_name, canton_name)
);

-- 2. DIMENSIÓN TIEMPO (CALENDARIO)
CREATE TABLE IF NOT EXISTS dim_date (
    date_id INTEGER PRIMARY KEY, -- Formato YYYYMMDD
    full_date DATE NOT NULL UNIQUE,
    year SMALLINT NOT NULL,
    month SMALLINT NOT NULL CHECK (month BETWEEN 1 AND 12),
    day SMALLINT NOT NULL CHECK (day BETWEEN 1 AND 31),
    quarter SMALLINT NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    day_of_year SMALLINT NOT NULL CHECK (day_of_year BETWEEN 1 AND 366),
    season_ec VARCHAR(30) NOT NULL
);

-- 3. DIMENSIÓN FUENTE DE DATOS (TRAZABILIDAD FAIR)
CREATE TABLE IF NOT EXISTS dim_source (
    source_id SERIAL PRIMARY KEY,
    source_code VARCHAR(40) NOT NULL UNIQUE,
    institution VARCHAR(120) NOT NULL,
    dataset_name VARCHAR(150) NOT NULL,
    spatial_resolution VARCHAR(60),
    license_type VARCHAR(100),
    is_gridded BOOLEAN NOT NULL DEFAULT FALSE
);

-- 4. DIMENSIÓN VARIABLE HIDROMETEOROLÓGICA
CREATE TABLE IF NOT EXISTS dim_variable (
    variable_id SERIAL PRIMARY KEY,
    variable_code VARCHAR(40) NOT NULL UNIQUE,
    canonical_name VARCHAR(100) NOT NULL,
    domain VARCHAR(40) NOT NULL,
    unit_si VARCHAR(20) NOT NULL,
    min_valid DOUBLE PRECISION,
    max_valid DOUBLE PRECISION
);

-- 5. DIMENSIÓN ESTACIÓN / PUNTO DE MONITOREO (ESPACIAL POSTGIS)
CREATE TABLE IF NOT EXISTS dim_station (
    station_id SERIAL PRIMARY KEY,
    station_code VARCHAR(40) NOT NULL UNIQUE,
    station_name VARCHAR(150) NOT NULL,
    station_type VARCHAR(40) NOT NULL, -- Meteorológica / Hidrológica
    location_id INTEGER REFERENCES dim_location(location_id),
    primary_source_id INTEGER REFERENCES dim_source(source_id),
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    elevation_m DOUBLE PRECISION,
    geom GEOMETRY(Point, 4326) NOT NULL,
    status VARCHAR(40) DEFAULT 'Activa'
);

CREATE INDEX IF NOT EXISTS idx_dim_station_geom ON dim_station USING GIST (geom);

-- 6. AUDITORÍA DE EJECUCIONES ETL
CREATE TABLE IF NOT EXISTS etl_execution (
    execution_id VARCHAR(40) PRIMARY KEY,
    pipeline_name VARCHAR(100) NOT NULL,
    started_at_utc TIMESTAMPTZ NOT NULL,
    finished_at_utc TIMESTAMPTZ,
    status VARCHAR(20) NOT NULL CHECK (status IN ('RUNNING', 'SUCCESS', 'WARNING', 'FAILED')),
    records_extracted INTEGER DEFAULT 0,
    records_loaded INTEGER DEFAULT 0,
    records_rejected INTEGER DEFAULT 0,
    notes TEXT
);

-- 7. REPORTES DE CALIDAD DE DATOS POR CARGA
CREATE TABLE IF NOT EXISTS data_quality_report (
    report_id SERIAL PRIMARY KEY,
    execution_id VARCHAR(40) REFERENCES etl_execution(execution_id),
    source_code VARCHAR(40) NOT NULL,
    file_name VARCHAR(200) NOT NULL,
    file_sha256 VARCHAR(64) NOT NULL,
    completeness_pct NUMERIC(5,2),
    duplicates_removed INTEGER DEFAULT 0,
    out_of_range_rejected INTEGER DEFAULT 0,
    created_at_utc TIMESTAMPTZ DEFAULT NOW()
);

-- 8. TABLA DE HECHOS: OBSERVACIONES CLIMÁTICAS
CREATE TABLE IF NOT EXISTS fact_climate_observation (
    observation_id BIGSERIAL PRIMARY KEY,
    date_id INTEGER NOT NULL REFERENCES dim_date(date_id),
    station_id INTEGER NOT NULL REFERENCES dim_station(station_id),
    source_id INTEGER NOT NULL REFERENCES dim_source(source_id),
    variable_id INTEGER NOT NULL REFERENCES dim_variable(variable_id),
    execution_id VARCHAR(40) NOT NULL REFERENCES etl_execution(execution_id),
    value DOUBLE PRECISION NOT NULL,
    quality_flag VARCHAR(20) NOT NULL DEFAULT 'VALID',
    source_file_sha256 VARCHAR(64) NOT NULL,
    UNIQUE (date_id, station_id, source_id, variable_id)
);

CREATE INDEX IF NOT EXISTS idx_fact_climate_station_date ON fact_climate_observation (station_id, date_id);
CREATE INDEX IF NOT EXISTS idx_fact_climate_var_date ON fact_climate_observation (variable_id, date_id);

-- 9. TABLA DE HECHOS: OBSERVACIONES HIDROLÓGICAS
CREATE TABLE IF NOT EXISTS fact_hydrological_observation (
    hydro_id BIGSERIAL PRIMARY KEY,
    date_id INTEGER NOT NULL REFERENCES dim_date(date_id),
    station_id INTEGER NOT NULL REFERENCES dim_station(station_id),
    source_id INTEGER NOT NULL REFERENCES dim_source(source_id),
    execution_id VARCHAR(40) NOT NULL REFERENCES etl_execution(execution_id),
    river_level_m DOUBLE PRECISION,
    discharge_m3s DOUBLE PRECISION,
    quality_flag VARCHAR(20) NOT NULL DEFAULT 'VALID',
    UNIQUE (date_id, station_id, source_id)
);

-- 10. TABLA DE HECHOS: EVENTOS AMBIENTALES HISTÓRICOS
CREATE TABLE IF NOT EXISTS fact_environmental_event (
    event_id BIGSERIAL PRIMARY KEY,
    date_id INTEGER REFERENCES dim_date(date_id),
    location_id INTEGER REFERENCES dim_location(location_id),
    source_id INTEGER REFERENCES dim_source(source_id),
    event_type VARCHAR(60) NOT NULL,
    severity VARCHAR(40),
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    geom GEOMETRY(Point, 4326),
    description TEXT
);

CREATE INDEX IF NOT EXISTS idx_fact_event_geom ON fact_environmental_event USING GIST (geom);