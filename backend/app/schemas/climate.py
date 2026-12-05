from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    database_connected: bool
    models_loaded: bool
    regressor_name: Optional[str] = None
    classifier_name: Optional[str] = None


class ScenarioSimulationRequest(BaseModel):
    station_code: str = Field(..., example="M0258", description="Código oficial de la estación (ej. M0258, M0030)")
    precip_today_mm: float = Field(12.5, ge=0.0, le=500.0, description="Precipitación acumulada hoy (mm)")
    precip_roll_3d_mm: float = Field(28.0, ge=0.0, le=1000.0, description="Lluvia acumulada últimos 3 días (mm)")
    precip_roll_7d_mm: float = Field(54.0, ge=0.0, le=1500.0, description="Lluvia acumulada últimos 7 días (mm)")
    antecedent_precip_index_k85: float = Field(42.0, ge=0.0, le=1000.0, description="Índice de saturación antecedente API (k=0.85)")
    temp_mean_c: float = Field(14.8, ge=-10.0, le=45.0, description="Temperatura media diaria (°C)")
    rel_humidity_pct: float = Field(86.0, ge=0.0, le=100.0, description="Humedad relativa media (%)")
    prev_month_spi_3: float = Field(1.15, ge=-4.5, le=4.5, description="SPI-3 del mes anterior")


class PredictionResponse(BaseModel):
    station_code: str
    station_name: str
    province: str
    canton: str
    elevation_m: float
    slope_mean_500m_deg: float
    reference_date: str
    mode: str
    predicted_precip_3d_mm: float
    compound_hazard_probability: float
    decision_threshold: float
    alert_triggered: bool
    alert_level: str
    advisory_message: str
    model_metadata: Dict[str, Any]