import {
  ResponsiveContainer,
  LineChart,
  Line,
  BarChart,
  Bar,
  ComposedChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ReferenceLine,
} from "recharts";
import RiskMap from "../RiskMap";

/* ============================================================================
   DASHBOARD 1: OVERVIEW (Centro de Comando Ejecutivo en Tiempo Real)
   ============================================================================ */
export function Dashboard1Overview({ overviewData, stationsGeoJson, selectedStationCode, onSelectStation }) {
  const kpis = overviewData?.kpis || {};
  const annual = overviewData?.annual_evolution || [];
  const monthly = overviewData?.monthly_comparison || [];

  const yearMap = {};
  annual.forEach((r) => {
    if (!yearMap[r.year]) yearMap[r.year] = { year: r.year };
    if (r.province === "Tungurahua") {
      yearMap[r.year].temp_tung = r.temp_mean_c;
      yearMap[r.year].precip_tung = r.precip_total_mm;
    } else {
      yearMap[r.year].temp_chim = r.temp_mean_c;
      yearMap[r.year].precip_chim = r.precip_total_mm;
    }
  });
  const annualSeries = Object.values(yearMap);

  const monthMap = {};
  monthly.forEach((r) => {
    if (!monthMap[r.month]) monthMap[r.month] = { month: `Mes ${r.month}` };
    if (r.province === "Tungurahua") monthMap[r.month].tungurahua = r.precip_mean_mm;
    else monthMap[r.month].chimborazo = r.precip_mean_mm;
  });
  const monthlySeries = Object.values(monthMap);

  return (
    <div className="d1-command-shell">
      <div className="d1-kpi-row">
        <div className="d1-kpi-box">
          <span>Registros Climáticos</span>
          <strong>{(kpis.total_records || 0).toLocaleString()}</strong>
          <small>Series validadas DW</small>
        </div>
        <div className="d1-kpi-box">
          <span>Estaciones Monitoreadas</span>
          <strong>{kpis.monitored_stations || 15}</strong>
          <small>Tungurahua y Chimborazo</small>
        </div>
        <div className="d1-kpi-box">
          <span>Precipitación Acumulada</span>
          <strong>{(kpis.accumulated_precip_mm || 0).toLocaleString()} mm</strong>
          <small>Período seleccionado</small>
        </div>
        <div className="d1-kpi-box">
          <span>Temperatura Media</span>
          <strong>{kpis.mean_temperature_c || 0} °C</strong>
          <small>Promedio regional 2m</small>
        </div>
        <div className="d1-kpi-box alert">
          <span>Eventos Extremos (SPI)</span>
          <strong>{kpis.extreme_events_count || 0}</strong>
          <small>Meses |SPI-3| ≥ 1.5</small>
        </div>
        <div className="d1-kpi-box">
          <span>Última Actualización</span>
          <strong style={{ fontSize: "0.95rem", color: "#6ee7b7" }}>
            {kpis.last_updated_utc || "VIVO"}
          </strong>
          <small>Sincronizado PostGIS</small>
        </div>
      </div>

      <div className="d1-main-grid">
        <div className="d1-dark-card">
          <div className="d1-card-head">
            <h4>Mapa General de Estaciones Hidrometeorológicas (PostGIS)</h4>
            <span className="d1-pill">● EN VIVO · EPSG:4326</span>
          </div>
          <RiskMap
            stationsGeoJson={stationsGeoJson}
            gridGeoJson={null}
            selectedStationCode={selectedStationCode}
            onSelectStation={onSelectStation}
            showGridLayer={false}
            riskLayerMode="landslide"
            darkMode={true}
            height="620px"
          />
        </div>

        <div className="d1-right-charts">
          <div className="d1-dark-card">
            <div className="d1-card-head">
              <h4>Evolución Anual de Temperatura Media (°C) – Tungurahua vs Chimborazo</h4>
              <span className="d1-pill">STREAM</span>
            </div>
            <ResponsiveContainer width="100%" height={275}>
              <LineChart data={annualSeries}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                <XAxis dataKey="year" stroke="#94a3b8" tick={{ fontSize: 11 }} />
                <YAxis stroke="#94a3b8" tick={{ fontSize: 11 }} domain={["auto", "auto"]} />
                <Tooltip contentStyle={{ backgroundColor: "#18181d", borderColor: "#383844", color: "#fff" }} />
                <Legend />
                <Line
                  type="monotone"
                  dataKey="temp_tung"
                  name="Tungurahua (°C)"
                  stroke="#38bdf8"
                  strokeWidth={2.2}
                  animationDuration={650}
                />
                <Line
                  type="monotone"
                  dataKey="temp_chim"
                  name="Chimborazo (°C)"
                  stroke="#f59e0b"
                  strokeWidth={2.2}
                  animationDuration={650}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>

          <div className="d1-dark-card">
            <div className="d1-card-head">
              <h4>Precipitación Mensual Media y Comparación entre Provincias (mm)</h4>
              <span className="d1-pill">STREAM</span>
            </div>
            <ResponsiveContainer width="100%" height={275}>
              <BarChart data={monthlySeries}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                <XAxis dataKey="month" stroke="#94a3b8" tick={{ fontSize: 11 }} />
                <YAxis stroke="#94a3b8" tick={{ fontSize: 11 }} />
                <Tooltip contentStyle={{ backgroundColor: "#18181d", borderColor: "#383844", color: "#fff" }} />
                <Legend />
                <Bar dataKey="tungurahua" name="Tungurahua (mm)" fill="#ff5a43" radius={[4, 4, 0, 0]} animationDuration={650} />
                <Bar dataKey="chimborazo" name="Chimborazo (mm)" fill="#10b981" radius={[4, 4, 0, 0]} animationDuration={650} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}

/* ============================================================================
   DASHBOARD 2: MONITOREO CLIMÁTICO EN TIEMPO REAL
   ============================================================================ */
export function Dashboard2ClimateMonitoring({ dailyData, stationsList }) {
  const s = dailyData?.summary || {};
  const series = dailyData?.daily_series || [];
  const comp = dailyData?.station_comparison || [];

  return (
    <div className="module-stack">
      <div className="d2-strip-kpis">
        <div className="d2-kpi">
          <span>Precipitación Acumulada</span>
          <strong>{s.precip_accumulated_mm ?? 0} mm</strong>
        </div>
        <div className="d2-kpi">
          <span>Temperatura Media</span>
          <strong>{s.temp_mean_c ?? 0} °C</strong>
        </div>
        <div className="d2-kpi">
          <span>Temp. Máxima / Mínima</span>
          <strong>{s.temp_max_abs_c ?? 0}° / {s.temp_min_abs_c ?? 0}°</strong>
        </div>
        <div className="d2-kpi">
          <span>Humedad Relativa Media</span>
          <strong>{s.rel_humidity_mean_pct ?? 0} %</strong>
        </div>
        <div className="d2-kpi">
          <span>Velocidad del Viento</span>
          <strong>{s.wind_speed_mean_ms ?? 0} m/s</strong>
        </div>
      </div>

      <div className="card-panel">
        <div className="panel-header">
          <h3>Análisis Continuo: Precipitación (mm) vs Temperaturas Máxima, Media y Mínima (°C)</h3>
          <span className="badge-neutral">● EN VIVO · Estación {dailyData?.station_code}</span>
        </div>
        <ResponsiveContainer width="100%" height={330}>
          <ComposedChart data={series}>
            <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
            <XAxis dataKey="date" stroke="#94a3b8" tick={{ fontSize: 11 }} minTickGap={25} />
            <YAxis yAxisId="left" stroke="#94a3b8" label={{ value: "Lluvia (mm)", angle: -90, position: "insideLeft", fontSize: 11, fill: "#94a3b8" }} />
            <YAxis yAxisId="right" orientation="right" stroke="#94a3b8" label={{ value: "Temp (°C)", angle: 90, position: "insideRight", fontSize: 11, fill: "#94a3b8" }} />
            <Tooltip contentStyle={{ backgroundColor: "#18181d", borderColor: "#383844", color: "#fff" }} />
            <Legend />
            <Bar yAxisId="left" dataKey="precip_mm" name="Precipitación (mm)" fill="#38bdf8" barSize={6} isAnimationActive={false} />
            <Line yAxisId="right" type="monotone" dataKey="temp_max" name="Temp. Máxima (°C)" stroke="#ff5a43" dot={false} strokeWidth={1.6} isAnimationActive={false} />
            <Line yAxisId="right" type="monotone" dataKey="temp_mean" name="Temp. Media (°C)" stroke="#facc15" dot={false} strokeWidth={1.8} isAnimationActive={false} />
            <Line yAxisId="right" type="monotone" dataKey="temp_min" name="Temp. Mínima (°C)" stroke="#10b981" dot={false} strokeWidth={1.6} isAnimationActive={false} />
          </ComposedChart>
        </ResponsiveContainer>
      </div>

      <div className="two-col-grid">
        <div className="card-panel">
          <div className="panel-header">
            <h3>Comparación de Precipitación Acumulada entre Estaciones (mm)</h3>
            <span className="d1-pill">EN VIVO</span>
          </div>
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={comp}>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
              <XAxis dataKey="station_code" stroke="#94a3b8" tick={{ fontSize: 11 }} />
              <YAxis stroke="#94a3b8" tick={{ fontSize: 11 }} />
              <Tooltip contentStyle={{ backgroundColor: "#18181d", borderColor: "#383844", color: "#fff" }} />
              <Bar dataKey="total_precip_mm" name="Lluvia Acumulada (mm)" fill="#ff5a43" radius={[4, 4, 0, 0]} animationDuration={500} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="card-panel">
          <div className="panel-header">
            <h3>Análisis de Tendencias Históricas (Mann-Kendall y Pendiente de Sen)</h3>
          </div>
          <div className="table-scroll">
            <table className="clean-table">
              <thead>
                <tr>
                  <th>Estación</th>
                  <th>Provincia</th>
                  <th>Tend. Temp (°C/año)</th>
                  <th>Estado Térmico</th>
                  <th>Tend. Lluvia (mm/año)</th>
                </tr>
              </thead>
              <tbody>
                {stationsList.map((st) => (
                  <tr key={st.station_code}>
                    <td><strong>{st.station_code}</strong> – {st.station_name}</td>
                    <td>{st.province}</td>
                    <td>{st.temp_sen_slope_c_yr > 0 ? `+${st.temp_sen_slope_c_yr}` : st.temp_sen_slope_c_yr}</td>
                    <td>{st.temp_trend_status}</td>
                    <td>{st.precip_sen_slope_mm_yr > 0 ? `+${st.precip_sen_slope_mm_yr}` : st.precip_sen_slope_mm_yr}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}

/* ============================================================================
   DASHBOARD 3: HIDROLOGÍA EN TIEMPO REAL
   ============================================================================ */
export function Dashboard3Hydrology({ hydroData, stationsGeoJson, selectedStationCode, onSelectStation }) {
  const series = hydroData?.hydro_series || [];
  const basins = hydroData?.basin_distribution || [];
  const peaks = hydroData?.extreme_peaks || [];

  return (
    <div className="module-stack">
      <div className="d3-blue-banner">
        <div>
          <h3>MONITOREO HIDROMÉTRICO EN VIVO DE COTAS Y CAUDALES – ESTACIÓN {hydroData?.station_code}</h3>
          <small>{hydroData?.methodology_note}</small>
        </div>
        <span className="badge-light">● STREAMING HIDROMÉTRICO</span>
      </div>

      <div className="card-panel">
        <div className="panel-header">
          <h3>Relación Lluvia – Caudal (m³/s) y Nivel de Río (m)</h3>
          <span className="d1-pill">TELEMETRÍA CONTINUA</span>
        </div>
        <ResponsiveContainer width="100%" height={300}>
          <ComposedChart data={series}>
            <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
            <XAxis dataKey="date" stroke="#94a3b8" tick={{ fontSize: 11 }} minTickGap={22} />
            <YAxis yAxisId="left" stroke="#94a3b8" label={{ value: "Caudal (m³/s) / Nivel (m)", angle: -90, position: "insideLeft", fontSize: 11, fill: "#94a3b8" }} />
            <YAxis yAxisId="right" orientation="right" reversed stroke="#94a3b8" label={{ value: "Lluvia (mm)", angle: 90, position: "insideRight", fontSize: 11, fill: "#94a3b8" }} />
            <Tooltip contentStyle={{ backgroundColor: "#18181d", borderColor: "#383844", color: "#fff" }} />
            <Legend />
            <ReferenceLine yAxisId="left" y={38} stroke="#ff5a43" strokeDasharray="4 4" label={{ value: "Umbral Crecida", fill: "#ff5a43", fontSize: 11 }} />
            <Bar yAxisId="right" dataKey="precip_mm" name="Precipitación (mm)" fill="#60a5fa" barSize={6} isAnimationActive={false} />
            <Area yAxisId="left" type="monotone" dataKey="discharge_m3s" name="Caudal (m³/s)" fill="rgba(56, 189, 248, 0.25)" stroke="#38bdf8" strokeWidth={2} isAnimationActive={false} />
            <Line yAxisId="left" type="monotone" dataKey="river_level_m" name="Nivel de Río (m)" stroke="#facc15" dot={false} strokeWidth={1.8} isAnimationActive={false} />
          </ComposedChart>
        </ResponsiveContainer>
      </div>

      <div className="three-col-grid">
        <div className="card-panel">
          <h4>Distribución por Cuencas y Subcuencas</h4>
          <table className="clean-table">
            <thead>
              <tr>
                <th>Cuenca</th>
                <th>Área (km²)</th>
                <th>Caudal Medio</th>
                <th>Cota Máx</th>
              </tr>
            </thead>
            <tbody>
              {basins.map((b) => (
                <tr key={b.basin}>
                  <td><strong>{b.basin}</strong><br /><small>{b.province}</small></td>
                  <td>{b.area_km2}</td>
                  <td>{b.mean_discharge_m3s} m³/s</td>
                  <td>{b.peak_level_m} m</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="card-panel">
          <h4>Registros Hidrológicos Extremos Identificados</h4>
          {peaks.length === 0 ? (
            <p className="muted-text">No se superó el umbral de crecida de 38 m³/s en el período reciente.</p>
          ) : (
            <table className="clean-table">
              <thead>
                <tr>
                  <th>Fecha</th>
                  <th>Lluvia (mm)</th>
                  <th>Nivel (m)</th>
                  <th>Caudal (m³/s)</th>
                </tr>
              </thead>
              <tbody>
                {peaks.slice(0, 8).map((p) => (
                  <tr key={p.date}>
                    <td>{p.date}</td>
                    <td>{p.precip_mm}</td>
                    <td>{p.river_level_m}</td>
                    <td><strong style={{ color: "#ff5a43" }}>{p.discharge_m3s}</strong></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>

        <div className="card-panel">
          <h4>Ubicación Estaciones Hidrométricas (EN VIVO)</h4>
          <RiskMap
            stationsGeoJson={stationsGeoJson}
            gridGeoJson={null}
            selectedStationCode={selectedStationCode}
            onSelectStation={onSelectStation}
            showGridLayer={false}
            riskLayerMode="flood"
            darkMode={true}
            height="340px"
          />
        </div>
      </div>
    </div>
  );
}