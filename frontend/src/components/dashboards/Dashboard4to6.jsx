import { useState } from "react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from "recharts";
import { Compass } from "lucide-react";
import RiskMap from "../RiskMap";

/* ============================================================================
   DASHBOARD 4: ANÁLISIS GEOESPACIAL EN VIVO
   ============================================================================ */
export function Dashboard4Geospatial({ stationsGeoJson, gridGeoJson, selectedStationCode, onSelectStation }) {
  const [activeLayers, setActiveLayers] = useState({
    stations: true,
    precipIdw: true,
    demElevation: true,
    slope: true,
    hydroNetwork: true,
    landCover: false,
    floodZones: true,
  });

  const toggleLayer = (key) => setActiveLayers((prev) => ({ ...prev, [key]: !prev[key] }));
  const stations = (stationsGeoJson?.features || []).map((f) => f.properties);
  const selectedSt = stations.find((s) => s.station_code === selectedStationCode) || stations[0];

  return (
    <div className="d4-split-layout">
      <div className="card-panel" style={{ display: "flex", flexDirection: "column" }}>
        <div className="panel-header">
          <h3>Visor Geoespacial Multicapa (PostGIS EPSG:4326)</h3>
          <span className="badge-neutral">● EN VIVO · DEM 30m + Malla 2.5km</span>
        </div>

        <div className="layer-toggles-bar">
          {[
            ["stations", "Estaciones"],
            ["precipIdw", "Precipitación IDW"],
            ["demElevation", "Elevación DEM 30m"],
            ["slope", "Pendiente (°)"],
            ["hydroNetwork", "Red Hidrográfica"],
            ["landCover", "Cobertura Suelo"],
            ["floodZones", "Áreas Inundación"],
          ].map(([key, label]) => (
            <label key={key} className="layer-chip">
              <input type="checkbox" checked={activeLayers[key]} onChange={() => toggleLayer(key)} />
              {label}
            </label>
          ))}
        </div>

        <RiskMap
          stationsGeoJson={activeLayers.stations ? stationsGeoJson : null}
          gridGeoJson={gridGeoJson}
          selectedStationCode={selectedStationCode}
          onSelectStation={onSelectStation}
          showGridLayer={activeLayers.precipIdw || activeLayers.slope || activeLayers.floodZones}
          riskLayerMode={activeLayers.floodZones && !activeLayers.slope ? "flood" : "landslide"}
          height="580px"
        />
      </div>

      <div className="module-stack">
        <div className="card-panel">
          <h3>Perfil Morfométrico y Telemetría del Punto Seleccionado</h3>
          {selectedSt && (
            <div className="geo-meta-grid">
              <div className="mini-kpi">
                <span>Estación / Provincia / Cantón</span>
                <strong>{selectedSt.station_name}</strong>
                <small>{selectedSt.province} · Cantón {selectedSt.canton}</small>
              </div>
              <div className="mini-kpi">
                <span>Elevación Copernicus DEM 30m</span>
                <strong>{selectedSt.dem_elevation_m} m s.n.m.</strong>
                <small>TPI: {selectedSt.tpi_value} ({selectedSt.landform_class})</small>
              </div>
              <div className="mini-kpi">
                <span>Telemetría Actual (Temp / Lluvia)</span>
                <strong>{selectedSt.live_temp_c ?? 13.2} °C · {selectedSt.live_precip_mmh ?? 0.0} mm/h</strong>
                <small>Caudal est.: {selectedSt.live_discharge_m3s ?? 15.6} m³/s</small>
              </div>
              <div className="mini-kpi">
                <span>Pendiente Media (Radio 500m)</span>
                <strong>{selectedSt.slope_mean_500m_deg}°</strong>
                <small>Cuenca Pastaza–Chambo · GeoTIFF 30m</small>
              </div>
            </div>
          )}
        </div>

        <div className="card-panel">
          <div className="panel-header">
            <h3>Caudal Estimado en Tiempo Real (m³/s) vs Pendiente (°) por Estación</h3>
            <span className="d1-pill">STREAM</span>
          </div>
          <ResponsiveContainer width="100%" height={320}>
            <BarChart data={stations}>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
              <XAxis dataKey="station_code" stroke="#94a3b8" tick={{ fontSize: 11 }} />
              <YAxis stroke="#94a3b8" tick={{ fontSize: 11 }} />
              <Tooltip contentStyle={{ backgroundColor: "#18181d", borderColor: "#383844", color: "#fff" }} />
              <Legend />
              <Bar dataKey="live_discharge_m3s" name="Caudal en Vivo (m³/s)" fill="#38bdf8" radius={[4, 4, 0, 0]} animationDuration={550} />
              <Bar dataKey="slope_mean_500m_deg" name="Pendiente 500m (°)" fill="#ff5a43" radius={[4, 4, 0, 0]} animationDuration={550} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}

/* ============================================================================
   DASHBOARD 5: EVENTOS EXTREMOS Y ANOMALÍAS EN VIVO
   ============================================================================ */
export function Dashboard5Extremes({ extremesData }) {
  const counts = extremesData?.severity_counts || {};
  const meth = extremesData?.methodology || {};
  const tempDist = extremesData?.temporal_distribution || [];
  const topEvents = extremesData?.top_extreme_events || [];

  return (
    <div className="module-stack">
      <div className="d5-severity-row">
        <div className="sev-card red">
          <span>Sequías Severas / Extremas</span>
          <strong>{counts.severe_drought_months ?? 0}</strong>
          <small>Meses-estación con SPI-3 ≤ -1.5</small>
        </div>
        <div className="sev-card blue">
          <span>Excesos Pluviométricos Severos</span>
          <strong>{counts.extreme_wet_months ?? 0}</strong>
          <small>Meses-estación con SPI-3 ≥ +1.5</small>
        </div>
        <div className="sev-card amber">
          <span>Lluvias Torrenciales (RX1day)</span>
          <strong>{counts.intense_rx1day_station_years ?? 0}</strong>
          <small>Años-estación con RX1day ≥ 35 mm</small>
        </div>
      </div>

      <div className="card-panel meth-box">
        <strong>Método de Identificación:</strong> {meth.method_name} |{" "}
        <strong>Período Base:</strong> {meth.baseline_period} |{" "}
        <strong>Incertidumbre / Confianza:</strong> {meth.confidence_level}
      </div>

      <div className="card-panel">
        <div className="panel-header">
          <h3>Distribución Temporal de Extremos (RX1day, RX5day y Rachas Secas CDD)</h3>
          <span className="d1-pill">● ACTUALIZACIÓN CONTINUA</span>
        </div>
        <ResponsiveContainer width="100%" height={290}>
          <LineChart data={tempDist}>
            <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
            <XAxis dataKey="year" stroke="#94a3b8" tick={{ fontSize: 11 }} />
            <YAxis stroke="#94a3b8" tick={{ fontSize: 11 }} />
            <Tooltip contentStyle={{ backgroundColor: "#18181d", borderColor: "#383844", color: "#fff" }} />
            <Legend />
            <Line type="monotone" dataKey="rx5day_max_mm" name="RX5day Máx Anual (mm)" stroke="#38bdf8" strokeWidth={2} animationDuration={550} />
            <Line type="monotone" dataKey="rx1day_max_mm" name="RX1day Máx Anual (mm)" stroke="#ff5a43" strokeWidth={2} animationDuration={550} />
            <Line type="monotone" dataKey="cdd_max_days" name="Racha Seca Máx CDD (días)" stroke="#f59e0b" strokeWidth={1.8} animationDuration={550} />
          </LineChart>
        </ResponsiveContainer>
      </div>

      <div className="card-panel">
        <div className="panel-header">
          <h3>Episodios Extremos Identificados, Estaciones Involucradas e Intervalo de Confianza (95%)</h3>
        </div>
        <div className="table-scroll">
          <table className="clean-table">
            <thead>
              <tr>
                <th>Estación</th>
                <th>Provincia</th>
                <th>Mes</th>
                <th>Lluvia Mes (mm)</th>
                <th>Anomalía (%)</th>
                <th>SPI-3</th>
                <th>IC 95% SPI</th>
                <th>Clasificación OMM</th>
              </tr>
            </thead>
            <tbody>
              {topEvents.map((ev, idx) => (
                <tr key={idx}>
                  <td><strong>{ev.station_code}</strong> – {ev.station_name}</td>
                  <td>{ev.province}</td>
                  <td>{ev.month_start}</td>
                  <td>{ev.precip_sum_mm}</td>
                  <td>{ev.precip_anomaly_pct > 0 ? `+${ev.precip_anomaly_pct}%` : `${ev.precip_anomaly_pct}%`}</td>
                  <td><strong>{ev.spi_3}</strong></td>
                  <td>[{ev.ci_95_lower}, {ev.ci_95_upper}]</td>
                  <td>{ev.spi_3_category}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

/* ============================================================================
   DASHBOARD 6: SUSCEPTIBILIDAD TERRITORIAL Y SOSTENIBILIDAD AMBIENTAL EN VIVO
   Diseño Cartográfico Dual (Panel a: 1:50,000 | Panel b: 1:10,000)
   ============================================================================ */
export function Dashboard6Susceptibility({ stationsGeoJson, gridGeoJson, selectedStationCode, onSelectStation }) {
  const meta = gridGeoJson?.spatial_metadata || {};

  return (
    <div className="module-stack">
      <div className="mbg-plate-container">
        <div className="mbg-dual-grid">
          {/* PANEL A: SUSCEPTIBILIDAD A DESLIZAMIENTOS (ESCALA 1:50,000) */}
          <div className="mbg-panel-box">
            <div className="mbg-panel-topbar">
              <span className="mbg-letter">a</span>
              <div className="mbg-scale-block">
                <div className="mbg-scale-ruler">
                  <span>0</span>
                  <span>2.5</span>
                  <span>5 km</span>
                </div>
                <strong>ESCALA CARTOGRÁFICA: 1:50,000 (EN VIVO)</strong>
                <small>PROYECCIÓN WGS 84 / UTM ZONA 17S</small>
              </div>
              <div className="mbg-compass-badge" title="Norte Geográfico">
                <Compass size={26} />
                <span>N</span>
              </div>
            </div>

            <div className="mbg-map-frame">
              <RiskMap
                stationsGeoJson={stationsGeoJson}
                gridGeoJson={gridGeoJson}
                selectedStationCode={selectedStationCode}
                onSelectStation={onSelectStation}
                showGridLayer={true}
                riskLayerMode="landslide"
                cartographicTheme="mbg-landslide"
                height="550px"
              />
            </div>

            <div className="mbg-legend-footer">
              <div className="mbg-inset-box">
                <span className="mbg-inset-title">MAPA DE UBICACIÓN</span>
                <div className="mbg-inset-graphic">
                  <div className="inset-region">SIERRA CENTRO ECUADOR</div>
                  <div className="inset-focus-box">Tungurahua · Chimborazo</div>
                </div>
              </div>

              <div className="mbg-legend-col">
                <span className="mbg-legend-heading">Susceptibilidad a Deslizamientos</span>
                <div className="mbg-legend-item">
                  <i className="swatch" style={{ backgroundColor: "#dc2626" }} /> Alta Susceptibilidad
                </div>
                <div className="mbg-legend-item">
                  <i className="swatch" style={{ backgroundColor: "#15803d" }} /> Moderada Susceptibilidad
                </div>
                <div className="mbg-legend-item">
                  <i className="swatch" style={{ backgroundColor: "#facc15" }} /> Baja Susceptibilidad
                </div>
                <div className="mbg-legend-item">
                  <i className="line-swatch red-road" /> Red Vial Principal
                </div>
                <div className="mbg-legend-item">
                  <i className="line-swatch blue-river" /> Red Hidrográfica
                </div>
                <div className="mbg-legend-item">
                  <i className="line-swatch dashed-bound" /> Límite Provincial / Cantonal
                </div>
              </div>
            </div>
          </div>

          {/* PANEL B: SUSCEPTIBILIDAD COMBINADA INUNDACIÓN + DESLIZAMIENTO (ESCALA 1:10,000) */}
          <div className="mbg-panel-box">
            <div className="mbg-panel-topbar">
              <span className="mbg-letter">b</span>
              <div className="mbg-scale-block">
                <div className="mbg-scale-ruler">
                  <span>0</span>
                  <span>2.5</span>
                  <span>5 km</span>
                </div>
                <strong>ESCALA DETALLADA: 1:10,000 (EN VIVO)</strong>
                <small>PROYECCIÓN WGS 84 / UTM ZONA 17S</small>
              </div>
              <div className="mbg-compass-badge" title="Norte Geográfico">
                <Compass size={26} />
                <span>N</span>
              </div>
            </div>

            <div className="mbg-map-frame">
              <RiskMap
                stationsGeoJson={stationsGeoJson}
                gridGeoJson={gridGeoJson}
                selectedStationCode={selectedStationCode}
                onSelectStation={onSelectStation}
                showGridLayer={true}
                riskLayerMode="flood"
                cartographicTheme="mbg-combined"
                height="550px"
              />
            </div>

            <div className="mbg-legend-footer two-legends">
              <div className="mbg-legend-col">
                <span className="mbg-legend-heading">Susceptibilidad a Inundaciones</span>
                <div className="mbg-legend-item">
                  <i className="swatch" style={{ backgroundColor: "#1e3a8a" }} /> Muy Alta
                </div>
                <div className="mbg-legend-item">
                  <i className="swatch" style={{ backgroundColor: "#2563eb" }} /> Alta
                </div>
                <div className="mbg-legend-item">
                  <i className="swatch" style={{ backgroundColor: "#7e22ce" }} /> Moderada
                </div>
                <div className="mbg-legend-item">
                  <i className="line-swatch red-road" /> Vías Principales
                </div>
                <div className="mbg-legend-item">
                  <i className="line-swatch blue-river" /> Drenajes y Quebradas
                </div>
              </div>

              <div className="mbg-legend-col">
                <span className="mbg-legend-heading">Susceptibilidad Mov. en Masa</span>
                <div className="mbg-legend-item">
                  <i className="swatch" style={{ backgroundColor: "#b91c1c" }} /> Muy Alta
                </div>
                <div className="mbg-legend-item">
                  <i className="swatch" style={{ backgroundColor: "#e11d48" }} /> Alta
                </div>
                <div className="mbg-legend-item">
                  <i className="swatch" style={{ backgroundColor: "#4ade80" }} /> Moderada
                </div>
                <div className="mbg-legend-item">
                  <i className="swatch" style={{ backgroundColor: "#fde047" }} /> Baja
                </div>
                <div className="mbg-legend-item">
                  <i className="swatch hatched" /> Trayectoria Flujo Detritos
                </div>
              </div>
            </div>
          </div>
        </div>

        <div className="mbg-figure-caption">
          <div>
            <strong>a.</strong> Mapa regional de susceptibilidad a deslizamientos para Tungurahua y Chimborazo a escala 1:50,000 (Copernicus DEM 30m + IDW RX5day).
          </div>
          <div>
            <strong>b.</strong> Mapa integrado de amenaza por inundaciones y movimientos en masa a escala detallada 1:10,000 (Modelado Morfométrico PostGIS + ML ClimateRisk).
          </div>
        </div>
      </div>

      <div className="card-panel">
        <h3>Ficha Técnica Metodológica, Resolución Espacial y Limitaciones del Resultado</h3>
        <div className="geo-meta-grid">
          <div className="mini-kpi">
            <span>Variables Utilizadas</span>
            <strong>{(meta.variables || []).join(" · ")}</strong>
          </div>
          <div className="mini-kpi">
            <span>Metodología y Modelo Empleado</span>
            <strong>{meta.methodology}</strong>
          </div>
          <div className="mini-kpi">
            <span>Resolución Espacial y Fecha</span>
            <strong>{meta.dem_resolution} / Malla {meta.grid_resolution}</strong>
            <small>Generado: {meta.generated_at}</small>
          </div>
          <div className="mini-kpi">
            <span>Limitaciones del Resultado</span>
            <small>{meta.limitations}</small>
          </div>
        </div>
      </div>
    </div>
  );
}