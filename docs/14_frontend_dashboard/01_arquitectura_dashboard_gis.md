# Fase 14 – Arquitectura del Dashboard Geoespacial Interactivo (React + Vite + Leaflet)

- **Stack Frontend:** React + Vite, Leaflet (capas GeoJSON EPSG:4326), Recharts y Lucide Icons.
- **Módulos implementados:**
  - `RiskMap`: Visualización interactiva de las 15 estaciones PostGIS y malla de susceptibilidad topográfica-pluviométrica (deslizamientos e inundaciones).
  - `SpiChart`: Serie mensual combinada de precipitación (mm) e índices `SPI-3` y `SPI-12`.
  - `ScenarioSimulator`: Simulación *What-If* en tiempo real conectada a `POST /api/v1/predict/simulate` con alertas semafóricas (`VERDE`, `AMARILLO`, `NARANJA`, `ROJO`).
  - `ShapPanel`: Ranking físico global SHAP y métricas de desempeño en Test (`2024–2025`).