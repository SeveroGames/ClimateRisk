# Fase 10 – Catálogo de Ingeniería de Características para ML (Etapa IV)

**Fecha de generación UTC:** `2026-12-05T21:21:41.612533+00:00`

## 1. Resumen de Partición Temporal Estricta (Sin Fuga de Datos)
| Partición | Período | Filas Totales | Tasa Lluvia Intensa (>=10mm) | Tasa Exceso 3d (>=25mm) | Tasa Alerta Compuesta 3d |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Train** | 2000–2021 | 109,956 | 8.56% | 9.74% | 11.09% |
| **Validation** | 2022–2023 | 10,220 | 12.79% | 14.71% | 16.84% |
| **Test** | 2024–2025 | 10,192 | 13.34% | 16.94% | 18.46% |

## 2. Diccionario de Variables Predictoras (42 Features)
| Feature | Grupo Funcional | Media (Train) | Desv. Est. (Train) | Mínimo | Máximo |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `precip_mm` | Meteorología Base / Termodinámica | 3.8806 | 4.6175 | 0.0 | 251.04 |
| `rel_humidity` | Meteorología Base / Termodinámica | 84.248 | 4.366 | 55.17 | 96.9 |
| `temp_max` | Meteorología Base / Termodinámica | 16.9835 | 1.6421 | 10.15 | 27.66 |
| `temp_mean` | Meteorología Base / Termodinámica | 11.5478 | 1.6809 | 5.98 | 20.26 |
| `temp_min` | Meteorología Base / Termodinámica | 7.5495 | 2.1473 | 0.77 | 17.54 |
| `wind_speed` | Meteorología Base / Termodinámica | 2.8845 | 1.4884 | 0.45 | 10.57 |
| `dem_elevation_m` | Morfometría del Terreno (DEM 30m) | 2690.2943 | 424.8999 | 1811.21 | 3254.39 |
| `slope_mean_500m_deg` | Morfometría del Terreno (DEM 30m) | 8.4107 | 4.9825 | 1.58 | 19.45 |
| `aspect_deg` | Morfometría del Terreno (DEM 30m) | 131.8307 | 76.4087 | 49.15 | 285.54 |
| `tpi_value` | Morfometría del Terreno (DEM 30m) | -5.6871 | 13.9885 | -51.64 | 8.05 |
| `prev_month_spi_1` | Estado Climático Mensual (SPI / Anomalías) | -0.0943 | 1.0152 | -3.549 | 2.572 |
| `prev_month_spi_3` | Estado Climático Mensual (SPI / Anomalías) | -0.1246 | 1.0161 | -3.922 | 1.973 |
| `prev_month_spi_6` | Estado Climático Mensual (SPI / Anomalías) | -0.1407 | 1.0028 | -4.004 | 1.393 |
| `prev_month_temp_anom_c` | Estado Climático Mensual (SPI / Anomalías) | -0.0116 | 0.4785 | -1.218 | 2.417 |
| `prev_month_precip_anom_pct` | Estado Climático Mensual (SPI / Anomalías) | -4.9635 | 39.8404 | -95.85 | 157.24 |
| `sin_doy` | Estacionalidad Cíclica | -0.0148 | 0.7069 | -1.0 | 1.0 |
| `cos_doy` | Estacionalidad Cíclica | 0.0001 | 0.7072 | -1.0 | 1.0 |
| `sin_month` | Estacionalidad Cíclica | -0.0192 | 0.7055 | -1.0 | 1.0 |
| `cos_month` | Estacionalidad Cíclica | 0.0018 | 0.7084 | -1.0 | 1.0 |
| `temp_range_dtr` | Meteorología Base / Termodinámica | 9.4339 | 1.9097 | 2.18 | 17.73 |
| `vapor_pressure_deficit_proxy` | Meteorología Base / Termodinámica | 18.1657 | 5.7897 | 2.9674 | 87.6941 |
| `precip_lag_1d` | Rezagos Temporales (Lags) | 3.8804 | 4.6176 | 0.0 | 251.04 |
| `precip_lag_2d` | Rezagos Temporales (Lags) | 3.88 | 4.6177 | 0.0 | 251.04 |
| `precip_lag_3d` | Rezagos Temporales (Lags) | 3.8782 | 4.616 | 0.0 | 251.04 |
| `temp_mean_lag_1d` | Rezagos Temporales (Lags) | 11.5475 | 1.6809 | 5.98 | 20.26 |
| `rel_humidity_lag_1d` | Rezagos Temporales (Lags) | 84.2479 | 4.3659 | 55.17 | 96.9 |
| `wind_speed_lag_1d` | Rezagos Temporales (Lags) | 2.8847 | 1.4885 | 0.45 | 10.57 |
| `precip_roll_sum_3d` | Memoria Hidrológica / Ventanas Móviles | 11.6409 | 10.186 | 0.0 | 274.29 |
| `precip_roll_max_3d` | Memoria Hidrológica / Ventanas Móviles | 6.5796 | 6.052 | 0.0 | 251.04 |
| `precip_roll_sum_7d` | Memoria Hidrológica / Ventanas Móviles | 27.153 | 18.9273 | 0.0 | 308.18 |
| `precip_roll_max_7d` | Memoria Hidrológica / Ventanas Móviles | 9.4708 | 7.2179 | 0.0 | 251.04 |
| `precip_roll_sum_14d` | Memoria Hidrológica / Ventanas Móviles | 54.2929 | 32.4969 | 0.0 | 416.74 |
| `precip_roll_max_14d` | Memoria Hidrológica / Ventanas Móviles | 12.2723 | 8.2108 | 0.0 | 251.04 |
| `precip_roll_sum_30d` | Memoria Hidrológica / Ventanas Móviles | 116.2393 | 61.2217 | 2.15 | 611.89 |
| `precip_roll_max_30d` | Memoria Hidrológica / Ventanas Móviles | 15.7673 | 9.455 | 0.59 | 251.04 |
| `temp_mean_roll_7d` | Memoria Hidrológica / Ventanas Móviles | 11.5471 | 1.6056 | 7.9786 | 19.54 |
| `temp_range_roll_7d` | Memoria Hidrológica / Ventanas Móviles | 9.4342 | 1.3499 | 3.9343 | 14.2429 |
| `rel_humidity_roll_7d` | Memoria Hidrológica / Ventanas Móviles | 84.2477 | 3.6752 | 65.9129 | 92.3657 |
| `antecedent_precip_index_k85` | Memoria Hidrológica / Ventanas Móviles | 25.8548 | 15.6705 | 0.162 | 306.3656 |
| `interact_slope_x_precip7d` | Interacciones Físicas Clima × Relieve | 5.0508 | 4.9235 | 0.0 | 69.6958 |
| `interact_valley_x_precip3d` | Interacciones Físicas Clima × Relieve | 4.0712 | 10.2776 | 0.0 | 270.4903 |
| `interact_elev_x_temp` | Interacciones Físicas Clima × Relieve | 30.7333 | 4.6919 | 13.521 | 45.8218 |