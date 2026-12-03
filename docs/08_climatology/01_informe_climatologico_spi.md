# Fase 8 – Informe Estadístico, Climatológico e Índice SPI (Etapa III)

**Fecha de generación UTC:** `2026-12-03T22:35:52.909955+00:00`

## 1. Síntesis Climatológica Provincial (2000–2025)
| Provincia | Precipitación Anual Media (mm) | Temperatura Media (°C) | RX1day Máx (mm) | RX5day Máx (mm) | Racha Seca Máx CDD (días) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Chimborazo** | 1385.2 | 12.88 | 106.12 | 206.89 | 119 |
| **Tungurahua** | 1515.84 | 11.86 | 251.04 | 298.14 | 29 |

## 2. Pruebas de Tendencia No Paramétricas (Mann-Kendall y Pendiente de Sen)
| Estación | Provincia | Altitud (m) | Pendiente Temp (°C/año) | Tendencia Temperatura | Pendiente Lluvia (mm/año) | Tendencia Precipitación |
| :--- | :--- | :---: | :---: | :--- | :---: | :--- |
| `H0791` (RIO AMBATO EN PUENTE AGUILAN) | Tungurahua | 2540 | +0.0122 | Sin tendencia significativa | +24.16 | Aumento significativo (p<0.05) |
| `H0793` (RIO PATATE AJ CUTUCHI) | Tungurahua | 2150 | +0.0106 | Sin tendencia significativa | +27.71 | Aumento significativo (p<0.05) |
| `H0798` (RIO CHAMBO AJ PASTAZA) | Chimborazo | 1980 | +0.0106 | Sin tendencia significativa | +27.71 | Aumento significativo (p<0.05) |
| `M0029` (QUEROCHACA (UTA)) | Tungurahua | 2865 | +0.0106 | Sin tendencia significativa | +27.71 | Aumento significativo (p<0.05) |
| `M0030` (RIOBAMBA-ESPOCH) | Chimborazo | 2790 | +0.0106 | Sin tendencia significativa | +27.71 | Aumento significativo (p<0.05) |
| `M0126` (BANOS) | Tungurahua | 1840 | +0.0042 | Sin tendencia significativa | +80.52 | Aumento significativo (p<0.05) |
| `M0127` (PATATE) | Tungurahua | 2210 | +0.0106 | Sin tendencia significativa | +27.71 | Aumento significativo (p<0.05) |
| `M0128` (PILLARO) | Tungurahua | 2805 | +0.0122 | Sin tendencia significativa | +24.16 | Aumento significativo (p<0.05) |
| `M0131` (ALAUSI) | Chimborazo | 2350 | +0.0176 | Aumento significativo (p<0.05) | +23.50 | Aumento significativo (p<0.05) |
| `M0132` (GUASLAN) | Chimborazo | 2750 | +0.0106 | Sin tendencia significativa | +27.71 | Aumento significativo (p<0.05) |
| `M0258` (AMBATO-LA MAGDALENA) | Tungurahua | 2570 | +0.0106 | Sin tendencia significativa | +27.71 | Aumento significativo (p<0.05) |
| `M0374` (TISALEO) | Tungurahua | 3250 | +0.0106 | Sin tendencia significativa | +27.71 | Aumento significativo (p<0.05) |
| `M0396` (SAN JUAN-CHIMBORAZO) | Chimborazo | 3220 | +0.0106 | Sin tendencia significativa | +27.71 | Aumento significativo (p<0.05) |
| `M0402` (PALMIRA) | Chimborazo | 3240 | +0.0176 | Aumento significativo (p<0.05) | +23.50 | Aumento significativo (p<0.05) |
| `M0410` (CUMANDA) | Chimborazo | 310 | +0.0240 | Sin tendencia significativa | +9.94 | Sin tendencia significativa |

## 3. Eventos Extremos Detectados mediante SPI-3 (OMM)
### Top 5 Episodios Más Severos de Déficit Hídrico (Sequía)
| Estación | Provincia | Mes | Lluvia Mes (mm) | SPI-3 | Clasificación OMM |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `M0131` (ALAUSI) | Chimborazo | 2006-11 | 5.7 | **-3.922** | Sequía extrema |
| `M0402` (PALMIRA) | Chimborazo | 2006-11 | 5.7 | **-3.922** | Sequía extrema |
| `M0410` (CUMANDA) | Chimborazo | 2006-11 | 3.0 | **-3.693** | Sequía extrema |
| `H0793` (RIO PATATE AJ CUTUCHI) | Tungurahua | 2006-11 | 10.1 | **-3.644** | Sequía extrema |
| `H0798` (RIO CHAMBO AJ PASTAZA) | Chimborazo | 2006-11 | 10.1 | **-3.644** | Sequía extrema |

### Top 5 Episodios Más Severos de Exceso Pluviométrico (Riesgo de Inundación / Deslizamiento)
| Estación | Provincia | Mes | Lluvia Mes (mm) | SPI-3 | Clasificación OMM |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `M0410` (CUMANDA) | Chimborazo | 2023-09 | 14.3 | **+2.715** | Extremadamente húmedo |
| `M0410` (CUMANDA) | Chimborazo | 2021-01 | 393.2 | **+2.508** | Extremadamente húmedo |
| `H0791` (RIO AMBATO EN PUENTE AGUILAN) | Tungurahua | 2023-09 | 41.5 | **+2.278** | Extremadamente húmedo |
| `M0128` (PILLARO) | Tungurahua | 2023-09 | 41.5 | **+2.278** | Extremadamente húmedo |
| `H0791` (RIO AMBATO EN PUENTE AGUILAN) | Tungurahua | 2025-08 | 74.1 | **+2.211** | Extremadamente húmedo |

## 4. Tablas Analíticas Persistidas para ML y GIS (Fases 9 a 12)
- `analytics_monthly_spi`: Series mensuales con anomalías térmicas/pluviométricas y `SPI-1`, `SPI-3`, `SPI-6`, `SPI-12`.
- `analytics_annual_extremes`: Índices anuales ETCCDI (`RX1day`, `RX5day`, `R10mm`, `R20mm`, `CDD`, `CWD`, `TXx`, `TNn`).
- `analytics_station_trends`: Resultados estadísticos Mann-Kendall y pendientes de Sen por estación.
- **Figuras científicas (`reports/phase8_climate_figures/`):** `01_evolucion_spi3_spi12_provincias.png`, `02_anomalias_termicas_anuales.png`, `03_extremos_rx5day_estaciones.png`, `04_rachas_secas_cdd_provincias.png`