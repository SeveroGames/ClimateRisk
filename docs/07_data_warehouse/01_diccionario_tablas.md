# Fase 7 – Diccionario de Tablas y Arquitectura del Data Warehouse

## 1. Esquema Dimensional (Esquema Estrella / Copo de Nieve)
- **Motor:** PostgreSQL + PostGIS (`EPSG:4326` WGS 84).
- **Respaldo analítico:** Apache Parquet en `data/processed/dw_tables/`.

| Tabla | Tipo | Clave Primaria | Descripción y Trazabilidad |
| :--- | :--- | :--- | :--- |
| `dim_location` | Dimensión | `location_id` | Cantones oficiales (DPA) de Tungurahua (18) y Chimborazo (06). |
| `dim_date` | Dimensión | `date_id` (`YYYYMMDD`) | Calendario diario (2000–2026) con trimestre, día juliano y estacionalidad ecuatoriana. |
| `dim_source` | Dimensión | `source_id` | Catálogo de instituciones (`INAMHI`, `NASA_POWER`, `COPERNICUS_ERA5`, `IIGE`) y resolución espacial. |
| `dim_variable` | Dimensión | `variable_id` | Variables hidrometeorológicas con unidad SI y umbrales físicos válidos. |
| `dim_station` | Dimensión Espacial | `station_id` | Estaciones con coordenadas, altitud e índice espacial `GIST` sobre `geom GEOMETRY(Point, 4326)`. |
| `fact_climate_observation` | Hechos | `observation_id` | Series diarias validadas vinculadas a `execution_id` y `source_file_sha256`. |
| `fact_hydrological_observation` | Hechos | `hydro_id` | Registros hidrométricos de nivel de río (m) y caudal (m³/s). |
| `fact_environmental_event` | Hechos Espaciales | `event_id` | Inventario georreferenciado de deslizamientos, inundaciones y sequías históricas. |
| `etl_execution` | Auditoría | `execution_id` | Bitácora de ejecuciones ETL con conteos de extracción, carga y rechazo. |
| `data_quality_report` | Auditoría | `report_id` | Métricas de completitud (%) y huella SHA-256 por cada archivo ingestado. |