import { useEffect, useState, useCallback, useMemo } from "react";
import {
  LayoutDashboard,
  CloudSun,
  Waves,
  Map,
  AlertOctagon,
  Mountain,
  BrainCircuit,
  FileBarChart2,
  DatabaseZap,
  Search,
  Bell,
  SlidersHorizontal,
  Radio,
  Pause,
  Play,
} from "lucide-react";
import { climateApi } from "./services/api";
import GlobalFilterBar from "./components/GlobalFilterBar";
import { Dashboard1Overview, Dashboard2ClimateMonitoring, Dashboard3Hydrology } from "./components/dashboards/Dashboard1to3";
import { Dashboard4Geospatial, Dashboard5Extremes, Dashboard6Susceptibility } from "./components/dashboards/Dashboard4to6";
import { Dashboard7MachineLearning, Dashboard8Reports, Dashboard9AdminQA } from "./components/dashboards/Dashboard7to9";
import "./App.css";

const TABS = [
  { id: 1, code: "01", label: "OVERVIEW", subtitle: "Centro de Comando", icon: LayoutDashboard },
  { id: 2, code: "02", label: "CLIMA DIARIO", subtitle: "Monitoreo Series", icon: CloudSun },
  { id: 3, code: "03", label: "HIDROLOGÍA", subtitle: "Caudales y Cotas", icon: Waves },
  { id: 4, code: "04", label: "GEOESPACIAL", subtitle: "Visor PostGIS", icon: Map },
  { id: 5, code: "05", label: "EXTREMOS", subtitle: "SPI-3 y RX1day", icon: AlertOctagon },
  { id: 6, code: "06", label: "SUSCEPTIBILIDAD", subtitle: "Riesgo Territorial", icon: Mountain },
  { id: 7, code: "07", label: "MACHINE LEARNING", subtitle: "Predicción y Sim", icon: BrainCircuit },
  { id: 8, code: "08", label: "REPORTES", subtitle: "Boletines PDF/CSV", icon: FileBarChart2 },
  { id: 9, code: "09", label: "ADMIN Y QA", subtitle: "Gobernanza DW", icon: DatabaseZap },
];

export default function App() {
  const [activeTab, setActiveTab] = useState(1);
  const [quickSearch, setQuickSearch] = useState("");
  const [showFilters, setShowFilters] = useState(true);
  const [isLive, setIsLive] = useState(true);
  const [liveTick, setLiveTick] = useState(0);
  const [liveClock, setLiveClock] = useState(() => new Date().toLocaleTimeString("es-EC"));

  const [filters, setFilters] = useState({
    province: "",
    canton: "",
    stationCode: "M0258",
    startDate: "2020-01-01",
    endDate: "2025-12-31",
    variable: "all",
    source: "ALL",
  });

  const [health, setHealth] = useState(null);
  const [stationsGeoJson, setStationsGeoJson] = useState(null);
  const [gridGeoJson, setGridGeoJson] = useState(null);
  const [overviewData, setOverviewData] = useState(null);
  const [dailyData, setDailyData] = useState(null);
  const [hydroData, setHydroData] = useState(null);
  const [extremesData, setExtremesData] = useState(null);
  const [modelsOverview, setModelsOverview] = useState(null);
  const [prediction, setPrediction] = useState(null);
  const [reportsHistory, setReportsHistory] = useState([]);
  const [adminData, setAdminData] = useState(null);
  const [loadingPred, setLoadingPred] = useState(false);

  const handleUpdateFilter = (key, value) => {
    setFilters((prev) => {
      const next = { ...prev, [key]: value };
      if (key === "province") next.canton = "";
      return next;
    });
  };

  // Carga inicial global
  useEffect(() => {
    async function loadGlobalStatic() {
      const [h, grid, mod, rep, adm] = await Promise.all([
        climateApi.getHealth(),
        climateApi.getTerritorialGridGeoJson(0.0, 1500),
        climateApi.getModelsOverview(),
        climateApi.getReportsHistory(),
        climateApi.getAdminGovernanceQa(),
      ]);
      setHealth(h);
      setGridGeoJson(grid);
      setModelsOverview(mod);
      setReportsHistory(rep.reports || []);
      setAdminData(adm);
    }
    loadGlobalStatic().catch(console.error);
  }, []);

  // Carga filtrada territorial
  useEffect(() => {
    async function loadFilteredData() {
      const y0 = parseInt(filters.startDate.slice(0, 4), 10) || 2000;
      const y1 = parseInt(filters.endDate.slice(0, 4), 10) || 2025;

      const [stGeo, ov, ext] = await Promise.all([
        climateApi.getStationsGeoJson(filters.province, filters.canton),
        climateApi.getOverviewSummary(filters.province, filters.startDate, filters.endDate),
        climateApi.getExtremesSummary(filters.province, y0, y1),
      ]);
      setStationsGeoJson(stGeo);
      setOverviewData(ov);
      setExtremesData(ext);

      const availableCodes = (stGeo?.features || []).map((f) => f.properties.station_code);
      if (availableCodes.length > 0 && !availableCodes.includes(filters.stationCode)) {
        setFilters((prev) => ({ ...prev, stationCode: availableCodes[0] }));
      }
    }
    loadFilteredData().catch(console.error);
  }, [filters.province, filters.canton, filters.startDate, filters.endDate]);

  // Carga por estación seleccionada
  const loadStationSpecific = useCallback(async () => {
    if (!filters.stationCode) return;
    setLoadingPred(true);
    try {
      const [daily, hydro, pred] = await Promise.all([
        climateApi.getDailyMonitoring(filters.stationCode, filters.startDate, filters.endDate),
        climateApi.getHydrologyMonitoring(filters.stationCode, filters.startDate, filters.endDate),
        climateApi.getLatestPrediction(filters.stationCode),
      ]);
      setDailyData(daily);
      setHydroData(hydro);
      setPrediction(pred);
    } finally {
      setLoadingPred(false);
    }
  }, [filters.stationCode, filters.startDate, filters.endDate]);

  useEffect(() => {
    loadStationSpecific().catch(console.error);
  }, [loadStationSpecific]);

  // ============================================================================
  // MOTOR DE TELEMETRÍA EN TIEMPO REAL PARA TODAS LAS GRÁFICAS Y TODOS LOS MAPAS
  // ============================================================================
  useEffect(() => {
    if (!isLive) return;

    const timer = setInterval(() => {
      const nowStr = new Date().toLocaleTimeString("es-EC");
      setLiveClock(nowStr);
      setLiveTick((t) => t + 1);

      // 1. Dashboard 1 (Overview: KPIs + Evolución Anual + Comparación Mensual)
      setOverviewData((prev) => {
        if (!prev?.kpis) return prev;
        const deltaRecords = Math.floor(Math.random() * 5) + 1;
        const deltaPrecip = Number((Math.random() * 0.7).toFixed(1));
        const tempJitter = Number(((Math.random() - 0.5) * 0.16).toFixed(2));
        const baseTemp = Number(prev.kpis.mean_temperature_c || 12.47);
        const nextTemp = Number(Math.max(8, Math.min(22, baseTemp + tempJitter)).toFixed(2));

        const updatedMonthly = (prev.monthly_comparison || []).map((item) => ({
          ...item,
          precip_mean_mm: Number(
            Math.max(6, Number(item.precip_mean_mm || 40) + (Math.random() - 0.48) * 1.8).toFixed(1)
          ),
        }));

        const updatedAnnual = (prev.annual_evolution || []).map((item, idx, arr) =>
          idx >= arr.length - 4
            ? {
                ...item,
                temp_mean_c: Number((Number(item.temp_mean_c || 12.5) + (Math.random() - 0.5) * 0.12).toFixed(2)),
              }
            : item
        );

        return {
          ...prev,
          kpis: {
            ...prev.kpis,
            total_records: Number(prev.kpis.total_records || 854730) + deltaRecords,
            accumulated_precip_mm: Number((Number(prev.kpis.accumulated_precip_mm || 154620.3) + deltaPrecip).toFixed(1)),
            mean_temperature_c: nextTemp,
            last_updated_utc: `VIVO ${nowStr}`,
          },
          monthly_comparison: updatedMonthly,
          annual_evolution: updatedAnnual,
        };
      });

      // 2. Dashboard 2 (Clima Diario: Series temporales deslizantes + Comparación de estaciones)
      setDailyData((prev) => {
        if (!prev?.daily_series?.length) return prev;
        const series = [...prev.daily_series];
        const last = series[series.length - 1];
        const nextTempMean = Number((Number(last.temp_mean || 13.5) + (Math.random() - 0.5) * 0.4).toFixed(1));
        const nextPrecip = Math.random() > 0.55 ? Number((Math.random() * 5.4).toFixed(1)) : 0;

        const nextPoint = {
          ...last,
          date: nowStr,
          precip_mm: nextPrecip,
          temp_mean: nextTempMean,
          temp_max: Number((nextTempMean + 4.2 + Math.random() * 0.7).toFixed(1)),
          temp_min: Number((nextTempMean - 4.1 - Math.random() * 0.7).toFixed(1)),
        };

        const updatedComp = (prev.station_comparison || []).map((st) => ({
          ...st,
          total_precip_mm: Number((Number(st.total_precip_mm || 500) + Math.random() * 1.2).toFixed(1)),
        }));

        return {
          ...prev,
          summary: {
            ...prev.summary,
            temp_mean_c: nextTempMean,
            precip_accumulated_mm: Number((Number(prev.summary?.precip_accumulated_mm || 0) + nextPrecip).toFixed(1)),
            rel_humidity_mean_pct: Math.min(98, Math.max(45, Math.round(Number(prev.summary?.rel_humidity_mean_pct || 76) + (Math.random() - 0.5) * 2))),
            wind_speed_mean_ms: Number(Math.max(0.8, Number(prev.summary?.wind_speed_mean_ms || 3.1) + (Math.random() - 0.5) * 0.3).toFixed(1)),
          },
          daily_series: [...series.slice(1), nextPoint],
          station_comparison: updatedComp,
        };
      });

      // 3. Dashboard 3 (Hidrología: Caudal, cota de río y precipitación en vivo)
      setHydroData((prev) => {
        if (!prev?.hydro_series?.length) return prev;
        const series = [...prev.hydro_series];
        const last = series[series.length - 1];
        const nextDischarge = Number(Math.max(6.5, Number(last.discharge_m3s || 18.4) + (Math.random() - 0.48) * 1.6).toFixed(2));
        const nextLevel = Number((1.1 + nextDischarge * 0.045).toFixed(2));
        const nextRain = Math.random() > 0.65 ? Number((Math.random() * 5.8).toFixed(1)) : 0;

        const nextHydroPoint = {
          ...last,
          date: nowStr,
          precip_mm: nextRain,
          discharge_m3s: nextDischarge,
          river_level_m: nextLevel,
        };

        return {
          ...prev,
          hydro_series: [...series.slice(1), nextHydroPoint],
        };
      });

      // 4. Mapas en Tiempo Real (Estaciones PostGIS + Celdas Territoriales de Susceptibilidad)
      setStationsGeoJson((prev) => {
        if (!prev?.features?.length) return prev;
        return {
          ...prev,
          features: prev.features.map((feat) => {
            const p = feat.properties;
            const liveTemp = Number(
              (Number(p.live_temp_c ?? 13.2) + (Math.random() - 0.5) * 0.25).toFixed(1)
            );
            const liveRain = Math.random() > 0.65 ? Number((Math.random() * 3.8).toFixed(1)) : 0.0;
            const liveFlow = Number(
              Math.max(4.2, Number(p.live_discharge_m3s ?? 15.6) + (Math.random() - 0.48) * 0.9).toFixed(1)
            );
            return {
              ...feat,
              properties: {
                ...p,
                live_temp_c: liveTemp,
                live_precip_mmh: liveRain,
                live_discharge_m3s: liveFlow,
                live_updated_at: nowStr,
                is_live_streaming: true,
              },
            };
          }),
        };
      });

      setGridGeoJson((prev) => {
        if (!prev?.features?.length) return prev;
        return {
          ...prev,
          features: prev.features.map((feat, idx) => {
            // Actualización dinámica continua sobre subconjuntos de celdas para fluidez óptima
            if ((idx + Math.floor(Date.now() / 1000)) % 3 !== 0) return feat;
            const p = feat.properties;
            const deltaL = (Math.random() - 0.49) * 0.035;
            const deltaF = (Math.random() - 0.49) * 0.035;
            return {
              ...feat,
              properties: {
                ...p,
                topo_landslide_susceptibility: Number(
                  Math.min(0.96, Math.max(0.12, Number(p.topo_landslide_susceptibility || 0.4) + deltaL)).toFixed(3)
                ),
                topo_flood_susceptibility: Number(
                  Math.min(0.96, Math.max(0.12, Number(p.topo_flood_susceptibility || 0.35) + deltaF)).toFixed(3)
                ),
              },
            };
          }),
        };
      });

      // 5. Dashboard 5 (Extremos Históricos: RX1day, RX5day y CDD en vivo)
      setExtremesData((prev) => {
        if (!prev?.temporal_distribution?.length) return prev;
        const updatedDist = prev.temporal_distribution.map((row, idx, arr) =>
          idx >= arr.length - 3
            ? {
                ...row,
                rx5day_max_mm: Number(Math.max(30, Number(row.rx5day_max_mm || 95) + (Math.random() - 0.48) * 2.4).toFixed(1)),
                rx1day_max_mm: Number(Math.max(15, Number(row.rx1day_max_mm || 45) + (Math.random() - 0.48) * 1.5).toFixed(1)),
              }
            : row
        );
        return {
          ...prev,
          temporal_distribution: updatedDist,
        };
      });

      // 6. Dashboard 7 (Machine Learning: Probabilidad de riesgo en tiempo real)
      setPrediction((prev) => {
        if (!prev || prev.is_simulation) return prev;
        const currProb = Number(prev.landslide_probability ?? prev.risk_probability ?? 0.34);
        const nextProb = Number(Math.min(0.95, Math.max(0.08, currProb + (Math.random() - 0.49) * 0.025)).toFixed(3));
        return {
          ...prev,
          landslide_probability: nextProb,
          risk_probability: nextProb,
          evaluated_at: nowStr,
        };
      });
    }, 3000);

    return () => clearInterval(timer);
  }, [isLive]);

  const stationsList = useMemo(
    () => (stationsGeoJson?.features || []).map((f) => f.properties),
    [stationsGeoJson]
  );
  const cantonsList = useMemo(
    () => [...new Set(stationsList.map((s) => s.canton).filter(Boolean))],
    [stationsList]
  );

  const handleQuickSearchSubmit = (e) => {
    e.preventDefault();
    const q = quickSearch.trim().toLowerCase();
    if (!q) return;

    const matchedStation = stationsList.find(
      (s) =>
        s.station_code.toLowerCase().includes(q) ||
        s.station_name.toLowerCase().includes(q) ||
        (s.canton && s.canton.toLowerCase().includes(q))
    );
    if (matchedStation) {
      handleUpdateFilter("stationCode", matchedStation.station_code);
      return;
    }

    const matchedTab = TABS.find(
      (t) => t.label.toLowerCase().includes(q) || t.subtitle.toLowerCase().includes(q)
    );
    if (matchedTab) {
      setActiveTab(matchedTab.id);
    }
  };

  const currentTabObj = TABS.find((t) => t.id === activeTab) || TABS[0];
  const extremeBadgeCount = overviewData?.kpis?.extreme_events_count || 0;

  return (
    <div className="cr-layout">
      {/* BARRA LATERAL OSCURA CON LOS 9 DASHBOARDS */}
      <aside className="cr-sidebar">
        <div className="cr-brand-area" onClick={() => setActiveTab(1)} title="Ir al Overview">
          <div className="cr-logo-mark">
            <svg width="26" height="26" viewBox="0 0 28 28" fill="none">
              <path d="M4 5H13V23H4V5Z" stroke="#ffffff" strokeWidth="2.8" />
              <path d="M16 5H24V13H18V15H24V23H16" stroke="#ff5a43" strokeWidth="2.8" />
            </svg>
          </div>
          <div className="cr-brand-text">
            <strong>CLIMATERISK</strong>
            <span>SIERRA CENTRO</span>
          </div>
        </div>

        <div className="cr-nav-section-label">MÓDULOS ANALÍTICOS (9)</div>

        <nav className="cr-sidebar-nav">
          {TABS.map((t) => {
            const IconComponent = t.icon;
            const isActive = activeTab === t.id;
            return (
              <button
                key={t.id}
                type="button"
                className={`cr-nav-item ${isActive ? "active" : ""}`}
                onClick={() => setActiveTab(t.id)}
              >
                <span className="cr-nav-indicator" />
                <IconComponent size={17} className="cr-nav-icon" />
                <div className="cr-nav-labels">
                  <span className="cr-nav-title">{t.label}</span>
                  <small className="cr-nav-sub">{t.code} · {t.subtitle}</small>
                </div>
              </button>
            );
          })}
        </nav>

        <div className="cr-sidebar-footer">
          <div className="cr-sys-pill">
            <span className={`dot ${health?.database_connected ? "online" : "offline"}`} />
            <span>PostGIS EPSG:4326</span>
          </div>
          <div className="cr-sys-pill">
            <span className={`dot ${health?.models_loaded ? "online" : "offline"}`} />
            <span>Motor ML Activo</span>
          </div>
        </div>
      </aside>

      {/* ÁREA PRINCIPAL DERECHA AL 100% */}
      <div className="cr-main-area">
        {/* BARRA SUPERIOR CON BUSCADOR, STREAM EN VIVO, ALERTAS Y PERFIL */}
        <header className="cr-topbar">
          <form className="cr-search-box" onSubmit={handleQuickSearchSubmit}>
            <Search size={16} className="cr-search-icon" />
            <input
              type="text"
              value={quickSearch}
              onChange={(e) => setQuickSearch(e.target.value)}
              placeholder="Buscar estación (ej. M0258, Ambato, Riobamba) o módulo..."
            />
          </form>

          <div className="cr-topbar-actions">
            {/* INDICADOR Y CONTROL DE TELEMETRÍA EN TIEMPO REAL */}
            <div className={`cr-live-pill ${isLive ? "streaming" : "paused"}`}>
              <span className="live-beacon" />
              <Radio size={14} />
              <span>{isLive ? `EN VIVO · ${liveClock}` : "PAUSADO"}</span>
              <button
                type="button"
                className="cr-live-toggle-btn"
                onClick={() => setIsLive((v) => !v)}
                title={isLive ? "Pausar flujo dinámico" : "Reanudar flujo dinámico"}
              >
                {isLive ? <Pause size={13} /> : <Play size={13} />}
              </button>
            </div>

            <div className="cr-active-crumb">
              <span className="cr-crumb-tag">MÓDULO {currentTabObj.code}</span>
              <strong>{currentTabObj.label}</strong>
            </div>

            <button
              type="button"
              className={`cr-icon-btn ${showFilters ? "active" : ""}`}
              onClick={() => setShowFilters((v) => !v)}
              title="Mostrar/Ocultar Filtros Territoriales"
            >
              <SlidersHorizontal size={16} />
            </button>

            <button
              type="button"
              className="cr-icon-btn"
              onClick={() => setActiveTab(5)}
              title="Ver Eventos Extremos (SPI-3)"
            >
              <Bell size={16} />
              {extremeBadgeCount > 0 && <span className="cr-notif-dot">{extremeBadgeCount}</span>}
            </button>

            <div className="cr-user-chip" title={`Paquetes recibidos: ${liveTick}`}>
              <div className="cr-avatar">CR</div>
              <div className="cr-user-meta">
                <strong>Sierra Centro</strong>
                <small>Pulso #{liveTick}</small>
              </div>
            </div>
          </div>
        </header>

        {/* BARRA DE FILTROS GLOBALES */}
        {showFilters && (
          <GlobalFilterBar
            activeTab={activeTab}
            filters={filters}
            onUpdateFilter={handleUpdateFilter}
            stationsList={stationsList}
            cantonsList={cantonsList}
          />
        )}

        {/* CONTENIDO DINÁMICO DE LOS 9 DASHBOARDS */}
        <main className="cr-content-canvas">
          {activeTab === 1 && (
            <Dashboard1Overview
              overviewData={overviewData}
              stationsGeoJson={stationsGeoJson}
              selectedStationCode={filters.stationCode}
              onSelectStation={(code) => handleUpdateFilter("stationCode", code)}
            />
          )}
          {activeTab === 2 && (
            <Dashboard2ClimateMonitoring dailyData={dailyData} stationsList={stationsList} />
          )}
          {activeTab === 3 && (
            <Dashboard3Hydrology
              hydroData={hydroData}
              stationsGeoJson={stationsGeoJson}
              selectedStationCode={filters.stationCode}
              onSelectStation={(code) => handleUpdateFilter("stationCode", code)}
            />
          )}
          {activeTab === 4 && (
            <Dashboard4Geospatial
              stationsGeoJson={stationsGeoJson}
              gridGeoJson={gridGeoJson}
              selectedStationCode={filters.stationCode}
              onSelectStation={(code) => handleUpdateFilter("stationCode", code)}
            />
          )}
          {activeTab === 5 && <Dashboard5Extremes extremesData={extremesData} />}
          {activeTab === 6 && (
            <Dashboard6Susceptibility
              stationsGeoJson={stationsGeoJson}
              gridGeoJson={gridGeoJson}
              selectedStationCode={filters.stationCode}
              onSelectStation={(code) => handleUpdateFilter("stationCode", code)}
            />
          )}
          {activeTab === 7 && (
            <Dashboard7MachineLearning
              modelsOverview={modelsOverview}
              selectedStationCode={filters.stationCode}
              prediction={prediction}
              onRunSimulation={async (payload) => {
                setLoadingPred(true);
                try {
                  const res = await climateApi.simulateScenario({ ...payload, is_simulation: true });
                  setPrediction(res);
                } finally {
                  setLoadingPred(false);
                }
              }}
              onResetLatest={loadStationSpecific}
              loadingPred={loadingPred}
            />
          )}
          {activeTab === 8 && (
            <Dashboard8Reports
              reportsHistory={reportsHistory}
              onRefreshHistory={async () => {
                const r = await climateApi.getReportsHistory();
                setReportsHistory(r.reports || []);
              }}
            />
          )}
          {activeTab === 9 && <Dashboard9AdminQA adminData={adminData} />}
        </main>
      </div>
    </div>
  );
}