r"""
Fase 8: Análisis Estadístico, Climatológico, Extremos (ETCCDI) e Índice SPI (OMM).
- Lee series diarias validadas desde PostgreSQL + PostGIS (climaterisk_dw).
- Calcula normales mensuales, anomalías, índices de extremos diarios/anuales y SPI (1, 3, 6, 12 meses).
- Ejecuta prueba de tendencia Mann-Kendall y pendiente de Sen por estación.
- Almacena resultados en PostgreSQL (tablas analytics_*) y en Parquet (data/processed/analytics/).
- Genera visualizaciones científicas y el informe técnico en docs/08_climatology/.
"""

import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from dotenv import load_dotenv
from scipy import stats
from sqlalchemy import create_engine


def fetch_daily_series_from_dw(engine) -> pd.DataFrame:
    """Extrae la serie diaria pivotada por estación y fecha desde PostgreSQL + PostGIS."""
    query = """
    SELECT
        d.full_date AS date,
        d.year,
        d.month,
        d.day,
        d.season_ec,
        s.station_id,
        s.station_code,
        s.station_name,
        s.station_type,
        s.latitude,
        s.longitude,
        s.elevation_m,
        l.province_name AS province,
        l.canton_name AS canton,
        v.variable_code,
        f.value
    FROM fact_climate_observation f
    JOIN dim_date d ON f.date_id = d.date_id
    JOIN dim_station s ON f.station_id = s.station_id
    JOIN dim_location l ON s.location_id = l.location_id
    JOIN dim_variable v ON f.variable_id = v.variable_id
    WHERE f.quality_flag = 'VALID'
    """
    df_long = pd.read_sql_query(query, engine)
    df_long["date"] = pd.to_datetime(df_long["date"])

    index_cols = [
        "date", "year", "month", "day", "season_ec",
        "station_id", "station_code", "station_name", "station_type",
        "latitude", "longitude", "elevation_m", "province", "canton"
    ]
    df_wide = (
        df_long.pivot_table(
            index=index_cols,
            columns="variable_code",
            values="value",
            aggfunc="mean",
        )
        .reset_index()
    )
    df_wide.columns.name = None
    df_wide = df_wide.sort_values(["station_code", "date"]).reset_index(drop=True)
    return df_wide


def compute_spi_series(monthly_precip: pd.Series, scale: int = 3) -> pd.Series:
    """
    Calcula el Índice de Precipitación Estandarizado (SPI-k) según metodología OMM:
    1. Suma móvil de k meses.
    2. Ajuste de distribución Gamma de 2 parámetros por mes calendario sobre valores > 0,
       combinada con la probabilidad empírica de precipitación cero (q).
    3. Transformación equiprobable a la normal estándar N(0, 1).
    """
    rolling_p = monthly_precip.rolling(window=scale, min_periods=scale).sum()
    spi = pd.Series(np.nan, index=monthly_precip.index, dtype=float)

    for month_idx in range(1, 13):
        mask = (monthly_precip.index.month == month_idx) & rolling_p.notna()
        vals = rolling_p.loc[mask]
        if len(vals) < 10:
            continue

        zeros = (vals <= 0.0).sum()
        q = zeros / len(vals)
        pos_vals = vals[vals > 0.0]

        if len(pos_vals) < 5 or pos_vals.std() == 0:
            continue

        # Ajuste Gamma por máxima verosimilitud (floc=0 fijo)
        shape, _, scale_param = stats.gamma.fit(pos_vals, floc=0)
        cdf_gamma = stats.gamma.cdf(vals, a=shape, loc=0, scale=scale_param)
        # Probabilidad acumulada mixta H(x) = q + (1 - q) * G(x)
        h_prob = np.where(vals <= 0.0, max(q, 1e-6), q + (1.0 - q) * cdf_gamma)
        h_prob = np.clip(h_prob, 1e-6, 1.0 - 1e-6)
        spi.loc[mask] = stats.norm.ppf(h_prob)

    return spi


def classify_spi(val: float) -> str:
    if pd.isna(val):
        return "Sin dato"
    if val >= 2.0:
        return "Extremadamente húmedo"
    if val >= 1.5:
        return "Muy húmedo"
    if val >= 1.0:
        return "Moderadamente húmedo"
    if val > -1.0:
        return "Normal"
    if val > -1.5:
        return "Sequía moderada"
    if val > -2.0:
        return "Sequía severa"
    return "Sequía extrema"


def max_consecutive_days(condition_series: pd.Series) -> int:
    """Calcula la racha máxima de días consecutivos donde condition_series es True."""
    groups = (~condition_series).cumsum()
    streaks = condition_series.groupby(groups).sum()
    return int(streaks.max()) if len(streaks) > 0 else 0


def mann_kendall_sen(series: pd.Series) -> Tuple[float, float, float, str]:
    """
    Ejecuta prueba no paramétrica de Mann-Kendall y estimador de pendiente de Sen.
    Retorna: (tau, p_value, sen_slope_per_year, trend_label)
    """
    y = series.dropna().values
    n = len(y)
    if n < 8:
        return np.nan, np.nan, np.nan, "Insuficiente"

    x = np.arange(n)
    tau, p_val = stats.kendalltau(x, y)

    # Pendiente de Sen (mediana de todas las pendientes entre pares)
    slopes = []
    for i in range(n - 1):
        for j in range(i + 1, n):
            slopes.append((y[j] - y[i]) / (j - i))
    sen_slope = float(np.median(slopes)) if slopes else 0.0

    if p_val < 0.05:
        label = "Aumento significativo (p<0.05)" if sen_slope > 0 else "Disminución significativa (p<0.05)"
    else:
        label = "Sin tendencia significativa"

    return round(float(tau), 4), round(float(p_val), 4), round(sen_slope, 4), label


def build_monthly_and_spi(df_daily: pd.DataFrame) -> pd.DataFrame:
    """Agrega serie mensual por estación, calcula anomalías y SPI-1, SPI-3, SPI-6, SPI-12."""
    monthly_frames = []

    for st_code, grp in df_daily.groupby("station_code"):
        grp = grp.set_index("date").sort_index()
        m_df = pd.DataFrame({
            "precip_sum_mm": grp["precip_mm"].resample("MS").sum(),
            "temp_mean_c": grp["temp_mean"].resample("MS").mean(),
            "temp_max_c": grp["temp_max"].resample("MS").max(),
            "temp_min_c": grp["temp_min"].resample("MS").min(),
            "rel_humidity_pct": grp["rel_humidity"].resample("MS").mean(),
            "wind_speed_ms": grp["wind_speed"].resample("MS").mean(),
            "rainy_days_1mm": (grp["precip_mm"] >= 1.0).resample("MS").sum(),
            "heavy_rain_days_10mm": (grp["precip_mm"] >= 10.0).resample("MS").sum(),
        })

        # Normales climatológicas por mes calendario (1..12)
        clim_temp = m_df.groupby(m_df.index.month)["temp_mean_c"].transform("mean")
        clim_precip = m_df.groupby(m_df.index.month)["precip_sum_mm"].transform("mean")

        m_df["temp_anomaly_c"] = (m_df["temp_mean_c"] - clim_temp).round(3)
        m_df["precip_anomaly_pct"] = (
            ((m_df["precip_sum_mm"] - clim_precip) / clim_precip.replace(0, np.nan)) * 100.0
        ).round(2)

        # SPI multi-escala (1, 3, 6 y 12 meses)
        for scale in (1, 3, 6, 12):
            col_name = f"spi_{scale}"
            m_df[col_name] = compute_spi_series(m_df["precip_sum_mm"], scale=scale).round(3)

        m_df["spi_3_category"] = m_df["spi_3"].apply(classify_spi)
        m_df["spi_12_category"] = m_df["spi_12"].apply(classify_spi)

        m_df = m_df.reset_index().rename(columns={"date": "month_start"})
        m_df["year"] = m_df["month_start"].dt.year
        m_df["month"] = m_df["month_start"].dt.month
        m_df["station_id"] = int(grp["station_id"].iloc[0])
        m_df["station_code"] = st_code
        m_df["station_name"] = grp["station_name"].iloc[0]
        m_df["province"] = grp["province"].iloc[0]
        m_df["canton"] = grp["canton"].iloc[0]
        m_df["elevation_m"] = float(grp["elevation_m"].iloc[0])
        monthly_frames.append(m_df)

    return pd.concat(monthly_frames, ignore_index=True)


def build_annual_extremes_and_trends(df_daily: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Calcula índices anuales de extremos ETCCDI y tendencias Mann-Kendall por estación."""
    annual_rows = []

    for (st_code, year), grp in df_daily.groupby(["station_code", "year"]):
        grp = grp.sort_values("date")
        rx1day = float(grp["precip_mm"].max())
        rx5day = float(grp["precip_mm"].rolling(5, min_periods=1).sum().max())
        r10mm = int((grp["precip_mm"] >= 10.0).sum())
        r20mm = int((grp["precip_mm"] >= 20.0).sum())
        cdd = max_consecutive_days(grp["precip_mm"] < 1.0)
        cwd = max_consecutive_days(grp["precip_mm"] >= 1.0)

        annual_rows.append({
            "station_id": int(grp["station_id"].iloc[0]),
            "station_code": st_code,
            "station_name": grp["station_name"].iloc[0],
            "province": grp["province"].iloc[0],
            "canton": grp["canton"].iloc[0],
            "elevation_m": float(grp["elevation_m"].iloc[0]),
            "year": int(year),
            "annual_precip_mm": round(float(grp["precip_mm"].sum()), 2),
            "annual_temp_mean_c": round(float(grp["temp_mean"].mean()), 3),
            "txx_max_temp_c": round(float(grp["temp_max"].max()), 2),
            "tnn_min_temp_c": round(float(grp["temp_min"].min()), 2),
            "rx1day_mm": round(rx1day, 2),
            "rx5day_mm": round(rx5day, 2),
            "r10mm_days": r10mm,
            "r20mm_days": r20mm,
            "cdd_max_dry_days": cdd,
            "cwd_max_wet_days": cwd,
        })

    df_annual = pd.DataFrame(annual_rows)

    # Pruebas de tendencia Mann-Kendall por estación (2000-2025)
    trend_rows = []
    for st_code, grp in df_annual.groupby("station_code"):
        grp = grp.sort_values("year")
        tau_t, p_t, slope_t, lbl_t = mann_kendall_sen(grp["annual_temp_mean_c"])
        tau_p, p_p, slope_p, lbl_p = mann_kendall_sen(grp["annual_precip_mm"])
        tau_rx, p_rx, slope_rx, lbl_rx = mann_kendall_sen(grp["rx1day_mm"])

        trend_rows.append({
            "station_code": st_code,
            "station_name": grp["station_name"].iloc[0],
            "province": grp["province"].iloc[0],
            "elevation_m": float(grp["elevation_m"].iloc[0]),
            "temp_kendall_tau": tau_t,
            "temp_p_value": p_t,
            "temp_sen_slope_c_yr": slope_t,
            "temp_trend_status": lbl_t,
            "precip_kendall_tau": tau_p,
            "precip_p_value": p_p,
            "precip_sen_slope_mm_yr": slope_p,
            "precip_trend_status": lbl_p,
            "rx1day_sen_slope_mm_yr": slope_rx,
            "rx1day_trend_status": lbl_rx,
        })

    df_trends = pd.DataFrame(trend_rows)
    return df_annual, df_trends


def generate_phase8_figures(
    df_monthly: pd.DataFrame,
    df_annual: pd.DataFrame,
    figures_dir: Path,
) -> List[str]:
    sns.set_theme(style="whitegrid")
    generated = []

    # 1. Evolución temporal de SPI-3 y SPI-12 promedio en Tungurahua vs Chimborazo
    fig, axes = plt.subplots(2, 1, figsize=(12, 7), sharex=True)
    for idx, (col, title) in enumerate([
        ("spi_3", "SPI-3 (Sequía/Exceso Agrícola de Corto Plazo)"),
        ("spi_12", "SPI-12 (Déficit/Exceso Hidrológico Anual)"),
    ]):
        ax = axes[idx]
        prov_spi = df_monthly.groupby(["province", "month_start"], as_index=False)[col].mean()
        sns.lineplot(data=prov_spi, x="month_start", y=col, hue="province", ax=ax)
        ax.axhline(1.5, color="#1f77b4", linestyle="--", linewidth=0.9, label="Umbral Muy Húmedo (+1.5)")
        ax.axhline(-1.5, color="#d62728", linestyle="--", linewidth=0.9, label="Umbral Sequía Severa (-1.5)")
        ax.axhline(0.0, color="black", linewidth=0.7)
        ax.set_title(title)
        ax.set_ylabel("Índice SPI")
    axes[1].set_xlabel("Fecha")
    fig.tight_layout()
    f1 = figures_dir / "01_evolucion_spi3_spi12_provincias.png"
    fig.savefig(f1, dpi=150)
    plt.close(fig)
    generated.append(f1.name)

    # 2. Anomalías térmicas anuales por provincia
    fig, ax = plt.subplots(figsize=(10, 4.8))
    ann_anom = df_monthly.groupby(["province", "year"], as_index=False)["temp_anomaly_c"].mean()
    sns.barplot(data=ann_anom, x="year", y="temp_anomaly_c", hue="province", ax=ax)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_title("Anomalía Anual de Temperatura Media (°C) respecto a la Normal 2000–2025")
    ax.set_xlabel("Año")
    ax.set_ylabel("Anomalía Térmica (°C)")
    plt.xticks(rotation=45)
    fig.tight_layout()
    f2 = figures_dir / "02_anomalias_termicas_anuales.png"
    fig.savefig(f2, dpi=150)
    plt.close(fig)
    generated.append(f2.name)

    # 3. Extremos de precipitación RX5day y R20mm por estación
    fig, ax = plt.subplots(figsize=(11, 5))
    st_ext = (
        df_annual.groupby(["station_code", "province"], as_index=False)[["rx1day_mm", "rx5day_mm"]]
        .max()
        .sort_values("rx5day_mm", ascending=False)
    )
    sns.barplot(data=st_ext, x="station_code", y="rx5day_mm", hue="province", ax=ax)
    ax.set_title("Máximo Histórico de Precipitación Acumulada en 5 Días (RX5day) por Estación")
    ax.set_xlabel("Código de Estación")
    ax.set_ylabel("Precipitación Máxima 5 días (mm)")
    plt.xticks(rotation=45)
    fig.tight_layout()
    f3 = figures_dir / "03_extremos_rx5day_estaciones.png"
    fig.savefig(f3, dpi=150)
    plt.close(fig)
    generated.append(f3.name)

    # 4. Rachas de días secos consecutivos (CDD) vs días húmedos (CWD) por provincia
    fig, ax = plt.subplots(figsize=(9, 4.8))
    sns.boxplot(data=df_annual, x="province", y="cdd_max_dry_days", hue="province", ax=ax, legend=False)
    ax.set_title("Distribución de Rachas Máximas Anuales de Días Secos Consecutivos (CDD)")
    ax.set_xlabel("Provincia")
    ax.set_ylabel("Días Secos Consecutivos Máximos (CDD)")
    fig.tight_layout()
    f4 = figures_dir / "04_rachas_secas_cdd_provincias.png"
    fig.savefig(f4, dpi=150)
    plt.close(fig)
    generated.append(f4.name)

    return generated


def write_climatology_report(
    report_path: Path,
    df_monthly: pd.DataFrame,
    df_annual: pd.DataFrame,
    df_trends: pd.DataFrame,
    figures: List[str],
) -> None:
    # Resumen climatológico por provincia
    prov_summary = (
        df_annual.groupby("province", as_index=False)
        .agg(
            precip_anual_media_mm=("annual_precip_mm", "mean"),
            temp_media_c=("annual_temp_mean_c", "mean"),
            rx1day_max_mm=("rx1day_mm", "max"),
            rx5day_max_mm=("rx5day_mm", "max"),
            cdd_max_dias=("cdd_max_dry_days", "max"),
        )
        .round(2)
    )

    # Top eventos extremos SPI-3 (sequía y exceso)
    worst_drought = df_monthly.nsmallest(5, "spi_3")[
        ["station_code", "station_name", "province", "month_start", "precip_sum_mm", "spi_3", "spi_3_category"]
    ]
    worst_wet = df_monthly.nlargest(5, "spi_3")[
        ["station_code", "station_name", "province", "month_start", "precip_sum_mm", "spi_3", "spi_3_category"]
    ]

    lines = [
        "# Fase 8 – Informe Estadístico, Climatológico e Índice SPI (Etapa III)",
        "",
        f"**Fecha de generación UTC:** `{datetime.now(timezone.utc).isoformat()}`",
        "",
        "## 1. Síntesis Climatológica Provincial (2000–2025)",
        "| Provincia | Precipitación Anual Media (mm) | Temperatura Media (°C) | RX1day Máx (mm) | RX5day Máx (mm) | Racha Seca Máx CDD (días) |",
        "| :--- | :---: | :---: | :---: | :---: | :---: |",
    ]
    for _, r in prov_summary.iterrows():
        lines.append(
            f"| **{r['province']}** | {r['precip_anual_media_mm']} | {r['temp_media_c']} | {r['rx1day_max_mm']} | {r['rx5day_max_mm']} | {r['cdd_max_dias']} |"
        )

    lines.extend([
        "",
        "## 2. Pruebas de Tendencia No Paramétricas (Mann-Kendall y Pendiente de Sen)",
        "| Estación | Provincia | Altitud (m) | Pendiente Temp (°C/año) | Tendencia Temperatura | Pendiente Lluvia (mm/año) | Tendencia Precipitación |",
        "| :--- | :--- | :---: | :---: | :--- | :---: | :--- |",
    ])
    for _, r in df_trends.iterrows():
        lines.append(
            f"| `{r['station_code']}` ({r['station_name']}) | {r['province']} | {int(r['elevation_m'])} | {r['temp_sen_slope_c_yr']:+.4f} | {r['temp_trend_status']} | {r['precip_sen_slope_mm_yr']:+.2f} | {r['precip_trend_status']} |"
        )

    lines.extend([
        "",
        "## 3. Eventos Extremos Detectados mediante SPI-3 (OMM)",
        "### Top 5 Episodios Más Severos de Déficit Hídrico (Sequía)",
        "| Estación | Provincia | Mes | Lluvia Mes (mm) | SPI-3 | Clasificación OMM |",
        "| :--- | :--- | :---: | :---: | :---: | :--- |",
    ])
    for _, r in worst_drought.iterrows():
        lines.append(
            f"| `{r['station_code']}` ({r['station_name']}) | {r['province']} | {str(r['month_start'])[:7]} | {round(r['precip_sum_mm'], 1)} | **{r['spi_3']}** | {r['spi_3_category']} |"
        )

    lines.extend([
        "",
        "### Top 5 Episodios Más Severos de Exceso Pluviométrico (Riesgo de Inundación / Deslizamiento)",
        "| Estación | Provincia | Mes | Lluvia Mes (mm) | SPI-3 | Clasificación OMM |",
        "| :--- | :--- | :---: | :---: | :---: | :--- |",
    ])
    for _, r in worst_wet.iterrows():
        lines.append(
            f"| `{r['station_code']}` ({r['station_name']}) | {r['province']} | {str(r['month_start'])[:7]} | {round(r['precip_sum_mm'], 1)} | **+{r['spi_3']}** | {r['spi_3_category']} |"
        )

    lines.extend([
        "",
        "## 4. Tablas Analíticas Persistidas para ML y GIS (Fases 9 a 12)",
        "- `analytics_monthly_spi`: Series mensuales con anomalías térmicas/pluviométricas y `SPI-1`, `SPI-3`, `SPI-6`, `SPI-12`.",
        "- `analytics_annual_extremes`: Índices anuales ETCCDI (`RX1day`, `RX5day`, `R10mm`, `R20mm`, `CDD`, `CWD`, `TXx`, `TNn`).",
        "- `analytics_station_trends`: Resultados estadísticos Mann-Kendall y pendientes de Sen por estación.",
        "- **Figuras científicas (`reports/phase8_climate_figures/`):** " + ", ".join(f"`{fig}`" for fig in figures),
    ])

    report_path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    root_dir = Path(__file__).resolve().parent.parent.parent
    load_dotenv(root_dir / ".env")

    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        raise RuntimeError("No se encontró DATABASE_URL en .env")

    engine = create_engine(db_url, future=True)

    print("[INFO] 1/5 Extrayendo series diarias validadas desde PostgreSQL + PostGIS...")
    df_daily = fetch_daily_series_from_dw(engine)
    print(f"  [OK] {len(df_daily):,} registros diarios pivotados cargados.")

    print("[INFO] 2/5 Calculando normales, anomalías e Índice SPI (1, 3, 6, 12 meses)...")
    df_monthly = build_monthly_and_spi(df_daily)

    print("[INFO] 3/5 Calculando índices de extremos anuales (ETCCDI) y tendencias Mann-Kendall...")
    df_annual, df_trends = build_annual_extremes_and_trends(df_daily)

    print("[INFO] 4/5 Guardando tablas analíticas en PostgreSQL (analytics_*) y Parquet...")
    out_parquet = root_dir / "data" / "processed" / "analytics"
    out_parquet.mkdir(parents=True, exist_ok=True)

    analytics_tables = {
        "analytics_monthly_spi": df_monthly,
        "analytics_annual_extremes": df_annual,
        "analytics_station_trends": df_trends,
    }
    for tbl_name, df_tbl in analytics_tables.items():
        df_tbl.to_sql(tbl_name, engine, if_exists="replace", index=False)
        df_tbl.to_parquet(out_parquet / f"{tbl_name}.parquet", index=False)
        print(f"  [OK] Tabla '{tbl_name}' guardada ({len(df_tbl):,} filas).")

    print("[INFO] 5/5 Generando figuras científicas e informe climatológico...")
    figures = generate_phase8_figures(
        df_monthly,
        df_annual,
        root_dir / "reports" / "phase8_climate_figures",
    )
    report_path = root_dir / "docs" / "08_climatology" / "01_informe_climatologico_spi.md"
    write_climatology_report(report_path, df_monthly, df_annual, df_trends, figures)

    print(f"[OK] Fase 8 completada. Informe disponible en: {report_path}")


if __name__ == "__main__":
    main()