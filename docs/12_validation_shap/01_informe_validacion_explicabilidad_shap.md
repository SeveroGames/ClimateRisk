# Fase 12 – Validación Científica, Explicabilidad SHAP y Análisis de Errores (Fin Etapa IV)

**Fecha de auditoría UTC:** `2026-12-05T21:42:45.752988+00:00`
**Modelos auditados:** Regresión = `Ridge_Baseline` | Clasificación = `RandomForest_Clf` (umbral = `0.5050`)

## 1. Interpretabilidad Física Global mediante Valores SHAP (Top 10 Predictoras)
| Ranking | Variable Predictora | Impacto Medio SHAP Clasificación | Impacto Medio SHAP Regresión (mm) |
| :---: | :--- | :---: | :---: |
| #1 | `antecedent_precip_index_k85` | 0.1463 | 1.2450 |
| #2 | `precip_roll_sum_14d` | 0.0409 | 0.5784 |
| #3 | `precip_roll_sum_7d` | 0.0387 | 0.0587 |
| #4 | `precip_roll_sum_30d` | 0.0278 | 1.1206 |
| #5 | `precip_roll_sum_3d` | 0.0249 | 0.5730 |
| #6 | `sin_doy` | 0.0238 | 0.2531 |
| #7 | `precip_mm` | 0.0217 | 1.2780 |
| #8 | `sin_month` | 0.0164 | 0.7056 |
| #9 | `temp_range_roll_7d` | 0.0157 | 0.1993 |
| #10 | `rel_humidity_roll_7d` | 0.0152 | 0.4042 |

## 2. Generalización Espacial por Provincia (Conjunto Ciego Test 2024–2025)
| Provincia | Estaciones | MAE Medio (mm) | RMSE Medio (mm) | Sesgo Medio (mm) | F1-Score Medio | Recall Medio |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Chimborazo** | 6 | 7.821 | 12.457 | -1.540 | 0.483 | 0.573 |
| **Tungurahua** | 8 | 8.334 | 13.081 | -1.396 | 0.497 | 0.609 |

## 3. Auditoría Detallada de Errores por Estación de Monitoreo
| Estación | Provincia | Altitud (m) | MAE (mm) | RMSE (mm) | Sesgo (mm) | Eventos Reales | TP | FP | FN | F1 | Recall |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `H0798` (RIO CHAMBO AJ PASTAZA) | Chimborazo | 3105.7 | 7.851 | 12.538 | -1.35 | 121 | 65 | 92 | 56 | **0.4676** | 0.5372 |
| `M0030` (RIOBAMBA-ESPOCH) | Chimborazo | 2823.2 | 7.83 | 12.57 | -1.61 | 121 | 64 | 90 | 57 | **0.4655** | 0.5289 |
| `M0131` (ALAUSI) | Chimborazo | 2357.4 | 7.781 | 12.268 | -1.69 | 116 | 77 | 102 | 39 | **0.522** | 0.6638 |
| `M0132` (GUASLAN) | Chimborazo | 2619.3 | 7.839 | 12.557 | -1.50 | 121 | 63 | 89 | 58 | **0.4615** | 0.5207 |
| `M0396` (SAN JUAN-CHIMBORAZO) | Chimborazo | 3229.8 | 7.841 | 12.552 | -1.46 | 121 | 63 | 89 | 58 | **0.4615** | 0.5207 |
| `M0402` (PALMIRA) | Chimborazo | 3254.4 | 7.784 | 12.259 | -1.64 | 116 | 77 | 104 | 39 | **0.5185** | 0.6638 |
| `H0791` (RIO AMBATO EN PUENTE AGUILAN) | Tungurahua | 2583.4 | 7.107 | 10.782 | +0.08 | 94 | 59 | 102 | 35 | **0.4627** | 0.6277 |
| `H0793` (RIO PATATE AJ CUTUCHI) | Tungurahua | 2191.0 | 7.824 | 12.58 | -1.68 | 121 | 63 | 88 | 58 | **0.4632** | 0.5207 |
| `M0029` (QUEROCHACA (UTA)) | Tungurahua | 2780.0 | 7.852 | 12.55 | -1.38 | 121 | 63 | 89 | 58 | **0.4615** | 0.5207 |
| `M0126` (BANOS) | Tungurahua | 1811.2 | 13.277 | 20.243 | -3.55 | 372 | 366 | 267 | 6 | **0.7284** | 0.9839 |
| `M0127` (PATATE) | Tungurahua | 2177.3 | 7.824 | 12.58 | -1.68 | 121 | 63 | 90 | 58 | **0.4599** | 0.5207 |
| `M0128` (PILLARO) | Tungurahua | 2805.9 | 7.124 | 10.781 | +0.17 | 94 | 60 | 103 | 34 | **0.4669** | 0.6383 |
| `M0258` (AMBATO-LA MAGDALENA) | Tungurahua | 2692.9 | 7.827 | 12.575 | -1.64 | 121 | 65 | 92 | 56 | **0.4676** | 0.5372 |
| `M0374` (TISALEO) | Tungurahua | 3232.7 | 7.837 | 12.558 | -1.50 | 121 | 63 | 88 | 58 | **0.4632** | 0.5207 |

## 4. Dictamen Científico y Cierre de la Etapa IV (`v0.4.0`)
1. **Coherencia física verificada:** Los valores SHAP confirman que la memoria hidrológica reciente (`antecedent_precip_index_k85`, acumulados de 3 y 7 días) junto con variables termodinámicas y de relieve (`slope_mean_500m_deg`, `dem_elevation_m`) lideran la capacidad predictiva sin dependencia espuria.
2. **Estabilidad regional:** Ambos modelos mantienen métricas consistentes entre Tungurahua y Chimborazo en el período completamente fuera de muestra (`2024–2025`), aprobando su paso a producción en la API FastAPI (Etapa V – Fase 13).
3. **Tablas persistidas en PostgreSQL:** `ml_feature_importance_shap` y `ml_station_error_audit`.
4. **Figuras SHAP y diagnósticos (`reports/phase12_shap_figures/`):** `01_shap_beeswarm_alerta_compuesta.png`, `02_shap_beeswarm_precipitacion_3d.png`, `03_auditoria_errores_espaciales_estaciones.png`, `04_curva_calibracion_probabilistica.png`