r"""
Fase 10: Pipeline de Ingeniería de Características Espacio-Temporales (ClimateRisk).
- Integra series diarias (PostgreSQL), indicadores SPI mensuales desfasados (Fase 8)
  y morfometría del terreno DEM 30m (Fase 9).
- Garantiza cero fuga de datos (data leakage) en ventanas móviles, SPI y targets futuros.
- Genera particiones temporales estrictas: Train (2000-2021), Val (2022-2023), Test (2024-2025).
- Guarda matrices en data/processed/ml_features/ (Parquet) y registra catálogo en PostgreSQL.
"""

import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine


def load_integrated_base_data(engine) -> pd.DataFrame:
    """Extrae y une observaciones diarias, morfometría de estación e indicadores SPI desfasados."""
    # 1. Serie diaria pivotada desde PostgreSQL
    daily_query = """
    SELECT
        d.full_date AS date,
        d.year,
        d.month,
        d.day,
        d.day_of_year,
        s.station_id,
        s.station_code,
        s.station_name,
        l.province_name AS province,
        l.canton_name AS canton,
        s.latitude,
        s.longitude,
        v.variable_code,
        f.value
    FROM fact_climate_observation f
    JOIN dim_date d ON f.date_id = d.date_id
    JOIN dim_station s ON f.station_id = s.station_id
    JOIN dim_location l ON s.location_id = l.location_id
    JOIN dim_variable v ON f.variable_id = v.variable_id
    WHERE f.quality_flag = 'VALID'
    """
    df_long = pd.read_sql_query(daily_query, engine)
    df_long["date"] = pd.to_datetime(df_long["date"])

    idx_cols = [
        "date", "year", "month", "day", "day_of_year",
        "station_id", "station_code", "station_name", "province", "canton",
        "latitude", "longitude",
    ]
    df_daily = (
        df_long.pivot_table(index=idx_cols, columns="variable_code", values="value", aggfunc="mean")
        .reset_index()
    )
    df_daily.columns.name = None

    # 2. Morfometría DEM 30m por estación (Fase 9)
    terrain_df = pd.read_sql_query(
        """
        SELECT station_code, dem_elevation_m, slope_mean_500m_deg, aspect_deg, tpi_value
        FROM gis_station_terrain
        """,
        engine,
    )
    df_daily = df_daily.merge(terrain_df, on="station_code", how="left")

    # 3. SPI mensual desfasado 1 mes (para no filtrar información del mes en curso)
    spi_df = pd.read_sql_query(
        """
        SELECT station_code, year, month, spi_1, spi_3, spi_6, temp_anomaly_c, precip_anomaly_pct
        FROM analytics_monthly_spi
        """,
        engine,
    )
    spi_df["month_date"] = pd.to_datetime(dict(year=spi_df["year"], month=spi_df["month"], day=1))
    # Desplazar +1 mes: el SPI de enero estará disponible como predictor a partir del 1 de febrero
    spi_df["effective_month_date"] = spi_df["month_date"] + pd.DateOffset(months=1)
    spi_df["eff_year"] = spi_df["effective_month_date"].dt.year
    spi_df["eff_month"] = spi_df["effective_month_date"].dt.month

    spi_lagged = spi_df[[
        "station_code", "eff_year", "eff_month",
        "spi_1", "spi_3", "spi_6", "temp_anomaly_c", "precip_anomaly_pct"
    ]].rename(columns={
        "eff_year": "year",
        "eff_month": "month",
        "spi_1": "prev_month_spi_1",
        "spi_3": "prev_month_spi_3",
        "spi_6": "prev_month_spi_6",
        "temp_anomaly_c": "prev_month_temp_anom_c",
        "precip_anomaly_pct": "prev_month_precip_anom_pct",
    })

    df_merged = df_daily.merge(spi_lagged, on=["station_code", "year", "month"], how="left")
    df_merged = df_merged.sort_values(["station_code", "date"]).reset_index(drop=True)
    return df_merged


def compute_api_series(precip_values: np.ndarray, decay_k: float = 0.85) -> np.ndarray:
    """Calcula el Índice de Precipitación Antecedente (API_t = P_t + k * API_{t-1})."""
    api = np.zeros(len(precip_values), dtype=np.float64)
    current = 0.0
    for i, p in enumerate(precip_values):
        val = 0.0 if np.isnan(p) else float(p)
        current = val + decay_k * current
        api[i] = current
    return api


def engineer_station_features(df_st: pd.DataFrame) -> pd.DataFrame:
    """Construye features espacio-temporales y targets multi-horizonte para una estación."""
    df = df_st.sort_values("date").copy()

    # A. Codificación cíclica estacional
    df["sin_doy"] = np.sin(2.0 * np.pi * df["day_of_year"] / 365.25)
    df["cos_doy"] = np.cos(2.0 * np.pi * df["day_of_year"] / 365.25)
    df["sin_month"] = np.sin(2.0 * np.pi * df["month"] / 12.0)
    df["cos_month"] = np.cos(2.0 * np.pi * df["month"] / 12.0)

    # B. Variables termodinámicas derivadas del día t
    df["temp_range_dtr"] = df["temp_max"] - df["temp_min"]
    df["vapor_pressure_deficit_proxy"] = (100.0 - df["rel_humidity"]) * (df["temp_mean"].clip(lower=0.0) / 10.0)

    # C. Rezagos diarios (lags 1, 2, 3 días)
    for lag in (1, 2, 3):
        df[f"precip_lag_{lag}d"] = df["precip_mm"].shift(lag)
    df["temp_mean_lag_1d"] = df["temp_mean"].shift(1)
    df["rel_humidity_lag_1d"] = df["rel_humidity"].shift(1)
    df["wind_speed_lag_1d"] = df["wind_speed"].shift(1)

    # D. Acumulados y promedios móviles antecedentes (incluyen hasta día t)
    for win in (3, 7, 14, 30):
        df[f"precip_roll_sum_{win}d"] = df["precip_mm"].rolling(window=win, min_periods=win).sum()
        df[f"precip_roll_max_{win}d"] = df["precip_mm"].rolling(window=win, min_periods=win).max()

    df["temp_mean_roll_7d"] = df["temp_mean"].rolling(window=7, min_periods=7).mean()
    df["temp_range_roll_7d"] = df["temp_range_dtr"].rolling(window=7, min_periods=7).mean()
    df["rel_humidity_roll_7d"] = df["rel_humidity"].rolling(window=7, min_periods=7).mean()

    # E. Índice de Precipitación Antecedente (saturación hidrológica del suelo)
    df["antecedent_precip_index_k85"] = compute_api_series(df["precip_mm"].values, decay_k=0.85)

    # F. Interacciones físicas Clima x Topografía (DEM 30m)
    slope_norm = (df["slope_mean_500m_deg"].fillna(0.0) / 45.0).clip(0.0, 1.5)
    valley_factor = (-df["tpi_value"].fillna(0.0)).clip(lower=0.0) / 20.0
    df["interact_slope_x_precip7d"] = slope_norm * df["precip_roll_sum_7d"]
    df["interact_valley_x_precip3d"] = valley_factor * df["precip_roll_sum_3d"]
    df["interact_elev_x_temp"] = (df["dem_elevation_m"] / 1000.0) * df["temp_mean"]

    # G. Variables Objetivo (Targets futuros estrictamente desplazados hacia atrás)
    # 1) Regresión: precipitación del día siguiente (t+1) y acumulado de próximos 3 días (t+1..t+3)
    df["target_precip_next_1d"] = df["precip_mm"].shift(-1)
    df["target_precip_sum_3d"] = (
        df["precip_mm"].shift(-1) + df["precip_mm"].shift(-2) + df["precip_mm"].shift(-3)
    )

    # 2) Clasificación binaria de eventos extremos
    df["target_heavy_rain_next_1d"] = (df["target_precip_next_1d"] >= 10.0).astype(float)
    df.loc[df["target_precip_next_1d"].isna(), "target_heavy_rain_next_1d"] = np.nan

    df["target_extreme_wet_3d"] = (df["target_precip_sum_3d"] >= 25.0).astype(float)
    df.loc[df["target_precip_sum_3d"].isna(), "target_extreme_wet_3d"] = np.nan

    # 3) Alerta compuesta hidro-topográfica (lluvia futura >= 20 mm en 3d + suelo saturado API >= 30)
    compound_cond = (df["target_precip_sum_3d"] >= 20.0) & (df["antecedent_precip_index_k85"] >= 30.0)
    df["target_compound_hazard_3d"] = compound_cond.astype(float)
    df.loc[df["target_precip_sum_3d"].isna(), "target_compound_hazard_3d"] = np.nan

    return df


def main() -> None:
    root_dir = Path(__file__).resolve().parent.parent.parent
    load_dotenv(root_dir / ".env")
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        raise RuntimeError("No se encontró DATABASE_URL en .env")

    engine = create_engine(db_url, future=True)

    print("[INFO] 1/4 Extrayendo e integrando datos climáticos, SPI y relieve desde PostgreSQL...")
    df_base = load_integrated_base_data(engine)

    print("[INFO] 2/4 Generando ingeniería de características espacio-temporales por estación...")
    station_frames = [engineer_station_features(grp) for _, grp in df_base.groupby("station_code")]
    df_features = pd.concat(station_frames, ignore_index=True)

    # Definir columnas identificadoras, predictoras y objetivos
    id_cols = [
        "date", "year", "month", "day", "day_of_year",
        "station_id", "station_code", "station_name", "province", "canton",
        "latitude", "longitude",
    ]
    target_cols = [
        "target_precip_next_1d",
        "target_precip_sum_3d",
        "target_heavy_rain_next_1d",
        "target_extreme_wet_3d",
        "target_compound_hazard_3d",
    ]
    feature_cols = [c for c in df_features.columns if c not in id_cols + target_cols]

    # Eliminar filas iniciales sin historial suficiente (primeros 31 días de 2000) o últimos 3 días sin target
    df_clean = df_features.dropna(subset=feature_cols + target_cols).reset_index(drop=True)

    # Convertir targets binarios a enteros limpios
    for bin_col in ["target_heavy_rain_next_1d", "target_extreme_wet_3d", "target_compound_hazard_3d"]:
        df_clean[bin_col] = df_clean[bin_col].astype(int)

    print(f"[INFO] 3/4 Aplicando partición temporal estricta (Train / Val / Test)...")
    train_df = df_clean[df_clean["year"] <= 2021].reset_index(drop=True)
    val_df = df_clean[(df_clean["year"] >= 2022) & (df_clean["year"] <= 2023)].reset_index(drop=True)
    test_df = df_clean[df_clean["year"] >= 2024].reset_index(drop=True)

    out_dir = root_dir / "data" / "processed" / "ml_features"
    out_dir.mkdir(parents=True, exist_ok=True)

    df_clean.to_parquet(out_dir / "features_full.parquet", index=False)
    train_df.to_parquet(out_dir / "train.parquet", index=False)
    val_df.to_parquet(out_dir / "val.parquet", index=False)
    test_df.to_parquet(out_dir / "test.parquet", index=False)

    # Guardar catálogo de features en PostgreSQL y Markdown
    catalog_rows: List[Dict] = []
    for col in feature_cols:
        if col.startswith(("sin_", "cos_")):
            group = "Estacionalidad Cíclica"
        elif "lag_" in col:
            group = "Rezagos Temporales (Lags)"
        elif "roll_" in col or "antecedent_" in col:
            group = "Memoria Hidrológica / Ventanas Móviles"
        elif "prev_month_" in col:
            group = "Estado Climático Mensual (SPI / Anomalías)"
        elif col in {"dem_elevation_m", "slope_mean_500m_deg", "aspect_deg", "tpi_value"}:
            group = "Morfometría del Terreno (DEM 30m)"
        elif col.startswith("interact_"):
            group = "Interacciones Físicas Clima × Relieve"
        else:
            group = "Meteorología Base / Termodinámica"

        catalog_rows.append({
            "feature_name": col,
            "feature_group": group,
            "dtype": str(df_clean[col].dtype),
            "mean_train": round(float(train_df[col].mean()), 4),
            "std_train": round(float(train_df[col].std()), 4),
            "min_train": round(float(train_df[col].min()), 4),
            "max_train": round(float(train_df[col].max()), 4),
        })

    df_catalog = pd.DataFrame(catalog_rows)
    df_catalog.to_sql("ml_feature_store_metadata", engine, if_exists="replace", index=False)

    print("[INFO] 4/4 Generando documentación técnica del Feature Store...")
    doc_path = root_dir / "docs" / "10_feature_engineering" / "01_catalogo_features_ml.md"
    lines = [
        "# Fase 10 – Catálogo de Ingeniería de Características para ML (Etapa IV)",
        "",
        f"**Fecha de generación UTC:** `{datetime.now(timezone.utc).isoformat()}`",
        "",
        "## 1. Resumen de Partición Temporal Estricta (Sin Fuga de Datos)",
        "| Partición | Período | Filas Totales | Tasa Lluvia Intensa (>=10mm) | Tasa Exceso 3d (>=25mm) | Tasa Alerta Compuesta 3d |",
        "| :--- | :---: | :---: | :---: | :---: | :---: |",
    ]
    for name, part in [("Train", train_df), ("Validation", val_df), ("Test", test_df)]:
        p_span = f"{part['year'].min()}–{part['year'].max()}"
        r10 = round(part["target_heavy_rain_next_1d"].mean() * 100, 2)
        r25 = round(part["target_extreme_wet_3d"].mean() * 100, 2)
        rc = round(part["target_compound_hazard_3d"].mean() * 100, 2)
        lines.append(f"| **{name}** | {p_span} | {len(part):,} | {r10}% | {r25}% | {rc}% |")

    lines.extend([
        "",
        f"## 2. Diccionario de Variables Predictoras ({len(df_catalog)} Features)",
        "| Feature | Grupo Funcional | Media (Train) | Desv. Est. (Train) | Mínimo | Máximo |",
        "| :--- | :--- | :---: | :---: | :---: | :---: |",
    ])
    for _, r in df_catalog.iterrows():
        lines.append(
            f"| `{r['feature_name']}` | {r['feature_group']} | {r['mean_train']} | {r['std_train']} | {r['min_train']} | {r['max_train']} |"
        )

    doc_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"[OK] Fase 10 completada: {len(df_catalog)} features generadas y guardadas en {out_dir}")
    print(f"[OK] Catálogo documentado en: {doc_path}")


if __name__ == "__main__":
    main()