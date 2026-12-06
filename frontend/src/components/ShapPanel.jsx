import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid } from "recharts";

export default function ShapPanel({ modelsOverview }) {
  const topShap = (modelsOverview?.top_15_shap_features || []).slice(0, 10);
  const regMeta = modelsOverview?.registry?.best_regression_model;
  const clfMeta = modelsOverview?.registry?.best_classification_model;

  return (
    <div className="shap-card">
      <div className="panel-header">
        <h3>Explicabilidad Física SHAP (Top 10 Predictoras) y Auditoría de Modelos</h3>
        <span className="badge-neutral">Test 2024–2025</span>
      </div>

      {regMeta && clfMeta && (
        <div className="model-kpi-strip">
          <div className="mini-kpi">
            <span>Modelo Lluvia 3d</span>
            <strong>{regMeta.model_name}</strong>
            <small>RMSE Test: {regMeta.test_rmse} mm | Skill: +{regMeta.skill_score_vs_persist_pct}%</small>
          </div>
          <div className="mini-kpi">
            <span>Clasificador Alerta</span>
            <strong>{clfMeta.model_name}</strong>
            <small>ROC-AUC: {clfMeta.test_roc_auc} | PR-AUC: {clfMeta.test_pr_auc} | F1: {clfMeta.test_f1}</small>
          </div>
        </div>
      )}

      {topShap.length > 0 && (
        <ResponsiveContainer width="100%" height={270}>
          <BarChart
            data={topShap}
            layout="vertical"
            margin={{ top: 5, right: 20, left: 40, bottom: 5 }}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis type="number" tick={{ fontSize: 11 }} />
            <YAxis dataKey="feature_name" type="category" width={155} tick={{ fontSize: 11 }} />
            <Tooltip />
            <Bar
              dataKey="mean_abs_shap_clf_logit"
              name="Impacto Medio |SHAP| (Alerta Compuesta)"
              fill="#0f766e"
              radius={[0, 4, 4, 0]}
            />
          </BarChart>
        </ResponsiveContainer>
      )}
    </div>
  );
}