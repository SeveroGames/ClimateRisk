# Fase 9 – Informe de Análisis Geoespacial y Teledetección (Fin Etapa III)

**Fecha de generación UTC:** `2026-12-05T21:08:57.311249+00:00`

## 1. Resumen del Modelo Digital de Elevación Recortado (Copernicus DEM 30m)
- **Dimensiones de matriz recortada:** `3600 columnas x 5581 filas` (CRS `EPSG:4326`).
- **Rango altitudinal del área de estudio:** `612.0 m` a `6262.5 m s.n.m.` (media `2887.1 m`).
- **Pendiente media del territorio:** `20.95°` (percentil 90 = `37.40°`, máximo = `78.49°`).
- **Celdas generadas en malla territorial (~2.5 km):** `3,200` celdas con geometría PostGIS.

## 2. Caracterización Morfométrica de las Estaciones de Monitoreo
| Estación | Provincia | Altitud Reportada (m) | Altitud DEM 30m (m) | Pendiente 500m (°) | TPI | Unidad Geomorfológica |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| `H0791` (RIO AMBATO EN PUENTE AGUILAN) | Tungurahua | 2540 | 2583.44 | 8.74° | -5.75 | Ladera moderada / Altiplano interandino |
| `H0793` (RIO PATATE AJ CUTUCHI) | Tungurahua | 2150 | 2191.02 | 5.76° | -7.06 | Ladera moderada / Altiplano interandino |
| `H0798` (RIO CHAMBO AJ PASTAZA) | Chimborazo | 1980 | 3105.65 | 13.63° | -1.62 | Ladera moderada / Altiplano interandino |
| `M0029` (QUEROCHACA (UTA)) | Tungurahua | 2865 | 2780.01 | 17.31° | -51.64 | Ladera moderada / Altiplano interandino |
| `M0030` (RIOBAMBA-ESPOCH) | Chimborazo | 2790 | 2823.16 | 1.58° | 0.06 | Ladera moderada / Altiplano interandino |
| `M0126` (BANOS) | Tungurahua | 1840 | 1811.21 | 6.29° | 1.3 | Ladera moderada / Altiplano interandino |
| `M0127` (PATATE) | Tungurahua | 2210 | 2177.3 | 7.06° | -8.58 | Fondo de valle / Llanura fluvial |
| `M0128` (PILLARO) | Tungurahua | 2805 | 2805.86 | 3.8° | 0.59 | Ladera moderada / Altiplano interandino |
| `M0131` (ALAUSI) | Chimborazo | 2350 | 2357.41 | 8.4° | 6.37 | Ladera moderada / Altiplano interandino |
| `M0132` (GUASLAN) | Chimborazo | 2750 | 2619.29 | 19.45° | -12.02 | Ladera moderada / Altiplano interandino |
| `M0258` (AMBATO-LA MAGDALENA) | Tungurahua | 2570 | 2692.9 | 2.7° | 4.23 | Ladera moderada / Altiplano interandino |
| `M0374` (TISALEO) | Tungurahua | 3250 | 3232.72 | 7.54° | -8.33 | Fondo de valle / Llanura fluvial |
| `M0396` (SAN JUAN-CHIMBORAZO) | Chimborazo | 3220 | 3229.76 | 6.4° | -5.22 | Ladera moderada / Altiplano interandino |
| `M0402` (PALMIRA) | Chimborazo | 3240 | 3254.39 | 9.09° | 8.05 | Ladera moderada / Altiplano interandino |
| `M0410` (CUMANDA) | Chimborazo | 310 | nan | nan° | nan | Ladera moderada / Altiplano interandino |

## 3. Entregables Geoespaciales Persistidos para Modelado ML (Etapa IV)
- **Rasters GeoTIFF (`data/processed/gis/`):** `dem_clipped_30m.tif`, `slope_deg_30m.tif`, `aspect_deg_30m.tif`, `tpi_30m.tif`.
- **GeoPackage listo para QGIS (`data/processed/gis/climaterisk_territorial_grid.gpkg`):** Capas vectoriales `territorial_grid` y `stations_terrain`.
- **Tablas PostGIS (`climaterisk_dw`):** `gis_station_terrain` y `gis_territorial_grid` con índices espaciales `GIST`.
- **Cartografía generada (`reports/phase9_gis_maps/`):** `01_mapa_elevacion_dem30m_estaciones.png`, `02_mapa_pendientes_30m.png`, `03_susceptibilidad_deslizamientos_malla.png`, `04_susceptibilidad_inundaciones_malla.png`