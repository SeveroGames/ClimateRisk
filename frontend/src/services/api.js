const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api/v1";

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  if (!response.ok) {
    const errText = await response.text();
    throw new Error(`Error API (${response.status}): ${errText}`);
  }
  return response.json();
}

export const climateApi = {
  getHealth: () => request("/health"),
  getOverviewSummary: (province, startDate, endDate) => {
    const params = new URLSearchParams({ start_date: startDate, end_date: endDate });
    if (province) params.append("province", province);
    return request(`/overview/summary?${params.toString()}`);
  },
  getStationsGeoJson: (province = "", canton = "") => {
    const params = new URLSearchParams();
    if (province) params.append("province", province);
    if (canton) params.append("canton", canton);
    const qs = params.toString();
    return request(`/stations/geojson${qs ? `?${qs}` : ""}`);
  },
  getDailyMonitoring: (stationCode, startDate, endDate) =>
    request(`/climate/daily-monitoring?station_code=${stationCode}&start_date=${startDate}&end_date=${endDate}`),
  getHydrologyMonitoring: (stationCode, startDate, endDate) =>
    request(`/hydrology/monitoring?station_code=${stationCode}&start_date=${startDate}&end_date=${endDate}`),
  getStationHistory: (stationCode, startYear = 2015, endYear = 2025) =>
    request(`/stations/${encodeURIComponent(stationCode)}/climate-history?start_year=${startYear}&end_year=${endYear}`),
  getExtremesSummary: (province, startYear, endYear) => {
    const params = new URLSearchParams({ start_year: startYear, end_year: endYear });
    if (province) params.append("province", province);
    return request(`/extremes/anomalies-summary?${params.toString()}`);
  },
  getTerritorialGridGeoJson: (minLandslideRisk = 0.0, limit = 1500) =>
    request(`/gis/territorial-grid/geojson?min_landslide_risk=${minLandslideRisk}&limit=${limit}`),
  getModelsOverview: () => request("/models/overview"),
  getLatestPrediction: (stationCode) => request(`/predict/station/${encodeURIComponent(stationCode)}`),
  simulateScenario: (payload) =>
    request("/predict/simulate", { method: "POST", body: JSON.stringify(payload) }),
  getReportsHistory: () => request("/reports/history"),
  getExportUrl: (format, province, startYear, endYear) => {
    const params = new URLSearchParams({ format, start_year: startYear, end_year: endYear });
    if (province) params.append("province", province);
    return `${API_BASE}/reports/export?${params.toString()}`;
  },
  getAdminGovernanceQa: () => request("/admin/governance-qa"),
};