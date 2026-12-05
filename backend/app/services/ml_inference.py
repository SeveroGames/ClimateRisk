import json
from typing import Any, Dict, Optional
import joblib
import numpy as np
import pandas as pd
from backend.app.core.config import settings
from backend.app.schemas.climate import ScenarioSimulationRequest


class ModelInferenceService:
    def __init__(self) -> None:
        self.reg_bundle: Optional[Dict[str, Any]] = None
        self.clf_bundle: Optional[Dict[str, Any]] = None
        self.registry: Dict[str, Any] = {}
        self.latest_station_features: Dict[str, pd.Series] = {}
        self.loaded: bool = False

    def load_artifacts(self) -> None:
        reg_path = settings.ARTIFACTS_DIR / "best_precip_3d_regressor.joblib"
        clf_path = settings.ARTIFACTS_DIR / "best_compound_hazard_classifier.joblib"

        if reg_path.exists() and clf_path.exists():
            self.reg_bundle = joblib.load(reg_path)
            self.clf_bundle = joblib.load(clf_path)

        if settings.REGISTRY_PATH.exists():
            self.registry = json.loads(settings.REGISTRY_PATH.read_text(encoding="utf-8"))

        if settings.FEATURES_TEST_PATH.exists():
            df_test = pd.read_parquet(settings.FEATURES_TEST_PATH)
            df_test = df_test.sort_values(["station_code", "date"])
            for st_code, grp in df_test.groupby("station_code"):
                self.latest_station_features[str(st_code)] = grp.iloc[-1]

        self.loaded = self.reg_bundle is not None and self.clf_bundle is not None

    @staticmethod
    def _compute_alert_level(prob: float, threshold: float, precip_3d: float) -> tuple[str, str]:
        if prob >= max(threshold * 1.4, 0.75) or (prob >= threshold and precip_3d >= 35.0):
            return (
                "ROJO",
                "Alerta Alta: Saturación hídrica crítica y probabilidad elevada de lluvia intensa a 3 días. Activar monitoreo preventivo en laderas y quebradas.",
            )
        if prob >= threshold:
            return (
                "NARANJA",
                "Alerta Moderada-Alta: Se supera el umbral óptimo de riesgo hidro-topográfico a 72 horas. Vigilar drenajes y vías expuestas.",
            )
        if prob >= threshold * 0.65 or precip_3d >= 18.0:
            return (
                "AMARILLO",
                "Vigilancia Preventiva: Acumulación pluviométrica moderada prevista en las próximas 72 horas.",
            )
        return (
            "VERDE",
            "Condición Normal: Sin señales críticas de exceso pluviométrico compuesto para las próximas 72 horas.",
        )

    def predict_for_station(
        self,
        station_code: str,
        simulation: Optional[ScenarioSimulationRequest] = None,
    ) -> Dict[str, Any]:
        if not self.loaded:
            raise RuntimeError("Los artefactos de Machine Learning no están cargados en memoria.")

        code = station_code.strip().upper()
        if code not in self.latest_station_features:
            raise KeyError(f"Estación '{code}' no encontrada en el catálogo operativo.")

        base_row = self.latest_station_features[code].copy()
        feature_cols = self.clf_bundle["feature_cols"]
        X_row = pd.DataFrame([base_row[feature_cols].to_dict()])

        mode = "latest_observed_state"
        if simulation is not None:
            mode = "what_if_scenario_simulation"
            X_row.loc[0, "precip_mm"] = simulation.precip_today_mm
            X_row.loc[0, "precip_roll_sum_3d"] = simulation.precip_roll_3d_mm
            X_row.loc[0, "precip_roll_sum_7d"] = simulation.precip_roll_7d_mm
            X_row.loc[0, "antecedent_precip_index_k85"] = simulation.antecedent_precip_index_k85
            X_row.loc[0, "temp_mean"] = simulation.temp_mean_c
            X_row.loc[0, "rel_humidity"] = simulation.rel_humidity_pct
            X_row.loc[0, "prev_month_spi_3"] = simulation.prev_month_spi_3

            # Recalcular interacciones físicas Clima x Relieve coherentes con la simulación
            slope_norm = np.clip(float(X_row.loc[0, "slope_mean_500m_deg"]) / 45.0, 0.0, 1.5)
            valley_factor = max(-float(X_row.loc[0, "tpi_value"]), 0.0) / 20.0
            X_row.loc[0, "interact_slope_x_precip7d"] = slope_norm * simulation.precip_roll_7d_mm
            X_row.loc[0, "interact_valley_x_precip3d"] = valley_factor * simulation.precip_roll_3d_mm

        pred_precip_3d = float(np.clip(self.reg_bundle["estimator"].predict(X_row)[0], 0.0, None))
        prob_hazard = float(self.clf_bundle["estimator"].predict_proba(X_row)[0, 1])
        threshold = float(self.clf_bundle["optimal_threshold"])
        alert_triggered = bool(prob_hazard >= threshold)
        alert_level, advisory = self._compute_alert_level(prob_hazard, threshold, pred_precip_3d)

        return {
            "station_code": code,
            "station_name": str(base_row["station_name"]),
            "province": str(base_row["province"]),
            "canton": str(base_row["canton"]),
            "elevation_m": round(float(base_row["dem_elevation_m"]), 1),
            "slope_mean_500m_deg": round(float(base_row["slope_mean_500m_deg"]), 2),
            "reference_date": str(base_row["date"])[:10],
            "mode": mode,
            "predicted_precip_3d_mm": round(pred_precip_3d, 2),
            "compound_hazard_probability": round(prob_hazard, 4),
            "decision_threshold": round(threshold, 4),
            "alert_triggered": alert_triggered,
            "alert_level": alert_level,
            "advisory_message": advisory,
            "model_metadata": {
                "regressor": self.reg_bundle["model_name"],
                "classifier": self.clf_bundle["model_name"],
                "registry_run_id": self.registry.get("run_id"),
            },
        }


ml_service = ModelInferenceService()