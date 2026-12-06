import { useState } from "react";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from "recharts";
import { Download, FileSpreadsheet, FileText, Printer } from "lucide-react";
import ScenarioSimulator from "../ScenarioSimulator";
import { climateApi } from "../../services/api";

/* ============================================================================
   DASHBOARD 7: MACHINE LEARNING (ROC, Matriz Confusión, SHAP - Referencia Imagen 7)
   ============================================================================ */
export function Dashboard7MachineLearning({
  modelsOverview,
  selectedStationCode,
  prediction,
  onRunSimulation,
  onResetLatest,
  loadingPred,
}) {
  const regMeta = modelsOverview?.registry?.best_regression_model || {};
  const clfMeta = modelsOverview?.registry?.best_classification_model || {};
  const cm = modelsOverview?.confusion_matrix || { tn: 0, fp: 0, fn: 0, tp: 0 };
  const rocPts = modelsOverview?.roc_curve_points || [];
  const topShap = (modelsOverview?.top_15_shap_features || []).slice(0, 10);
  const benchmarks = modelsOverview?.benchmarks || [];

  return (
    <div className="module-stack">
      <div className="d7-gauges-row">
        <div className="gauge-card">
          <span>F1-Score (Test)</span>
          <strong>{((clfMeta.test_f1 || 0) * 100).toFixed(1)}%</strong>
          <small>{clfMeta.model_name} (v1.0)</small>
        </div>
        <div className="gauge-card">
          <span>Precision / Recall</span>
          <strong>{((clfMeta.test_precision || 0) * 100).toFixed(1)}% / {((clfMeta.test_recall || 0) * 100).toFixed(1)}%</strong>
          <small>Umbral óptimo: {clfMeta.optimal_threshold_val}</small>
        </div>
        <div className="gauge-card">
          <span>ROC-AUC / PR-AUC</span>
          <strong>{clfMeta.test_roc_auc} / {clfMeta.test_pr_auc}</strong>
          <small>Partición ciega 2024–2025</small>
        </div>
        <div className="gauge-card">
          <span>Regresión MAE / RMSE</span>
          <strong>{regMeta.test_mae} / {regMeta.test_rmse} mm</strong>
          <small>{regMeta.model_name} (Skill +{regMeta.skill_score_vs_persist_pct}%)</small>
        </div>
      </div>

      <div className="two-col-grid">
        <div className="card-panel">
          <h3>Curva ROC (Receiver Operating Characteristic)</h3>
          <ResponsiveContainer width="100%" height={240}>
            <LineChart data={rocPts}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="fpr" label={{ value: "FPR", position: "insideBottom", offset: -2, fontSize: 11 }} />
              <YAxis label={{ value: "TPR (Recall)", angle: -90, position: "insideLeft", fontSize: 11 }} />
              <Tooltip />
              <Line type="monotone" dataKey="tpr" name="Curva ROC Modelo" stroke="#0284c7" strokeWidth={2.5} />
            </LineChart>
          </ResponsiveContainer>
        </div>

        <div className="card-panel">
          <h3>Matriz de Confusión (Conjunto Test 2024–2025)</h3>
          <div className="cm-grid">
            <div className="cm-header">Predicho \ Real</div>
            <div className="cm-header">Negativo (0)</div>
            <div className="cm-header">Positivo (1)</div>

            <div className="cm-header">Negativo (0)</div>
            <div className="cm-cell tn">TN<br /><strong>{cm.tn.toLocaleString()}</strong></div>
            <div className="cm-cell fp">FP<br /><strong>{cm.fp.toLocaleString()}</strong></div>

            <div className="cm-header">Positivo (1)</div>
            <div className="cm-cell fn">FN<br /><strong>{cm.fn.toLocaleString()}</strong></div>
            <div className="cm-cell tp">TP<br /><strong>{cm.tp.toLocaleString()}</strong></div>
          </div>
        </div>
      </div>

      <div className="two-col-grid">
        <div className="card-panel">
          <h3>Importancia Física de Variables (Valores SHAP)</h3>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={topShap} layout="vertical" margin={{ left: 35 }}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis type="number" tick={{ fontSize: 11 }} />
              <YAxis dataKey="feature_name" type="category" width={150} tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="mean_abs_shap_clf_logit" name="|SHAP| Clasificación" fill="#2563eb" />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="card-panel">
          <h3>Comparación de Modelos Entrenados (Benchmarks)</h3>
          <div className="table-scroll">
            <table className="clean-table">
              <thead>
                <tr>
                  <th>Pista</th>
                  <th>Modelo</th>
                  <th>Test RMSE</th>
                  <th>Test ROC-AUC</th>
                  <th>Test F1</th>
                </tr>
              </thead>
              <tbody>
                {benchmarks.map((b, i) => (
                  <tr key={i}>
                    <td>{b.track}</td>
                    <td><strong>{b.model_name}</strong></td>
                    <td>{b.test_rmse ?? "-"}</td>
                    <td>{b.test_roc_auc ?? "-"}</td>
                    <td>{b.test_f1 ?? "-"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <ScenarioSimulator
        stationCode={selectedStationCode}
        prediction={prediction}
        onRunSimulation={onRunSimulation}
        onResetLatest={onResetLatest}
        loadingPred={loadingPred}
      />
    </div>
  );
}

/* ============================================================================
   DASHBOARD 8: REPORTES Y EXPORTACIÓN MULTI-FORMATO
   ============================================================================ */
export function Dashboard8Reports({ reportsHistory, onRefreshHistory }) {
  const [repProvince, setRepProvince] = useState("");
  const [startYear, setStartYear] = useState(2020);
  const [endYear, setEndYear] = useState(2025);
  const [selectedVars, setSelectedVars] = useState(["precip_mm", "temp_mean", "spi_3", "spi_12"]);

  const toggleVar = (v) => {
    setSelectedVars((prev) => (prev.includes(v) ? prev.filter((x) => x !== v) : [...prev, v]));
  };

  const triggerDownload = (fmt) => {
    const url = climateApi.getExportUrl(fmt, repProvince, startYear, endYear);
    window.open(url, "_blank");
    setTimeout(onRefreshHistory, 800);
  };

  return (
    <div className="module-stack">
      <div className="card-panel">
        <div className="panel-header">
          <h3>Generador de Informes Técnicos y Exportación de Datos</h3>
          <span className="badge-neutral">CSV · Excel (.xlsx) · PDF</span>
        </div>

        <div className="sim-form-grid">
          <label>
            Provincia del Informe:
            <select value={repProvince} onChange={(e) => setRepProvince(e.target.value)} className="white-select">
              <option value="">Ambas Provincias (Tungurahua y Chimborazo)</option>
              <option value="Tungurahua">Tungurahua</option>
              <option value="Chimborazo">Chimborazo</option>
            </select>
          </label>

          <label>
            Año Inicial:
            <input type="number" min="2000" max="2025" value={startYear} onChange={(e) => setStartYear(e.target.value)} className="white-select" />
          </label>

          <label>
            Año Final:
            <input type="number" min="2000" max="2025" value={endYear} onChange={(e) => setEndYear(e.target.value)} className="white-select" />
          </label>
        </div>

        <div className="layer-toggles-bar" style={{ marginTop: "12px" }}>
          {[
            ["precip_mm", "Precipitación Mensual"],
            ["temp_mean", "Temperatura Media"],
            ["spi_3", "Índice SPI-3"],
            ["spi_12", "Índice SPI-12"],
          ].map(([k, lbl]) => (
            <label key={k} className="layer-chip">
              <input type="checkbox" checked={selectedVars.includes(k)} onChange={() => toggleVar(k)} />
              {lbl}
            </label>
          ))}
        </div>

        <div className="sim-actions" style={{ marginTop: "14px" }}>
          <button type="button" className="btn-primary" onClick={() => triggerDownload("csv")}>
            <Download size={15} /> Exportar CSV
          </button>
          <button type="button" className="btn-primary" style={{ backgroundColor: "#15803d" }} onClick={() => triggerDownload("xlsx")}>
            <FileSpreadsheet size={15} /> Exportar Excel (.xlsx)
          </button>
          <button type="button" className="btn-secondary" onClick={() => window.print()}>
            <Printer size={15} /> Generar PDF / Imprimir Vista
          </button>
        </div>
      </div>

      <div className="card-panel">
        <div className="panel-header">
          <h3><FileText size={16} /> Historial de Reportes Generados</h3>
        </div>
        <table className="clean-table">
          <thead>
            <tr>
              <th>ID Reporte</th>
              <th>Fecha UTC</th>
              <th>Territorio</th>
              <th>Período</th>
              <th>Variables</th>
              <th>Formato</th>
              <th>Estado</th>
            </tr>
          </thead>
          <tbody>
            {reportsHistory.map((r) => (
              <tr key={r.report_id}>
                <td><strong>{r.report_id}</strong></td>
                <td>{r.generated_at}</td>
                <td>{r.province}</td>
                <td>{r.period}</td>
                <td>{r.variables}</td>
                <td>{r.format}</td>
                <td><span className="badge-neutral">{r.status}</span></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

/* ============================================================================
   DASHBOARD 9: ADMINISTRACIÓN Y CALIDAD DE DATOS (QA & ETL)
   ============================================================================ */
export function Dashboard9AdminQA({ adminData }) {
  const kpis = adminData?.qa_kpis || {};
  const users = adminData?.users_roles || [];
  const sources = adminData?.data_sources || [];
  const etl = adminData?.etl_history || [];
  const qaReports = adminData?.quality_reports || [];

  return (
    <div className="module-stack">
      <div className="kpi-grid">
        <div className="kpi-card">
          <span>Completitud Global Datos</span>
          <strong>{kpis.global_completeness_pct ?? 100}%</strong>
          <small>Series validadas en DW</small>
        </div>
        <div className="kpi-card">
          <span>Datasets Importados</span>
          <strong>{kpis.imported_datasets_count ?? 0}</strong>
          <small>Con verificación SHA-256</small>
        </div>
        <div className="kpi-card">
          <span>Duplicados Detectados</span>
          <strong>{kpis.duplicates_detected ?? 0}</strong>
          <small>Control de unicidad estación-fecha</small>
        </div>
        <div className="kpi-card">
          <span>Registros Fuera de Rango</span>
          <strong>{kpis.out_of_range_rejected ?? 0}</strong>
          <small>Filtros físicos OMM aplicados</small>
        </div>
      </div>

      <div className="two-col-grid">
        <div className="card-panel">
          <h3>Usuarios y Roles del Sistema</h3>
          <table className="clean-table">
            <thead>
              <tr>
                <th>Usuario</th>
                <th>Correo</th>
                <th>Rol</th>
                <th>Estado</th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.email}>
                  <td><strong>{u.user}</strong></td>
                  <td>{u.email}</td>
                  <td>{u.role}</td>
                  <td><span className="badge-neutral">{u.status}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="card-panel">
          <h3>Catálogo de Fuentes de Datos Integradas</h3>
          <table className="clean-table">
            <thead>
              <tr>
                <th>Código</th>
                <th>Institución</th>
                <th>Resolución</th>
                <th>Licencia</th>
              </tr>
            </thead>
            <tbody>
              {sources.map((s) => (
                <tr key={s.source_code}>
                  <td><strong>{s.source_code}</strong></td>
                  <td>{s.institution}</td>
                  <td>{s.spatial_resolution}</td>
                  <td>{s.license_type}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="card-panel">
        <h3>Historial de Ejecuciones ETL y Errores de Procesamiento</h3>
        <table className="clean-table">
          <thead>
            <tr>
              <th>Execution ID</th>
              <th>Pipeline</th>
              <th>Inicio UTC</th>
              <th>Estado</th>
              <th>Extraídos</th>
              <th>Cargados</th>
              <th>Rechazados</th>
            </tr>
          </thead>
          <tbody>
            {etl.map((e) => (
              <tr key={e.execution_id}>
                <td><strong>{e.execution_id}</strong></td>
                <td>{e.pipeline_name}</td>
                <td>{String(e.started_at_utc).slice(0, 19)}</td>
                <td><strong>{e.status}</strong></td>
                <td>{e.records_extracted}</td>
                <td>{e.records_loaded}</td>
                <td>{e.records_rejected}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="card-panel">
        <h3>Auditoría de Integridad por Archivo Importado (SHA-256)</h3>
        <div className="table-scroll">
          <table className="clean-table">
            <thead>
              <tr>
                <th>Fuente</th>
                <th>Archivo</th>
                <th>Completitud (%)</th>
                <th>Duplicados</th>
                <th>Rechazados</th>
                <th>Huella SHA-256</th>
              </tr>
            </thead>
            <tbody>
              {qaReports.map((q) => (
                <tr key={q.report_id}>
                  <td>{q.source_code}</td>
                  <td>{q.file_name}</td>
                  <td>{q.completeness_pct}%</td>
                  <td>{q.duplicates_removed}</td>
                  <td>{q.out_of_range_rejected}</td>
                  <td><code>{String(q.file_sha256).slice(0, 16)}...</code></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}