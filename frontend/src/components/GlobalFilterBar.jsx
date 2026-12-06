import { Filter, Info } from "lucide-react";

const MODULE_FILTER_NOTES = {
  1: "Filtros activos: Provincia, Cantón, Estación y Rango de Fechas sobre series consolidadas.",
  2: "Filtros activos: Estación puntual, Fechas y Variable meteorológica. No mezcla capas raster de distinta resolución.",
  3: "Filtros activos: Estación/Subcuenca y Rango de Fechas para series hidrométricas.",
  4: "Nota de escala espacial: Las estaciones puntuales (EPSG:4326) y el DEM (30m) se superponen sin promediarse automáticamente con la malla IDW (2.5 km).",
  5: "Filtros activos: Provincia, Estación y Período histórico comparado contra la normal 2000–2025.",
  6: "Nota metodológica: La susceptibilidad territorial proviene de modelos estáticos/semi-dinámicos sobre DEM 30m y malla 2.5 km; los filtros diarios de estación no alteran la rasterización base.",
  7: "Nota de evaluación ML: Las métricas corresponden a la partición ciega Test (2024–2025) para garantizar cero fuga de datos; la simulación aplica sobre la estación seleccionada.",
  8: "Filtros activos: Período (años), Provincia y Variables seleccionadas para exportación tabular y documental.",
  9: "Vista global de gobernanza: Muestra la auditoría completa de fuentes, usuarios y ejecuciones ETL sin filtrado territorial.",
};

export default function GlobalFilterBar({
  activeTab,
  filters,
  onUpdateFilter,
  stationsList,
  cantonsList,
}) {
  return (
    <section className="global-filter-wrapper">
      <div className="filters-grid">
        <div className="filter-item">
          <label>
            <Filter size={13} /> Provincia
          </label>
          <select
            value={filters.province}
            onChange={(e) => onUpdateFilter("province", e.target.value)}
          >
            <option value="">Todas (Tungurahua y Chimborazo)</option>
            <option value="Tungurahua">Tungurahua</option>
            <option value="Chimborazo">Chimborazo</option>
          </select>
        </div>

        <div className="filter-item">
          <label>Cantón</label>
          <select
            value={filters.canton}
            onChange={(e) => onUpdateFilter("canton", e.target.value)}
          >
            <option value="">Todos los cantones</option>
            {cantonsList.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </div>

        <div className="filter-item">
          <label>Estación</label>
          <select
            value={filters.stationCode}
            onChange={(e) => onUpdateFilter("stationCode", e.target.value)}
          >
            {stationsList.map((st) => (
              <option key={st.station_code} value={st.station_code}>
                {st.station_code} – {st.station_name}
              </option>
            ))}
          </select>
        </div>

        <div className="filter-item">
          <label>Fecha inicial</label>
          <input
            type="date"
            value={filters.startDate}
            min="2000-01-01"
            max={filters.endDate}
            onChange={(e) => onUpdateFilter("startDate", e.target.value)}
          />
        </div>

        <div className="filter-item">
          <label>Fecha final</label>
          <input
            type="date"
            value={filters.endDate}
            min={filters.startDate}
            max="2025-12-31"
            onChange={(e) => onUpdateFilter("endDate", e.target.value)}
          />
        </div>

        <div className="filter-item">
          <label>Variable</label>
          <select
            value={filters.variable}
            onChange={(e) => onUpdateFilter("variable", e.target.value)}
          >
            <option value="all">Todas las variables</option>
            <option value="precip_mm">Precipitación (mm)</option>
            <option value="temp_mean">Temperatura Media (°C)</option>
            <option value="rel_humidity">Humedad Relativa (%)</option>
            <option value="wind_speed">Velocidad del Viento (m/s)</option>
          </select>
        </div>

        <div className="filter-item">
          <label>Fuente</label>
          <select
            value={filters.source}
            onChange={(e) => onUpdateFilter("source", e.target.value)}
          >
            <option value="ALL">Integrada (NASA POWER + INAMHI + DEM)</option>
            <option value="NASA_POWER">NASA POWER (Series Diarias)</option>
            <option value="INAMHI">INAMHI (Red Nacional)</option>
            <option value="COPERNICUS_ERA5">Copernicus ERA5-Land / DEM</option>
          </select>
        </div>
      </div>

      <div className="filter-governance-note">
        <Info size={14} />
        <span>{MODULE_FILTER_NOTES[activeTab]}</span>
      </div>
    </section>
  );
}