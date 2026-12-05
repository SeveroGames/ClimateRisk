from typing import Any, Dict, Optional
import pandas as pd
from fastapi import APIRouter, HTTPException, Query
from backend.app.core.config import settings
from backend.app.core.database import check_db_connection, engine
from backend.app.schemas.climate import (
    HealthResponse,
    PredictionResponse,
    ScenarioSimulationRequest,
)
from backend.app.services.ml_inference import ml_service

router = APIRouter()


@router.get("/health", response_model=HealthResponse, tags=["Sistema"])
def health_check() -> HealthResponse:
    return HealthResponse(
        status="ok",
        service=settings.PROJECT_NAME,
        version=settings.VERSION,
        database_connected=check_db_connection(),
        models_loaded=ml_service.loaded,
        regressor_name=ml_service.reg_bundle["model_name"] if ml_service.reg_bundle else None,
        classifier_name=ml_service.clf_bundle["model_name"] if ml_service.clf_bundle else None,
    )


@router.get("/stations", tags=["Estaciones y Territorio"])
def list_stations(province: Optional[str] = Query(None, description="Filtrar por provincia: Tungurahua o Chimborazo")) -> Dict[str, Any]:
    query = """
    SELECT
        s.station_code,
        s.station_name,
        s.station_type,
        l.province_name AS province,
        l.canton_name AS canton,
        s.latitude,
        s.longitude,
        g.dem_elevation_m,
        g.slope_mean_500m_deg,
        g.tpi_value,
        g.landform_class,
        t.temp_sen_slope_c_yr,
        t.temp_trend_status,
        t.precip_sen_slope_mm_yr,
        t.precip_trend_status,
        e.reg_rmse_mm AS test_rmse_mm,
        e.clf_f1 AS test_f1_score
    FROM dim_station s
    JOIN dim_location l ON s.location_id = l.location_id
    LEFT JOIN gis_station_terrain g ON s.station_code = g.station_code
    LEFT JOIN analytics_station_trends t ON s.station_code = t.station_code
    LEFT JOIN ml_station_error_audit e ON s.station_code = e.station_code
    ORDER BY l.province_name, s.station_code
    """
    df = pd.read_sql_query(query, engine)
    if province:
        df = df[df["province"].str.lower() == province.strip().lower()]
    return {"count": len(df), "stations": df.to_dict(orient="records")}


@router.get("/stations/geojson", tags=["Estaciones y Territorio"])
def stations_geojson(province: Optional[str] = Query(None)) -> Dict[str, Any]:
    data = list_stations(province=province)
    features = []
    for st in data["stations"]:
        features.append({
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [st["longitude"], st["latitude"]],
            },
            "properties": st,
        })
    return {"type": "FeatureCollection", "features": features}


@router.get("/stations/{station_code}/climate-history", tags=["Climatología e Índice SPI"])
def get_station_climate_history(
    station_code: str,
    start_year: int = Query(2015, ge=2000, le=2025),
    end_year: int = Query(2025, ge=2000, le=2025),
) -> Dict[str, Any]:
    code = station_code.strip().upper()
    query = """
    SELECT
        month_start,
        year,
        month,
        precip_sum_mm,
        temp_mean_c,
        temp_anomaly_c,
        precip_anomaly_pct,
        rainy_days_1mm,
        heavy_rain_days_10mm,
        spi_1,
        spi_3,
        spi_6,
        spi_12,
        spi_3_category
    FROM analytics_monthly_spi
    WHERE station_code = %(code)s
      AND year BETWEEN %(y0)s AND %(y1)s
    ORDER BY month_start ASC
    """
    df = pd.read_sql_query(query, engine, params={"code": code, "y0": start_year, "y1": end_year})
    if df.empty:
        raise HTTPException(status_code=404, detail=f"No existen registros mensuales para la estación {code}")

    df["month_start"] = df["month_start"].astype(str).str[:10]
    df = df.where(pd.notnull(df), None)
    return {"station_code": code, "records_count": len(df), "series": df.to_dict(orient="records")}


@router.get("/gis/territorial-grid/geojson", tags=["GIS y Susceptibilidad"])
def territorial_grid_geojson(
    min_landslide_risk: float = Query(0.0, ge=0.0, le=1.0),
    limit: int = Query(1500, ge=10, le=5000),
) -> Dict[str, Any]:
    query = """
    SELECT
        cell_id,
        longitude,
        latitude,
        elevation_m,
        slope_deg,
        tpi_value,
        idw_annual_precip_mm,
        idw_rx5day_mm,
        idw_temp_mean_c,
        topo_landslide_susceptibility,
        topo_flood_susceptibility
    FROM gis_territorial_grid
    WHERE topo_landslide_susceptibility >= %(min_risk)s
    ORDER BY topo_landslide_susceptibility DESC
    LIMIT %(lim)s
    """
    df = pd.read_sql_query(query, engine, params={"min_risk": min_landslide_risk, "lim": limit})
    features = [
        {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [row["longitude"], row["latitude"]]},
            "properties": row,
        }
        for row in df.to_dict(orient="records")
    ]
    return {"type": "FeatureCollection", "count": len(features), "features": features}


@router.get("/models/overview", tags=["Machine Learning y SHAP"])
def models_overview() -> Dict[str, Any]:
    runs_df = pd.read_sql_query("SELECT * FROM ml_experiment_runs", engine).where(lambda d: pd.notnull(d), None)
    shap_df = pd.read_sql_query("SELECT * FROM ml_feature_importance_shap LIMIT 15", engine)
    return {
        "registry": ml_service.registry,
        "benchmarks": runs_df.to_dict(orient="records"),
        "top_15_shap_features": shap_df.to_dict(orient="records"),
    }


@router.get("/predict/station/{station_code}", response_model=PredictionResponse, tags=["Predicción en Tiempo Real"])
def predict_latest_station_state(station_code: str) -> PredictionResponse:
    try:
        result = ml_service.predict_for_station(station_code=station_code, simulation=None)
        return PredictionResponse(**result)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/predict/simulate", response_model=PredictionResponse, tags=["Predicción en Tiempo Real"])
def simulate_climate_scenario(payload: ScenarioSimulationRequest) -> PredictionResponse:
    try:
        result = ml_service.predict_for_station(station_code=payload.station_code, simulation=payload)
        return PredictionResponse(**result)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))