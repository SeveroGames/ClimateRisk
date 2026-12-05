# Fase 13 – Especificación del Backend y API REST (FastAPI)

- **Framework:** FastAPI + Uvicorn + SQLAlchemy + Pydantic v2.
- **Base URL local:** `http://127.0.0.1:8000/api/v1` | **Swagger UI:** `/docs`.
- **Endpoints implementados:**
  - `GET /health`: Estado de PostgreSQL + PostGIS y modelos `.joblib`.
  - `GET /stations` y `GET /stations/geojson`: Catálogo georreferenciado con morfometría DEM 30m, tendencias Mann-Kendall y métricas de error Test.
  - `GET /stations/{station_code}/climate-history`: Series mensuales con anomalías e índice `SPI-1/3/6/12`.
  - `GET /gis/territorial-grid/geojson`: Malla espacial de susceptibilidad a deslizamientos e inundaciones.
  - `GET /models/overview`: Model Registry, benchmarks comparativos y ranking SHAP.
  - `GET /predict/station/{station_code}` y `POST /predict/simulate`: Inferencia en tiempo real de precipitación a 3 días y nivel de alerta compuesta (`VERDE`, `AMARILLO`, `NARANJA`, `ROJO`).