r"""
Fase 11: Entrenamiento, Validación Temporal, Selección y Registro de Modelos ML (ClimateRisk).
- Carga particiones estrictas Train (2000-2021), Val (2022-2023) y Test (2024-2025).
- Pista A (Regresión): Pronóstico de precipitación acumulada a 3 días (target_precip_sum_3d).
  Modelos: Persistencia, Ridge, RandomForestRegressor, XGBRegressor, LGBMRegressor.
- Pista B (Clasificación): Alerta compuesta hidro-topográfica a 3 días (target_compound_hazard_3d).
  Modelos: LogisticRegression, RandomForestClassifier, XGBClassifier, LGBMClassifier.
- Optimiza umbral de clasificación en Validation (2022-2023) y evalúa sin fuga en Test (2024-2025).
- Serializa mejores modelos en models/artifacts/, genera models/registry/model_registry.json,
  registra experimentos en PostgreSQL y produce informe + gráficos científicos.
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from dotenv import load_dotenv
from lightgbm import LGBMClassifier, LGBMRegressor
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_recall_curve,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sqlalchemy import create_engine
from xgboost import XGBClassifier, XGBRegressor


ID_COLS = [
    "date", "year", "month", "day", "day_of_year",
    "station_id", "station_code", "station_name", "province", "canton",
    "latitude", "longitude",
]

TARGET_COLS = [
    "target_precip_next_1d",
    "target_precip_sum_3d",
    "target_heavy_rain_next_1d",
    "target_extreme_wet_3d",
    "target_compound_hazard_3d",
]


def load_splits(features_dir: Path) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, List[str]]:
    train_df = pd.read_parquet(features_dir / "train.parquet")
    val_df = pd.read_parquet(features_dir / "val.parquet")
    test_df = pd.read_parquet(features_dir / "test.parquet")
    feature_cols = [c for c in train_df.columns if c not in ID_COLS + TARGET_COLS]
    return train_df, val_df, test_df, feature_cols


def find_optimal_f1_threshold(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    """Encuentra el umbral de probabilidad que maximiza F1 en el conjunto de Validación."""
    precisions, recalls, thresholds = precision_recall_curve(y_true, y_prob)
    if len(thresholds) == 0:
        return 0.5
    f1_scores = (2 * precisions[:-1] * recalls[:-1]) / np.maximum(precisions[:-1] + recalls[:-1], 1e-8)
    best_idx = int(np.argmax(f1_scores))
    return float(np.clip(thresholds[best_idx], 0.05, 0.95))


def evaluate_regression_track(
    train_df: pd.DataFrame,
    val_df: pd.DataFrame,
    test_df: pd.DataFrame,
    feature_cols: List[str],
    artifacts_dir: Path,
) -> Tuple[pd.DataFrame, Dict[str, Any], np.ndarray]:
    target = "target_precip_sum_3d"
    X_train, y_train = train_df[feature_cols], train_df[target].values
    X_val, y_val = val_df[feature_cols], val_df[target].values
    X_test, y_test = test_df[feature_cols], test_df[target].values

    # Baseline de persistencia: asumir que los próximos 3 días lloverá igual que los últimos 3 días
    persist_val = val_df["precip_roll_sum_3d"].values
    persist_test = test_df["precip_roll_sum_3d"].values
    persist_rmse_test = float(np.sqrt(mean_squared_error(y_test, persist_test)))

    models = {
        "Ridge_Baseline": Pipeline([
            ("scaler", StandardScaler()),
            ("model", Ridge(alpha=10.0, random_state=42)),
        ]),
        "RandomForest_Reg": RandomForestRegressor(
            n_estimators=200,
            max_depth=14,
            min_samples_leaf=10,
            n_jobs=-1,
            random_state=42,
        ),
        "XGBoost_Reg": XGBRegressor(
            n_estimators=350,
            learning_rate=0.04,
            max_depth=6,
            subsample=0.8,
            colsample_bytree=0.8,
            reg_lambda=2.0,
            n_jobs=-1,
            random_state=42,
        ),
        "LightGBM_Reg": LGBMRegressor(
            n_estimators=350,
            learning_rate=0.04,
            num_leaves=31,
            subsample_for_bin=50000,
            colsample_bytree=0.8,
            subsample=0.8,
            reg_lambda=2.0,
            n_jobs=-1,
            random_state=42,
            verbose=-1,
        ),
    }

    records = [{
        "track": "Regresion_Precip_3d",
        "model_name": "Persistence_Baseline",
        "val_mae": round(float(mean_absolute_error(y_val, persist_val)), 3),
        "val_rmse": round(float(np.sqrt(mean_squared_error(y_val, persist_val))), 3),
        "val_r2": round(float(r2_score(y_val, persist_val)), 4),
        "test_mae": round(float(mean_absolute_error(y_test, persist_test)), 3),
        "test_rmse": round(persist_rmse_test, 3),
        "test_r2": round(float(r2_score(y_test, persist_test)), 4),
        "skill_score_vs_persist_pct": 0.0,
    }]

    best_model_name = ""
    best_val_rmse = float("inf")
    best_model_obj = None
    best_test_preds = persist_test

    for name, model in models.items():
        print(f"  [TRAIN Regresión] Entrenando {name}...")
        model.fit(X_train, y_train)
        pred_val = np.clip(model.predict(X_val), 0.0, None)
        pred_test = np.clip(model.predict(X_test), 0.0, None)

        val_rmse = float(np.sqrt(mean_squared_error(y_val, pred_val)))
        test_rmse = float(np.sqrt(mean_squared_error(y_test, pred_test)))
        skill_pct = (1.0 - (test_rmse / persist_rmse_test)) * 100.0

        records.append({
            "track": "Regresion_Precip_3d",
            "model_name": name,
            "val_mae": round(float(mean_absolute_error(y_val, pred_val)), 3),
            "val_rmse": round(val_rmse, 3),
            "val_r2": round(float(r2_score(y_val, pred_val)), 4),
            "test_mae": round(float(mean_absolute_error(y_test, pred_test)), 3),
            "test_rmse": round(test_rmse, 3),
            "test_r2": round(float(r2_score(y_test, pred_test)), 4),
            "skill_score_vs_persist_pct": round(skill_pct, 2),
        })

        if val_rmse < best_val_rmse:
            best_val_rmse = val_rmse
            best_model_name = name
            best_model_obj = model
            best_test_preds = pred_test

    artifact_path = artifacts_dir / "best_precip_3d_regressor.joblib"
    joblib.dump(
        {"model_name": best_model_name, "feature_cols": feature_cols, "target": target, "estimator": best_model_obj},
        artifact_path,
    )

    df_res = pd.DataFrame(records)
    best_meta = df_res[df_res["model_name"] == best_model_name].iloc[0].to_dict()
    best_meta["artifact_path"] = artifact_path.as_posix()
    return df_res, best_meta, best_test_preds


def evaluate_classification_track(
    train_df: pd.DataFrame,
    val_df: pd.DataFrame,
    test_df: pd.DataFrame,
    feature_cols: List[str],
    artifacts_dir: Path,
) -> Tuple[pd.DataFrame, Dict[str, Any], Dict[str, Tuple[np.ndarray, float]]]:
    target = "target_compound_hazard_3d"
    X_train, y_train = train_df[feature_cols], train_df[target].values
    X_val, y_val = val_df[feature_cols], val_df[target].values
    X_test, y_test = test_df[feature_cols], test_df[target].values

    pos_count = max(int(y_train.sum()), 1)
    neg_count = int(len(y_train) - pos_count)
    scale_pos = neg_count / pos_count

    models = {
        "LogisticReg_Baseline": Pipeline([
            ("scaler", StandardScaler()),
            ("model", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42)),
        ]),
        "RandomForest_Clf": RandomForestClassifier(
            n_estimators=220,
            max_depth=14,
            min_samples_leaf=10,
            class_weight="balanced_subsample",
            n_jobs=-1,
            random_state=42,
        ),
        "XGBoost_Clf": XGBClassifier(
            n_estimators=350,
            learning_rate=0.04,
            max_depth=5,
            subsample=0.8,
            colsample_bytree=0.8,
            scale_pos_weight=scale_pos,
            eval_metric="logloss",
            n_jobs=-1,
            random_state=42,
        ),
        "LightGBM_Clf": LGBMClassifier(
            n_estimators=350,
            learning_rate=0.04,
            num_leaves=31,
            colsample_bytree=0.8,
            subsample=0.8,
            is_unbalance=True,
            n_jobs=-1,
            random_state=42,
            verbose=-1,
        ),
    }

    records = []
    best_model_name = ""
    best_val_pr_auc = -1.0
    best_model_obj = None
    best_threshold = 0.5
    test_probs_dict: Dict[str, Tuple[np.ndarray, float]] = {}

    for name, model in models.items():
        print(f"  [TRAIN Clasificación] Entrenando {name}...")
        model.fit(X_train, y_train)
        prob_val = model.predict_proba(X_val)[:, 1]
        prob_test = model.predict_proba(X_test)[:, 1]

        opt_thresh = find_optimal_f1_threshold(y_val, prob_val)
        pred_test_bin = (prob_test >= opt_thresh).astype(int)

        val_pr_auc = float(average_precision_score(y_val, prob_val))
        test_roc_auc = float(roc_auc_score(y_test, prob_test))
        test_pr_auc = float(average_precision_score(y_test, prob_test))
        test_f1 = float(f1_score(y_test, pred_test_bin, zero_division=0))
        test_prec = float(precision_score(y_test, pred_test_bin, zero_division=0))
        test_rec = float(recall_score(y_test, pred_test_bin, zero_division=0))
        test_brier = float(brier_score_loss(y_test, prob_test))

        test_probs_dict[name] = (prob_test, opt_thresh)

        records.append({
            "track": "Clasificacion_Alerta_Compuesta_3d",
            "model_name": name,
            "val_pr_auc": round(val_pr_auc, 4),
            "optimal_threshold_val": round(opt_thresh, 4),
            "test_roc_auc": round(test_roc_auc, 4),
            "test_pr_auc": round(test_pr_auc, 4),
            "test_f1": round(test_f1, 4),
            "test_precision": round(test_prec, 4),
            "test_recall": round(test_rec, 4),
            "test_brier_score": round(test_brier, 4),
        })

        if val_pr_auc > best_val_pr_auc:
            best_val_pr_auc = val_pr_auc
            best_model_name = name
            best_model_obj = model
            best_threshold = opt_thresh

    artifact_path = artifacts_dir / "best_compound_hazard_classifier.joblib"
    joblib.dump(
        {
            "model_name": best_model_name,
            "feature_cols": feature_cols,
            "target": target,
            "optimal_threshold": best_threshold,
            "estimator": best_model_obj,
        },
        artifact_path,
    )

    df_res = pd.DataFrame(records)
    best_meta = df_res[df_res["model_name"] == best_model_name].iloc[0].to_dict()
    best_meta["artifact_path"] = artifact_path.as_posix()
    return df_res, best_meta, test_probs_dict


def generate_ml_figures(
    test_df: pd.DataFrame,
    reg_df: pd.DataFrame,
    clf_df: pd.DataFrame,
    best_reg_name: str,
    best_reg_preds: np.ndarray,
    test_probs_dict: Dict[str, Tuple[np.ndarray, float]],
    figures_dir: Path,
) -> List[str]:
    sns.set_theme(style="whitegrid")
    generated = []

    # 1. Comparación RMSE en Test (Regresión)
    fig, ax = plt.subplots(figsize=(9, 4.8))
    sns.barplot(data=reg_df, x="model_name", y="test_rmse", hue="model_name", ax=ax, legend=False)
    ax.set_title("Comparación de Error RMSE en Test (2024–2025) – Pronóstico Lluvia 3 Días")
    ax.set_xlabel("Modelo")
    ax.set_ylabel("RMSE (mm / 3 días)")
    plt.xticks(rotation=20)
    fig.tight_layout()
    f1 = figures_dir / "01_comparacion_rmse_regresion_test.png"
    fig.savefig(f1, dpi=150)
    plt.close(fig)
    generated.append(f1.name)

    # 2. Curvas ROC y Precision-Recall en Test (2024-2025)
    y_test_bin = test_df["target_compound_hazard_3d"].values
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    for name, (probs, _) in test_probs_dict.items():
        fpr, tpr, _ = roc_curve(y_test_bin, probs)
        roc_val = roc_auc_score(y_test_bin, probs)
        axes[0].plot(fpr, tpr, label=f"{name} (AUC={roc_val:.3f})")

        prec, rec, _ = precision_recall_curve(y_test_bin, probs)
        pr_val = average_precision_score(y_test_bin, probs)
        axes[1].plot(rec, prec, label=f"{name} (PR-AUC={pr_val:.3f})")

    axes[0].plot([0, 1], [0, 1], "k--", linewidth=0.8)
    axes[0].set_title("Curva ROC en Test (2024–2025)")
    axes[0].set_xlabel("Tasa de Falsos Positivos")
    axes[0].set_ylabel("Sensibilidad (Recall)")
    axes[0].legend(fontsize=8)

    axes[1].axhline(y_test_bin.mean(), color="gray", linestyle="--", linewidth=0.8, label="Azar (Prevalencia)")
    axes[1].set_title("Curva Precision-Recall en Test (2024–2025)")
    axes[1].set_xlabel("Recall (Cobertura de Eventos)")
    axes[1].set_ylabel("Precisión")
    axes[1].legend(fontsize=8)

    fig.tight_layout()
    f2 = figures_dir / "02_curvas_roc_pr_clasificacion_test.png"
    fig.savefig(f2, dpi=150)
    plt.close(fig)
    generated.append(f2.name)

    # 3. Observado vs Predicho (Mejor modelo de regresión en Test)
    fig, ax = plt.subplots(figsize=(6.5, 6))
    y_true_reg = test_df["target_precip_sum_3d"].values
    ax.scatter(y_true_reg, best_reg_preds, alpha=0.25, s=12, color="#1f77b4")
    max_val = float(max(np.max(y_true_reg), np.max(best_reg_preds)))
    ax.plot([0, max_val], [0, max_val], "r--", linewidth=1.1, label="Identidad 1:1")
    ax.set_title(f"Observado vs Predicho en Test (2024–2025) – {best_reg_name}")
    ax.set_xlabel("Precipitación Observada 3 Días (mm)")
    ax.set_ylabel("Precipitación Predicha 3 Días (mm)")
    ax.legend()
    fig.tight_layout()
    f3 = figures_dir / "03_observado_vs_predicho_test.png"
    fig.savefig(f3, dpi=150)
    plt.close(fig)
    generated.append(f3.name)

    return generated


def write_modeling_report(
    report_path: Path,
    reg_df: pd.DataFrame,
    clf_df: pd.DataFrame,
    best_reg: Dict[str, Any],
    best_clf: Dict[str, Any],
    figures: List[str],
) -> None:
    lines = [
        "# Fase 11 – Informe de Modelado de Machine Learning y Series Temporales (Etapa IV)",
        "",
        f"**Fecha de entrenamiento UTC:** `{datetime.now(timezone.utc).isoformat()}`",
        "",
        "## 1. Pista A: Pronóstico Cuantitativo de Precipitación a 3 Días (`target_precip_sum_3d`)",
        "| Modelo | Val MAE | Val RMSE | Val R² | Test MAE (2024–25) | Test RMSE (2024–25) | Test R² | Skill vs Persistencia |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for _, r in reg_df.iterrows():
        lines.append(
            f"| **{r['model_name']}** | {r['val_mae']} | {r['val_rmse']} | {r['val_r2']} | {r['test_mae']} | **{r['test_rmse']}** | {r['test_r2']} | {r['skill_score_vs_persist_pct']:+.2f}% |"
        )

    lines.extend([
        "",
        f"- **Modelo ganador seleccionado (por menor RMSE en Validación):** `{best_reg['model_name']}` (guardado en `{best_reg['artifact_path']}`).",
        "",
        "## 2. Pista B: Detección de Alerta Compuesta Hidro-Topográfica (`target_compound_hazard_3d`)",
        "| Modelo | Val PR-AUC | Umbral Óptimo (Val) | Test ROC-AUC | Test PR-AUC | Test F1 | Test Precisión | Test Recall | Brier Score |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ])
    for _, r in clf_df.iterrows():
        lines.append(
            f"| **{r['model_name']}** | {r['val_pr_auc']} | {r['optimal_threshold_val']} | {r['test_roc_auc']} | **{r['test_pr_auc']}** | {r['test_f1']} | {r['test_precision']} | {r['test_recall']} | {r['test_brier_score']} |"
        )

    lines.extend([
        "",
        f"- **Modelo ganador seleccionado (por mayor PR-AUC en Validación):** `{best_clf['model_name']}` con umbral operativo `{best_clf['optimal_threshold_val']}` (guardado en `{best_clf['artifact_path']}`).",
        "",
        "## 3. Trazabilidad y Artefactos Listos para Explicabilidad (Fase 12) y API (Fase 13)",
        "- **Artefactos serializados (`models/artifacts/`):** `best_precip_3d_regressor.joblib` y `best_compound_hazard_classifier.joblib`.",
        "- **Registro JSON de modelos (`models/registry/model_registry.json`):** Contiene métricas de validación, métricas de prueba ciega 2024–2025 e hiperparámetros.",
        "- **Tablas registradas en PostgreSQL:** `ml_experiment_runs` y `ml_test_predictions` (predicciones diarias 2024–2025 por estación).",
        "- **Gráficos diagnósticos (`reports/phase11_ml_figures/`):** " + ", ".join(f"`{fig}`" for fig in figures),
    ])

    report_path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    root_dir = Path(__file__).resolve().parent.parent.parent
    load_dotenv(root_dir / ".env")
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        raise RuntimeError("No se encontró DATABASE_URL en .env")

    engine = create_engine(db_url, future=True)
    features_dir = root_dir / "data" / "processed" / "ml_features"
    artifacts_dir = root_dir / "models" / "artifacts"
    registry_dir = root_dir / "models" / "registry"

    print("[INFO] 1/4 Cargando particiones estrictas Train / Validation / Test...")
    train_df, val_df, test_df, feature_cols = load_splits(features_dir)
    print(f"  [OK] Train: {len(train_df):,} | Val: {len(val_df):,} | Test: {len(test_df):,} | Features: {len(feature_cols)}")

    print("[INFO] 2/4 Entrenando y evaluando modelos de Regresión (Precipitación 3 días)...")
    reg_df, best_reg, best_reg_preds = evaluate_regression_track(
        train_df, val_df, test_df, feature_cols, artifacts_dir
    )

    print("[INFO] 3/4 Entrenando y evaluando modelos de Clasificación (Alerta Compuesta 3 días)...")
    clf_df, best_clf, test_probs_dict = evaluate_classification_track(
        train_df, val_df, test_df, feature_cols, artifacts_dir
    )

    print("[INFO] 4/4 Persistiendo registro de modelos, predicciones Test en PostgreSQL y gráficos...")
    run_id = f"MLRUN_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"

    # Guardar predicciones de Test (2024-2025) para visualización en Dashboard/API
    best_clf_name = best_clf["model_name"]
    best_clf_probs, best_clf_thresh = test_probs_dict[best_clf_name]

    preds_out = test_df[[
        "date", "year", "month", "station_code", "station_name", "province", "canton",
        "latitude", "longitude", "target_precip_sum_3d", "target_compound_hazard_3d"
    ]].copy()
    preds_out["pred_precip_sum_3d_mm"] = np.round(best_reg_preds, 2)
    preds_out["pred_compound_hazard_prob"] = np.round(best_clf_probs, 4)
    preds_out["pred_compound_hazard_alert"] = (best_clf_probs >= best_clf_thresh).astype(int)
    preds_out["model_run_id"] = run_id

    preds_out.to_parquet(root_dir / "data" / "processed" / "ml_features" / "test_predictions.parquet", index=False)
    preds_out.to_sql("ml_test_predictions", engine, if_exists="replace", index=False)

    # Registrar métricas combinadas en PostgreSQL
    exp_reg = reg_df.copy()
    exp_reg["run_id"] = run_id
    exp_clf = clf_df.copy()
    exp_clf["run_id"] = run_id
    exp_all = pd.concat([exp_reg, exp_clf], ignore_index=True)
    exp_all.to_sql("ml_experiment_runs", engine, if_exists="replace", index=False)

    # Guardar Model Registry JSON
    registry_payload = {
        "project": "ClimateRisk",
        "phase": "Fase 11 - Modelado ML",
        "run_id": run_id,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "feature_count": len(feature_cols),
        "feature_cols": feature_cols,
        "best_regression_model": best_reg,
        "best_classification_model": best_clf,
    }
    (registry_dir / "model_registry.json").write_text(
        json.dumps(registry_payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    figures = generate_ml_figures(
        test_df,
        reg_df,
        clf_df,
        best_reg["model_name"],
        best_reg_preds,
        test_probs_dict,
        root_dir / "reports" / "phase11_ml_figures",
    )
    report_path = root_dir / "docs" / "11_modeling" / "01_informe_modelado_ml.md"
    write_modeling_report(report_path, reg_df, clf_df, best_reg, best_clf, figures)

    print(f"[OK] Fase 11 completada. Mejores modelos: {best_reg['model_name']} y {best_clf['model_name']}")
    print(f"[OK] Informe técnico generado en: {report_path}")


if __name__ == "__main__":
    main()