# Fase 6 - Informe de Análisis Exploratorio y Calidad de Datos (Hito v0.1)

**Fecha de generación UTC:** `2026-12-03T21:50:39.788797+00:00`

## 1. Resumen Ejecutivo de Disponibilidad Real
- **NASA POWER (Series diarias):** `15` estaciones auditadas, `142,455` registros diarios (`2000-01-01` a `2025-12-31`).
- **Duplicados estación-fecha en NASA POWER:** `0`.
- **Violaciones físicas detectadas:** Precipitación negativa = `0`, Humedad fuera de [0, 100] = `0`.

## 2. Estadísticas Descriptivas y Completitud - NASA POWER
| Variable | Completitud (%) | Media | Mediana | Desv. Est. | Mínimo | P95 | P99 | Máximo |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `T2M` | 100.0% | 12.335 | 11.42 | 3.33 | 5.98 | 22.39 | 24.33 | 27.52 |
| `T2M_MAX` | 100.0% | 17.791 | 16.94 | 3.567 | 10.15 | 27.57 | 32.36 | 36.39 |
| `T2M_MIN` | 100.0% | 8.309 | 7.55 | 3.434 | 0.77 | 17.8 | 19.59 | 21.74 |
| `PRECTOTCORR` | 100.0% | 3.983 | 2.45 | 5.082 | 0.0 | 12.74 | 22.26 | 251.04 |
| `RH2M` | 100.0% | 83.656 | 84.95 | 5.915 | 43.06 | 90.29 | 92.05 | 96.9 |
| `WS10M` | 100.0% | 2.889 | 2.51 | 1.439 | 0.45 | 5.79 | 7.21 | 10.57 |

## 3. Auditoría de Archivos Institucionales (INAMHI e IIGE)
| Archivo | Filas | Columnas | Nulos Globales (%) | Notas Espaciales / Estructura |
| :--- | :---: | :---: | :---: | :--- |
| `IIGE_Registro_Estaciones_2021.csv` | 9 | 16 | 0.0% | Estaciones en área de estudio: 0 |
| `inamhi-precipitacion-2019diciembre.csv` | 20588 | 18 | 7.87% | Estaciones en área de estudio: 0 |
| `inamhi-temperaturamaxima-2019diciembre.csv` | 134 | 18 | 34.37% | Estaciones en área de estudio: 0 |
| `inamhi-temperaturamedia-2019diciembre.csv` | 6498 | 18 | 8.77% | Estaciones en área de estudio: 0 |
| `inamhi-temperaturaminima-2019diciembre.csv` | 134 | 31 | 36.3% | Estaciones en área de estudio: 0 |

## 4. Auditoría Geoespacial (Copernicus DEM 30m) y Reanálisis (ERA5-Land)
### Modelos Digitales de Elevación (GeoTIFF)
- **`Copernicus_DSM_COG_10_S02_00_W079_00_DEM.tif`**: CRS `EPSG:4326`, dimensiones `3600x3600`, rango altitudinal **`684.9 m` a `6262.51 m`**.
- **`Copernicus_DSM_COG_10_S03_00_W079_00_DEM.tif`**: CRS `EPSG:4326`, dimensiones `3600x3600`, rango altitudinal **`308.0 m` a `5310.01 m`**.

### Archivos ERA5-Land (NetCDF)
- *Pendiente de descarga o sin archivos `.nc` en `data/raw/era5/` al momento de esta ejecución.*

## 5. Decisión Técnica para el Data Warehouse (Hito v0.1 -> Fase 7)
1. **Series continuas base (2000-2025):** Se aprueba la carga íntegra de las 15 series diarias de **NASA POWER** (`completeness = 100%`) como columna vertebral temporal sin vacíos para cálculo de SPI, anomalías y entrenamiento de modelos temporales.
2. **Observaciones terrestres (INAMHI 2019 e inventario IIGE):** Se cargan en tablas separadas con su `source_id` institucional para validación cruzada puntual y enriquecimiento del catálogo de estaciones en Tungurahua y Chimborazo.
3. **Relieve y Reanálisis:** Los tiles de **Copernicus DEM 30m** validan el gradiente andino hasta >6.200 m s.n.m. (Chimborazo) y pasan directamente a la Fase 9 (GIS) para cálculo de pendiente, orientación y cuencas.
4. **Figuras exploratorias generadas (`reports/eda_figures/`):** `01_precipitacion_mensual_provincias.png`, `02_tendencia_temperatura_anual.png`, `03_matriz_correlacion_clima.png`, `04_gradiente_altitudinal_temperatura.png`