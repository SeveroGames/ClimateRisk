# Fase 11 – Informe de Modelado de Machine Learning y Series Temporales (Etapa IV)

**Fecha de entrenamiento UTC:** `2026-12-05T21:33:14.443098+00:00`

## 1. Pista A: Pronóstico Cuantitativo de Precipitación a 3 Días (`target_precip_sum_3d`)
| Modelo | Val MAE | Val RMSE | Val R² | Test MAE (2024–25) | Test RMSE (2024–25) | Test R² | Skill vs Persistencia |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Persistence_Baseline** | 11.965 | 20.753 | -0.8055 | 11.211 | **17.622** | -0.5961 | +0.00% |
| **Ridge_Baseline** | 8.333 | 14.918 | 0.0671 | 8.114 | **12.993** | 0.1324 | +26.27% |
| **RandomForest_Reg** | 8.486 | 15.047 | 0.0509 | 8.749 | **13.565** | 0.0542 | +23.02% |
| **XGBoost_Reg** | 8.348 | 14.921 | 0.0667 | 8.559 | **13.402** | 0.0768 | +23.95% |
| **LightGBM_Reg** | 8.335 | 14.976 | 0.0598 | 8.51 | **13.325** | 0.0874 | +24.38% |

- **Modelo ganador seleccionado (por menor RMSE en Validación):** `Ridge_Baseline` (guardado en `C:/Users/Andres/Desktop/ClimateRisk/models/artifacts/best_precip_3d_regressor.joblib`).

## 2. Pista B: Detección de Alerta Compuesta Hidro-Topográfica (`target_compound_hazard_3d`)
| Modelo | Val PR-AUC | Umbral Óptimo (Val) | Test ROC-AUC | Test PR-AUC | Test F1 | Test Precisión | Test Recall | Brier Score |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **LogisticReg_Baseline** | 0.4463 | 0.5992 | 0.8484 | **0.52** | 0.5165 | 0.4027 | 0.7198 | 0.1921 |
| **RandomForest_Clf** | 0.5519 | 0.505 | 0.8655 | **0.5393** | 0.5292 | 0.4492 | 0.6438 | 0.1262 |
| **XGBoost_Clf** | 0.5419 | 0.6096 | 0.8558 | **0.5109** | 0.5083 | 0.4566 | 0.5731 | 0.1396 |
| **LightGBM_Clf** | 0.5173 | 0.4837 | 0.8494 | **0.4958** | 0.5127 | 0.4338 | 0.6268 | 0.138 |

- **Modelo ganador seleccionado (por mayor PR-AUC en Validación):** `RandomForest_Clf` con umbral operativo `0.505` (guardado en `C:/Users/Andres/Desktop/ClimateRisk/models/artifacts/best_compound_hazard_classifier.joblib`).

## 3. Trazabilidad y Artefactos Listos para Explicabilidad (Fase 12) y API (Fase 13)
- **Artefactos serializados (`models/artifacts/`):** `best_precip_3d_regressor.joblib` y `best_compound_hazard_classifier.joblib`.
- **Registro JSON de modelos (`models/registry/model_registry.json`):** Contiene métricas de validación, métricas de prueba ciega 2024–2025 e hiperparámetros.
- **Tablas registradas en PostgreSQL:** `ml_experiment_runs` y `ml_test_predictions` (predicciones diarias 2024–2025 por estación).
- **Gráficos diagnósticos (`reports/phase11_ml_figures/`):** `01_comparacion_rmse_regresion_test.png`, `02_curvas_roc_pr_clasificacion_test.png`, `03_observado_vs_predicho_test.png`