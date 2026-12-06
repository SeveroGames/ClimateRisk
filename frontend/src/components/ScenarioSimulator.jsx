import { useState, useEffect } from "react";
import { AlertTriangle, CloudRain, Play, RotateCcw } from "lucide-react";

const ALERT_COLORS = {
  VERDE: { bg: "#dcfce7", border: "#16a34a", text: "#14532d" },
  AMARILLO: { bg: "#fef9c3", border: "#ca8a04", text: "#713f12" },
  NARANJA: { bg: "#ffedd5", border: "#ea580c", text: "#7c2d12" },
  ROJO: { bg: "#fee2e2", border: "#dc2626", text: "#7f1d1d" },
};

export default function ScenarioSimulator({
  stationCode,
  prediction,
  onRunSimulation,
  onResetLatest,
  loadingPred,
}) {
  const [form, setForm] = useState({
    precip_today_mm: 18.0,
    precip_roll_3d_mm: 36.0,
    precip_roll_7d_mm: 68.0,
    antecedent_precip_index_k85: 52.0,
    temp_mean_c: 15.2,
    rel_humidity_pct: 88.0,
    prev_month_spi_3: 1.25,
  });

  useEffect(() => {
    // Mantener sincronizada la estación seleccionada
  }, [stationCode]);

  const handleChange = (field, value) => {
    setForm((prev) => ({ ...prev, [field]: parseFloat(value) || 0 }));
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    onRunSimulation({ station_code: stationCode, ...form });
  };

  const styleAlert = ALERT_COLORS[prediction?.alert_level] || ALERT_COLORS.VERDE;

  return (
    <div className="simulator-card">
      <div className="panel-header">
        <h3>
          <CloudRain size={18} /> Pronóstico ML a 72 Horas y Simulador Hidrometeorológico
        </h3>
        <span className="badge-neutral">
          {prediction?.mode === "what_if_scenario_simulation" ? "Escenario Simulado" : "Estado Base"}
        </span>
      </div>

      {prediction && (
        <div
          className="alert-banner"
          style={{
            backgroundColor: styleAlert.bg,
            borderColor: styleAlert.border,
            color: styleAlert.text,
          }}
        >
          <div className="alert-top-row">
            <span className="alert-pill" style={{ backgroundColor: styleAlert.border, color: "#fff" }}>
              <AlertTriangle size={14} /> NIVEL {prediction.alert_level}
            </span>
            <span>
              Lluvia 3d prevista: <strong>{prediction.predicted_precip_3d_mm} mm</strong> | Prob. Riesgo:{" "}
              <strong>{(prediction.compound_hazard_probability * 100).toFixed(1)}%</strong> (Umbral:{" "}
              {(prediction.decision_threshold * 100).toFixed(1)}%)
            </span>
          </div>
          <p className="alert-msg">{prediction.advisory_message}</p>
        </div>
      )}

      <form onSubmit={handleSubmit} className="sim-form-grid">
        <label>
          Lluvia hoy (mm): <strong>{form.precip_today_mm}</strong>
          <input
            type="range"
            min="0"
            max="120"
            step="1"
            value={form.precip_today_mm}
            onChange={(e) => handleChange("precip_today_mm", e.target.value)}
          />
        </label>

        <label>
          Acumulado 3 días (mm): <strong>{form.precip_roll_3d_mm}</strong>
          <input
            type="range"
            min="0"
            max="200"
            step="2"
            value={form.precip_roll_3d_mm}
            onChange={(e) => handleChange("precip_roll_3d_mm", e.target.value)}
          />
        </label>

        <label>
          Acumulado 7 días (mm): <strong>{form.precip_roll_7d_mm}</strong>
          <input
            type="range"
            min="0"
            max="350"
            step="5"
            value={form.precip_roll_7d_mm}
            onChange={(e) => handleChange("precip_roll_7d_mm", e.target.value)}
          />
        </label>

        <label>
          Saturación Suelo API (k=0.85): <strong>{form.antecedent_precip_index_k85}</strong>
          <input
            type="range"
            min="0"
            max="180"
            step="2"
            value={form.antecedent_precip_index_k85}
            onChange={(e) => handleChange("antecedent_precip_index_k85", e.target.value)}
          />
        </label>

        <label>
          Humedad Relativa (%): <strong>{form.rel_humidity_pct}%</strong>
          <input
            type="range"
            min="40"
            max="100"
            step="1"
            value={form.rel_humidity_pct}
            onChange={(e) => handleChange("rel_humidity_pct", e.target.value)}
          />
        </label>

        <label>
          SPI-3 Mes Anterior: <strong>{form.prev_month_spi_3}</strong>
          <input
            type="range"
            min="-3"
            max="3"
            step="0.1"
            value={form.prev_month_spi_3}
            onChange={(e) => handleChange("prev_month_spi_3", e.target.value)}
          />
        </label>

        <div className="sim-actions">
          <button type="submit" className="btn-primary" disabled={loadingPred}>
            <Play size={15} /> {loadingPred ? "Calculando..." : "Simular Escenario"}
          </button>
          <button type="button" className="btn-secondary" onClick={onResetLatest} disabled={loadingPred}>
            <RotateCcw size={15} /> Restaurar Último Dato
          </button>
        </div>
      </form>
    </div>
  );
}