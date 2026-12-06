import { useEffect, useRef } from "react";
import L from "leaflet";

export default function RiskMap({
  stationsGeoJson,
  gridGeoJson,
  selectedStationCode,
  onSelectStation,
  showGridLayer = false,
  riskLayerMode = "landslide",
  cartographicTheme = "default",
  darkMode = false,
  height = "520px",
}) {
  const mapContainerRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const layersGroupRef = useRef(null);
  const fittedStationsKeyRef = useRef("");

  useEffect(() => {
    const container = mapContainerRef.current;
    if (!container || mapInstanceRef.current) return;

    const map = L.map(container, {
      center: [-1.58, -78.65],
      zoom: 9,
      zoomControl: true,
    });

    if (darkMode) {
      L.tileLayer(
        "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}",
        {
          attribution: "&copy; Esri, OpenStreetMap | ClimateRisk PostGIS EN VIVO",
          maxZoom: 16,
        }
      ).addTo(map);

      L.tileLayer(
        "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}",
        { maxZoom: 16 }
      ).addTo(map);
    } else if (cartographicTheme !== "default") {
      L.tileLayer(
        "https://server.arcgisonline.com/ArcGIS/rest/services/World_Shaded_Relief/MapServer/tile/{z}/{y}/{x}",
        {
          attribution: "&copy; Esri, Copernicus DEM 30m | ClimateRisk PostGIS",
          maxZoom: 13,
        }
      ).addTo(map);

      L.tileLayer(
        "https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}",
        { maxZoom: 16 }
      ).addTo(map);
    } else {
      L.tileLayer(
        "https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}",
        {
          attribution: "&copy; Esri, USGS, OpenStreetMap | ClimateRisk PostGIS EN VIVO",
          maxZoom: 17,
        }
      ).addTo(map);
    }

    layersGroupRef.current = L.layerGroup().addTo(map);
    mapInstanceRef.current = map;
    fittedStationsKeyRef.current = "";

    const timer = setTimeout(() => {
      map.invalidateSize();
    }, 150);

    const resizeObserver = new ResizeObserver(() => {
      map.invalidateSize();
    });
    resizeObserver.observe(container);

    return () => {
      clearTimeout(timer);
      resizeObserver.disconnect();
      map.remove();
      mapInstanceRef.current = null;
    };
  }, [darkMode, cartographicTheme]);

  useEffect(() => {
    const map = mapInstanceRef.current;
    const group = layersGroupRef.current;
    if (!map || !group) return;

    group.clearLayers();
    const boundsPoints = [];
    const stationCodesList = [];

    // 1. Capa de Malla Territorial en Tiempo Real (Celdas 0.025° con susceptibilidad dinámica)
    if (showGridLayer && gridGeoJson?.features?.length) {
      const halfCell = 0.0125;

      gridGeoJson.features.forEach((feat) => {
        const [lon, lat] = feat.geometry.coordinates;
        const props = feat.properties;
        const landslideVal = Number(props.topo_landslide_susceptibility || 0);
        const floodVal = Number(props.topo_flood_susceptibility || 0);

        let fillColor = "#facc15";
        let fillOpacity = 0.65;

        if (cartographicTheme === "mbg-landslide") {
          if (landslideVal >= 0.58) {
            fillColor = "#dc2626";
            fillOpacity = 0.78;
          } else if (landslideVal >= 0.36) {
            fillColor = "#15803d";
            fillOpacity = 0.72;
          } else {
            fillColor = "#facc15";
            fillOpacity = 0.62;
          }
        } else if (cartographicTheme === "mbg-combined") {
          if (floodVal >= 0.55) {
            fillColor = floodVal >= 0.7 ? "#1e3a8a" : "#7e22ce";
            fillOpacity = 0.78;
          } else if (landslideVal >= 0.65) {
            fillColor = "#b91c1c";
            fillOpacity = 0.76;
          } else if (landslideVal >= 0.52) {
            fillColor = "#e11d48";
            fillOpacity = 0.7;
          } else if (landslideVal >= 0.36) {
            fillColor = "#4ade80";
            fillOpacity = 0.66;
          } else {
            fillColor = "#fde047";
            fillOpacity = 0.6;
          }
        } else {
          const val = riskLayerMode === "flood" ? floodVal : landslideVal;
          fillColor =
            riskLayerMode === "flood"
              ? val >= 0.65
                ? "#1d4ed8"
                : val >= 0.45
                ? "#3b82f6"
                : "#93c5fd"
              : val >= 0.65
              ? "#dc2626"
              : val >= 0.45
              ? "#f97316"
              : "#fdba74";
        }

        const cellBounds = [
          [lat - halfCell, lon - halfCell],
          [lat + halfCell, lon + halfCell],
        ];

        L.rectangle(cellBounds, {
          color: fillColor,
          weight: 0.3,
          opacity: 0.4,
          fillColor,
          fillOpacity,
        })
          .bindTooltip(
            `<div style="font-family: Inter, sans-serif; font-size: 12px;">
              <strong>Celda Territorial #${props.cell_id} (EN VIVO)</strong><br/>
              Elevación DEM: <b>${props.elevation_m} m</b> | Pendiente: <b>${props.slope_deg}°</b><br/>
              Suscept. Deslizamiento: <b>${(landslideVal * 100).toFixed(1)}%</b><br/>
              Suscept. Inundación: <b>${(floodVal * 100).toFixed(1)}%</b>
            </div>`
          )
          .addTo(group);
      });
    }

    // 2. Capa de Estaciones Hidrometeorológicas con Pulso de Radar en Vivo
    if (stationsGeoJson?.features?.length) {
      const pulsePhase = Math.floor(Date.now() / 1000) % 2 === 0;

      stationsGeoJson.features.forEach((feat) => {
        const [lon, lat] = feat.geometry.coordinates;
        const st = feat.properties;
        const isSelected = st.station_code === selectedStationCode;
        boundsPoints.push([lat, lon]);
        stationCodesList.push(st.station_code);

        // Anillo de radar animado en tiempo real para estaciones con lluvia activa o seleccionada
        if (isSelected || Number(st.live_precip_mmh || 0) > 0) {
          L.circleMarker([lat, lon], {
            radius: isSelected ? (pulsePhase ? 19 : 14) : pulsePhase ? 14 : 10,
            fillColor: isSelected ? "#facc15" : "#38bdf8",
            color: isSelected ? "#ff5a43" : "#38bdf8",
            weight: 1.5,
            opacity: pulsePhase ? 0.85 : 0.4,
            fillOpacity: pulsePhase ? 0.25 : 0.1,
          }).addTo(group);
        }

        const marker = L.circleMarker([lat, lon], {
          radius: isSelected ? 8.5 : 6.5,
          fillColor: isSelected
            ? "#facc15"
            : st.province === "Tungurahua"
            ? "#0284c7"
            : "#059669",
          color: "#ffffff",
          weight: 2,
          opacity: 1,
          fillOpacity: 0.95,
        });

        const liveTemp = st.live_temp_c ?? 13.2;
        const liveRain = st.live_precip_mmh ?? 0.0;
        const liveFlow = st.live_discharge_m3s ?? 15.6;

        marker.bindTooltip(
          `${st.station_code} · ${st.station_name} | ${liveTemp}°C · ${liveRain} mm/h`,
          {
            direction: "top",
            offset: [0, -6],
          }
        );

        marker.bindPopup(
          `<div style="font-family: Inter, sans-serif; font-size: 12.5px; line-height: 1.45; color: #0f172a;">
            <div style="font-weight: 700; color: #1e3a8a; margin-bottom: 3px;">
              ${st.station_code} – ${st.station_name}
            </div>
            <div style="background:#ecfdf5; color:#065f46; padding:3px 6px; border-radius:4px; font-weight:700; font-size:11px; margin-bottom:5px;">
              ● TELEMETRÍA EN VIVO (${st.live_updated_at || "ACTIVO"})
            </div>
            <div><b>Temp. Actual:</b> ${liveTemp} °C | <b>Lluvia:</b> ${liveRain} mm/h</div>
            <div><b>Caudal Est.:</b> ${liveFlow} m³/s</div>
            <div><b>Provincia:</b> ${st.province} (${st.canton})</div>
            <div><b>Altitud DEM 30m:</b> ${st.dem_elevation_m} m s.n.m.</div>
            <div><b>Pendiente 500m:</b> ${st.slope_mean_500m_deg}°</div>
          </div>`
        );

        marker.on("click", () => {
          if (onSelectStation) onSelectStation(st.station_code);
        });
        marker.addTo(group);
      });

      // Ajustar el encuadre SOLO cuando cambie el conjunto de estaciones filtradas (respeta tu zoom manual)
      const stationsKey = stationCodesList.sort().join(",");
      if (boundsPoints.length > 1 && fittedStationsKeyRef.current !== stationsKey) {
        map.fitBounds(boundsPoints, { padding: [30, 30], maxZoom: 10 });
        fittedStationsKeyRef.current = stationsKey;
      }
    }
  }, [
    stationsGeoJson,
    gridGeoJson,
    selectedStationCode,
    showGridLayer,
    riskLayerMode,
    cartographicTheme,
    darkMode,
    onSelectStation,
  ]);

  const stationCount = stationsGeoJson?.features?.length || 0;

  return (
    <div className="map-wrapper-relative" style={{ height, minHeight: height }}>
      <div ref={mapContainerRef} className="leaflet-map-box" style={{ height: "100%", width: "100%" }} />
      {cartographicTheme === "default" && (
        <div className={`map-floating-legend ${darkMode ? "dark" : "light"}`}>
          <span className="legend-title">Telemetría en Vivo ({stationCount} Estaciones)</span>
          <div className="legend-items">
            <span><i style={{ background: "#0ea5e9" }} /> Tungurahua</span>
            <span><i style={{ background: "#10b981" }} /> Chimborazo</span>
            <span><i style={{ background: "#facc15" }} /> Seleccionada</span>
          </div>
        </div>
      )}
    </div>
  );
}