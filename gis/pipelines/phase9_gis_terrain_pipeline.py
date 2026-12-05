r"""
Fase 9: Pipeline de Análisis Geoespacial, Morfometría DEM 30m y Malla PostGIS - ClimateRisk.
- Une y recorta los tiles Copernicus DEM 30m al bounding box de Tungurahua y Chimborazo.
- Calcula Pendiente (grados), Orientación/Aspect (grados) e Índice de Posición Topográfica (TPI).
- Extrae variables topográficas alrededor de cada estación de dim_station.
- Construye una grilla territorial geoespacial (EPSG:4326) interpolando clima extremo (IDW) + relieve.
- Guarda rasters GeoTIFF en data/processed/gis/, tablas PostGIS (gis_*) y mapas en reports/phase9_gis_maps/.
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Tuple

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import rasterio
from dotenv import load_dotenv
from rasterio.mask import mask
from rasterio.merge import merge
from scipy.ndimage import uniform_filter
from shapely.geometry import box
from sqlalchemy import create_engine, text


def mosaic_and_clip_dem(
    dem_dir: Path,
    bbox: Dict[str, float],
    out_dir: Path,
) -> Tuple[np.ndarray, Dict, rasterio.Affine]:
    """Une los tiles GeoTIFF de Copernicus DEM 30m y recorta al área de estudio."""
    tif_files = sorted(dem_dir.glob("*.tif"))
    if not tif_files:
        raise FileNotFoundError(f"No se encontraron archivos GeoTIFF en {dem_dir}")

    src_files = [rasterio.open(fp) for fp in tif_files]
    try:
        mosaic_arr, mosaic_transform = merge(src_files)
        meta = src_files[0].meta.copy()
    finally:
        for src in src_files:
            src.close()

    meta.update({
        "driver": "GTiff",
        "height": mosaic_arr.shape[1],
        "width": mosaic_arr.shape[2],
        "transform": mosaic_transform,
        "compress": "lzw",
    })

    temp_mosaic = out_dir / "_tmp_mosaic_dem.tif"
    with rasterio.open(temp_mosaic, "w", **meta) as dst:
        dst.write(mosaic_arr)

    study_geom = [box(bbox["min_lon"], bbox["min_lat"], bbox["max_lon"], bbox["max_lat"])]
    with rasterio.open(temp_mosaic) as src:
        clipped_arr, clipped_transform = mask(src, study_geom, crop=True)
        clipped_meta = src.meta.copy()

    if temp_mosaic.exists():
        temp_mosaic.unlink()

    dem_2d = clipped_arr[0].astype(np.float32)
    nodata_val = clipped_meta.get("nodata")
    if nodata_val is not None:
        dem_2d = np.where(dem_2d == nodata_val, np.nan, dem_2d)

    clipped_meta.update({
        "height": dem_2d.shape[0],
        "width": dem_2d.shape[1],
        "transform": clipped_transform,
        "dtype": "float32",
        "nodata": np.nan,
        "compress": "lzw",
    })

    dem_out = out_dir / "dem_clipped_30m.tif"
    with rasterio.open(dem_out, "w", **clipped_meta) as dst:
        dst.write(dem_2d, 1)

    return dem_2d, clipped_meta, clipped_transform


def compute_terrain_derivatives(
    dem_2d: np.ndarray,
    meta: Dict,
    transform: rasterio.Affine,
    out_dir: Path,
) -> Dict[str, np.ndarray]:
    """Calcula Pendiente (grados), Orientación/Aspect (grados) y TPI sobre DEM 30m."""
    # Conversión aproximada de grados a metros en latitud ecuatorial (~ -1.6°)
    mean_lat_rad = np.deg2rad(-1.65)
    dx_m = abs(transform.a) * 111_320.0 * np.cos(mean_lat_rad)
    dy_m = abs(transform.e) * 110_574.0

    # Rellenar NaNs aislados temporalmente para derivadas espaciales limpias
    valid_mask = ~np.isnan(dem_2d)
    dem_filled = np.where(valid_mask, dem_2d, np.nanmedian(dem_2d))

    dz_dy, dz_dx = np.gradient(dem_filled, dy_m, dx_m)
    slope_rad = np.arctan(np.hypot(dz_dx, dz_dy))
    slope_deg = np.rad2deg(slope_rad).astype(np.float32)

    # Orientación (0° Norte, 90° Este, 180° Sur, 270° Oeste)
    aspect_rad = np.arctan2(-dz_dx, dz_dy)
    aspect_deg = np.mod(np.rad2deg(aspect_rad), 360.0).astype(np.float32)

    # Topographic Position Index (TPI): diferencia respecto al promedio en ventana ~450m (15x15 px)
    local_mean = uniform_filter(dem_filled, size=15, mode="nearest")
    tpi = (dem_filled - local_mean).astype(np.float32)

    # Aplicar máscara original
    slope_deg = np.where(valid_mask, slope_deg, np.nan)
    aspect_deg = np.where(valid_mask, aspect_deg, np.nan)
    tpi = np.where(valid_mask, tpi, np.nan)

    derivatives = {
        "slope_deg_30m.tif": slope_deg,
        "aspect_deg_30m.tif": aspect_deg,
        "tpi_30m.tif": tpi,
    }
    for fname, arr in derivatives.items():
        with rasterio.open(out_dir / fname, "w", **meta) as dst:
            dst.write(arr, 1)

    return {"elevation": dem_2d, "slope": slope_deg, "aspect": aspect_deg, "tpi": tpi}


def extract_station_terrain_metrics(
    engine,
    rasters: Dict[str, np.ndarray],
    transform: rasterio.Affine,
) -> pd.DataFrame:
    """Extrae elevación DEM, pendiente media (ventana ~500m), aspecto y TPI para cada estación."""
    st_df = pd.read_sql_query(
        """
        SELECT s.station_id, s.station_code, s.station_name, s.station_type,
               l.province_name AS province, l.canton_name AS canton,
               s.latitude, s.longitude, s.elevation_m AS reported_elevation_m
        FROM dim_station s
        JOIN dim_location l ON s.location_id = l.location_id
        ORDER BY s.station_code
        """,
        engine,
    )

    h, w = rasters["elevation"].shape
    inv_transform = ~transform
    rows_out = []

    for _, st in st_df.iterrows():
        col_f, row_f = inv_transform * (float(st["longitude"]), float(st["latitude"]))
        r_idx, c_idx = int(round(row_f)), int(round(col_f))

        if 0 <= r_idx < h and 0 <= c_idx < w:
            # Ventana de 17x17 píxeles (~500m x 500m alrededor de la estación)
            r0, r1 = max(0, r_idx - 8), min(h, r_idx + 9)
            c0, c1 = max(0, c_idx - 8), min(w, c_idx + 9)

            dem_elev = float(rasters["elevation"][r_idx, c_idx])
            slope_point = float(rasters["slope"][r_idx, c_idx])
            slope_500m = float(np.nanmean(rasters["slope"][r0:r1, c0:c1]))
            aspect_point = float(rasters["aspect"][r_idx, c_idx])
            tpi_point = float(rasters["tpi"][r_idx, c_idx])
        else:
            dem_elev = slope_point = slope_500m = aspect_point = tpi_point = np.nan

        # Clasificación geomorfológica simple según TPI y pendiente
        if pd.notna(tpi_point) and tpi_point <= -8.0 and slope_500m < 8.0:
            landform = "Fondo de valle / Llanura fluvial"
        elif pd.notna(slope_500m) and slope_500m >= 20.0:
            landform = "Ladera escarpada de alta pendiente"
        elif pd.notna(tpi_point) and tpi_point >= 10.0:
            landform = "Cresta / Divisoria alta"
        else:
            landform = "Ladera moderada / Altiplano interandino"

        rows_out.append({
            "station_id": int(st["station_id"]),
            "station_code": st["station_code"],
            "station_name": st["station_name"],
            "province": st["province"],
            "canton": st["canton"],
            "latitude": float(st["latitude"]),
            "longitude": float(st["longitude"]),
            "reported_elevation_m": float(st["reported_elevation_m"]),
            "dem_elevation_m": round(dem_elev, 2),
            "elevation_diff_m": round(dem_elev - float(st["reported_elevation_m"]), 2),
            "slope_point_deg": round(slope_point, 2),
            "slope_mean_500m_deg": round(slope_500m, 2),
            "aspect_deg": round(aspect_point, 2),
            "tpi_value": round(tpi_point, 2),
            "landform_class": landform,
        })

    return pd.DataFrame(rows_out)


def idw_interpolate(
    src_lon: np.ndarray,
    src_lat: np.ndarray,
    src_val: np.ndarray,
    target_lon: np.ndarray,
    target_lat: np.ndarray,
    power: float = 2.0,
) -> np.ndarray:
    """Interpolación espacial Inverse Distance Weighting (IDW) vectorizada."""
    # Distancias euclidianas en grados (suficiente a escala regional)
    dlon = target_lon[:, None] - src_lon[None, :]
    dlat = target_lat[:, None] - src_lat[None, :]
    dist = np.hypot(dlon, dlat)
    dist = np.maximum(dist, 1e-6)
    weights = 1.0 / (dist ** power)
    return (weights @ src_val) / np.sum(weights, axis=1)


def build_territorial_risk_grid(
    engine,
    bbox: Dict[str, float],
    rasters: Dict[str, np.ndarray],
    transform: rasterio.Affine,
    step_deg: float = 0.025,
) -> pd.DataFrame:
    """
    Construye una malla regular (~2.5 km) sobre Tungurahua y Chimborazo combinando
    morfometría DEM 30m + clima extremo interpolado (IDW) para caracterización territorial.
    """
    # Obtener promedios climáticos históricos por estación desde Fase 8
    clim_st = pd.read_sql_query(
        """
        SELECT s.station_code, s.latitude, s.longitude,
               AVG(a.annual_precip_mm) AS mean_annual_precip_mm,
               MAX(a.rx5day_mm) AS max_rx5day_mm,
               AVG(a.annual_temp_mean_c) AS mean_temp_c
        FROM analytics_annual_extremes a
        JOIN dim_station s ON a.station_code = s.station_code
        GROUP BY s.station_code, s.latitude, s.longitude
        """,
        engine,
    )

    lons = np.arange(bbox["min_lon"] + step_deg / 2, bbox["max_lon"], step_deg)
    lats = np.arange(bbox["min_lat"] + step_deg / 2, bbox["max_lat"], step_deg)
    lon_grid, lat_grid = np.meshgrid(lons, lats)
    flat_lon = lon_grid.ravel()
    flat_lat = lat_grid.ravel()

    # Muestrear rasters DEM 30m en cada centroide de celda
    h, w = rasters["elevation"].shape
    inv_t = ~transform
    cols_f, rows_f = inv_t * (flat_lon, flat_lat)
    r_idx = np.clip(np.round(rows_f).astype(int), 0, h - 1)
    c_idx = np.clip(np.round(cols_f).astype(int), 0, w - 1)

    elev_vals = rasters["elevation"][r_idx, c_idx]
    slope_vals = rasters["slope"][r_idx, c_idx]
    aspect_vals = rasters["aspect"][r_idx, c_idx]
    tpi_vals = rasters["tpi"][r_idx, c_idx]

    # Interpolación IDW de variables climáticas
    src_lon = clim_st["longitude"].values
    src_lat = clim_st["latitude"].values
    precip_idw = idw_interpolate(src_lon, src_lat, clim_st["mean_annual_precip_mm"].values, flat_lon, flat_lat)
    rx5_idw = idw_interpolate(src_lon, src_lat, clim_st["max_rx5day_mm"].values, flat_lon, flat_lat)
    temp_idw = idw_interpolate(src_lon, src_lat, clim_st["mean_temp_c"].values, flat_lon, flat_lat)

    # Normalización [0, 1] para índices heurísticos preliminares de susceptibilidad física
    def norm01(arr: np.ndarray) -> np.ndarray:
        amin, amax = np.nanmin(arr), np.nanmax(arr)
        return np.clip((arr - amin) / max(amax - amin, 1e-6), 0.0, 1.0)

    n_slope = norm01(slope_vals)
    n_rx5 = norm01(rx5_idw)
    # Susceptibilidad a deslizamiento: alta pendiente + lluvia intensa en 5 días
    landslide_index = np.round(0.60 * n_slope + 0.40 * n_rx5, 4)

    # Susceptibilidad a inundación/anegamiento: baja pendiente + TPI cóncavo (valle) + lluvia intensa
    n_flat = 1.0 - n_slope
    n_valley = norm01(-tpi_vals)
    flood_index = np.round(0.45 * n_flat + 0.30 * n_valley + 0.25 * n_rx5, 4)

    grid_df = pd.DataFrame({
        "cell_id": range(1, len(flat_lon) + 1),
        "longitude": np.round(flat_lon, 5),
        "latitude": np.round(flat_lat, 5),
        "elevation_m": np.round(elev_vals, 2),
        "slope_deg": np.round(slope_vals, 2),
        "aspect_deg": np.round(aspect_vals, 2),
        "tpi_value": np.round(tpi_vals, 2),
        "idw_annual_precip_mm": np.round(precip_idw, 2),
        "idw_rx5day_mm": np.round(rx5_idw, 2),
        "idw_temp_mean_c": np.round(temp_idw, 2),
        "topo_landslide_susceptibility": landslide_index,
        "topo_flood_susceptibility": flood_index,
    }).dropna(subset=["elevation_m"]).reset_index(drop=True)

    return grid_df


def persist_gis_to_postgis_and_files(
    engine,
    station_terrain_df: pd.DataFrame,
    grid_df: pd.DataFrame,
    out_gis_dir: Path,
) -> None:
    """Guarda tablas espaciales en PostgreSQL + PostGIS (con geometría e índices GIST) y GeoPackage/Parquet."""
    # 1. Respaldos locales Parquet y GeoPackage (QGIS ready)
    station_terrain_df.to_parquet(out_gis_dir / "gis_station_terrain.parquet", index=False)
    grid_df.to_parquet(out_gis_dir / "gis_territorial_grid.parquet", index=False)

    gdf_grid = gpd.GeoDataFrame(
        grid_df,
        geometry=gpd.points_from_xy(grid_df["longitude"], grid_df["latitude"]),
        crs="EPSG:4326",
    )
    gdf_grid.to_file(out_gis_dir / "climaterisk_territorial_grid.gpkg", layer="territorial_grid", driver="GPKG")

    gdf_stations = gpd.GeoDataFrame(
        station_terrain_df,
        geometry=gpd.points_from_xy(station_terrain_df["longitude"], station_terrain_df["latitude"]),
        crs="EPSG:4326",
    )
    gdf_stations.to_file(out_gis_dir / "climaterisk_territorial_grid.gpkg", layer="stations_terrain", driver="GPKG")

    # 2. Carga hacia PostgreSQL + PostGIS
    station_terrain_df.to_sql("gis_station_terrain", engine, if_exists="replace", index=False)
    grid_df.to_sql("gis_territorial_grid", engine, if_exists="replace", index=False, chunksize=5_000)

    with engine.begin() as conn:
        conn.execute(text("""
            ALTER TABLE gis_station_terrain
            ADD COLUMN IF NOT EXISTS geom GEOMETRY(Point, 4326);
            UPDATE gis_station_terrain
            SET geom = ST_SetSRID(ST_MakePoint(longitude, latitude), 4326);
            CREATE INDEX IF NOT EXISTS idx_gis_station_terrain_geom ON gis_station_terrain USING GIST (geom);

            ALTER TABLE gis_territorial_grid
            ADD COLUMN IF NOT EXISTS geom GEOMETRY(Point, 4326);
            UPDATE gis_territorial_grid
            SET geom = ST_SetSRID(ST_MakePoint(longitude, latitude), 4326);
            CREATE INDEX IF NOT EXISTS idx_gis_territorial_grid_geom ON gis_territorial_grid USING GIST (geom);
        """))


def generate_gis_maps(
    rasters: Dict[str, np.ndarray],
    transform: rasterio.Affine,
    station_terrain_df: pd.DataFrame,
    grid_df: pd.DataFrame,
    maps_dir: Path,
) -> List[str]:
    """Genera 4 mapas cartográficos científicos en reports/phase9_gis_maps/."""
    generated = []
    h, w = rasters["elevation"].shape
    extent = [
        transform.c,
        transform.c + w * transform.a,
        transform.f + h * transform.e,
        transform.f,
    ]

    # Mapa 1: Modelo Digital de Elevación (DEM 30m) + Estaciones
    fig, ax = plt.subplots(figsize=(8.5, 9))
    im = ax.imshow(rasters["elevation"], cmap="terrain", extent=extent, origin="upper")
    cbar = fig.colorbar(im, ax=ax, shrink=0.75)
    cbar.set_label("Elevación (m s.n.m.)")
    ax.scatter(
        station_terrain_df["longitude"],
        station_terrain_df["latitude"],
        c="red", edgecolor="black", s=65, zorder=5, label="Estaciones Monitoreo"
    )
    for _, r in station_terrain_df.iterrows():
        ax.annotate(r["station_code"], (r["longitude"] + 0.015, r["latitude"] + 0.01), fontsize=7.5, fontweight="bold")
    ax.set_title("Modelo Digital de Elevación Copernicus DEM 30m – Tungurahua y Chimborazo")
    ax.set_xlabel("Longitud (°)")
    ax.set_ylabel("Latitud (°)")
    ax.legend(loc="lower right")
    fig.tight_layout()
    m1 = maps_dir / "01_mapa_elevacion_dem30m_estaciones.png"
    fig.savefig(m1, dpi=160)
    plt.close(fig)
    generated.append(m1.name)

    # Mapa 2: Mapa de Pendientes (Slope en grados)
    fig, ax = plt.subplots(figsize=(8.5, 9))
    im = ax.imshow(rasters["slope"], cmap="YlOrRd", vmin=0, vmax=45, extent=extent, origin="upper")
    cbar = fig.colorbar(im, ax=ax, shrink=0.75)
    cbar.set_label("Pendiente del Terreno (grados)")
    ax.set_title("Mapa Morfométrico de Pendientes (30m) – Tungurahua y Chimborazo")
    ax.set_xlabel("Longitud (°)")
    ax.set_ylabel("Latitud (°)")
    fig.tight_layout()
    m2 = maps_dir / "02_mapa_pendientes_30m.png"
    fig.savefig(m2, dpi=160)
    plt.close(fig)
    generated.append(m2.name)

    # Mapa 3: Susceptibilidad Topográfica-Climática a Deslizamientos
    fig, ax = plt.subplots(figsize=(8.5, 9))
    sc = ax.scatter(
        grid_df["longitude"],
        grid_df["latitude"],
        c=grid_df["topo_landslide_susceptibility"],
        cmap="magma_r",
        s=18,
        marker="s",
    )
    cbar = fig.colorbar(sc, ax=ax, shrink=0.75)
    cbar.set_label("Índice Preliminar Susceptibilidad a Deslizamientos [0–1]")
    ax.set_title("Susceptibilidad Topográfica-Pluviométrica a Deslizamientos (Malla 2.5 km)")
    ax.set_xlabel("Longitud (°)")
    ax.set_ylabel("Latitud (°)")
    fig.tight_layout()
    m3 = maps_dir / "03_susceptibilidad_deslizamientos_malla.png"
    fig.savefig(m3, dpi=160)
    plt.close(fig)
    generated.append(m3.name)

    # Mapa 4: Susceptibilidad Topográfica-Climática a Inundación / Anegamiento
    fig, ax = plt.subplots(figsize=(8.5, 9))
    sc = ax.scatter(
        grid_df["longitude"],
        grid_df["latitude"],
        c=grid_df["topo_flood_susceptibility"],
        cmap="Blues",
        s=18,
        marker="s",
    )
    cbar = fig.colorbar(sc, ax=ax, shrink=0.75)
    cbar.set_label("Índice Preliminar Susceptibilidad a Inundación [0–1]")
    ax.set_title("Susceptibilidad Topográfica-Pluviométrica a Inundaciones (Malla 2.5 km)")
    ax.set_xlabel("Longitud (°)")
    ax.set_ylabel("Latitud (°)")
    fig.tight_layout()
    m4 = maps_dir / "04_susceptibilidad_inundaciones_malla.png"
    fig.savefig(m4, dpi=160)
    plt.close(fig)
    generated.append(m4.name)

    return generated


def write_gis_report(
    report_path: Path,
    rasters: Dict[str, np.ndarray],
    station_terrain_df: pd.DataFrame,
    grid_df: pd.DataFrame,
    maps: List[str],
) -> None:
    elev = rasters["elevation"]
    slope = rasters["slope"]

    lines = [
        "# Fase 9 – Informe de Análisis Geoespacial y Teledetección (Fin Etapa III)",
        "",
        f"**Fecha de generación UTC:** `{datetime.now(timezone.utc).isoformat()}`",
        "",
        "## 1. Resumen del Modelo Digital de Elevación Recortado (Copernicus DEM 30m)",
        f"- **Dimensiones de matriz recortada:** `{elev.shape[1]} columnas x {elev.shape[0]} filas` (CRS `EPSG:4326`).",
        f"- **Rango altitudinal del área de estudio:** `{np.nanmin(elev):.1f} m` a `{np.nanmax(elev):.1f} m s.n.m.` (media `{np.nanmean(elev):.1f} m`).",
        f"- **Pendiente media del territorio:** `{np.nanmean(slope):.2f}°` (percentil 90 = `{np.nanpercentile(slope, 90):.2f}°`, máximo = `{np.nanmax(slope):.2f}°`).",
        f"- **Celdas generadas en malla territorial (~2.5 km):** `{len(grid_df):,}` celdas con geometría PostGIS.",
        "",
        "## 2. Caracterización Morfométrica de las Estaciones de Monitoreo",
        "| Estación | Provincia | Altitud Reportada (m) | Altitud DEM 30m (m) | Pendiente 500m (°) | TPI | Unidad Geomorfológica |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :--- |",
    ]
    for _, r in station_terrain_df.iterrows():
        lines.append(
            f"| `{r['station_code']}` ({r['station_name']}) | {r['province']} | {int(r['reported_elevation_m'])} | {r['dem_elevation_m']} | {r['slope_mean_500m_deg']}° | {r['tpi_value']} | {r['landform_class']} |"
        )

    lines.extend([
        "",
        "## 3. Entregables Geoespaciales Persistidos para Modelado ML (Etapa IV)",
        "- **Rasters GeoTIFF (`data/processed/gis/`):** `dem_clipped_30m.tif`, `slope_deg_30m.tif`, `aspect_deg_30m.tif`, `tpi_30m.tif`.",
        "- **GeoPackage listo para QGIS (`data/processed/gis/climaterisk_territorial_grid.gpkg`):** Capas vectoriales `territorial_grid` y `stations_terrain`.",
        "- **Tablas PostGIS (`climaterisk_dw`):** `gis_station_terrain` y `gis_territorial_grid` con índices espaciales `GIST`.",
        "- **Cartografía generada (`reports/phase9_gis_maps/`):** " + ", ".join(f"`{m}`" for m in maps),
    ])

    report_path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    root_dir = Path(__file__).resolve().parent.parent.parent
    load_dotenv(root_dir / ".env")

    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        raise RuntimeError("No se encontró DATABASE_URL en .env")

    scope = json.loads((root_dir / "config" / "project_scope.json").read_text(encoding="utf-8-sig"))
    bbox = scope["study_area_bbox"]
    engine = create_engine(db_url, future=True)

    out_gis_dir = root_dir / "data" / "processed" / "gis"
    out_gis_dir.mkdir(parents=True, exist_ok=True)

    print("[INFO] 1/5 Uniendo y recortando Copernicus DEM 30m al área de estudio...")
    dem_2d, clipped_meta, clipped_transform = mosaic_and_clip_dem(
        root_dir / "data" / "raw" / "copernicus_dem", bbox, out_gis_dir
    )

    print("[INFO] 2/5 Calculando derivadas morfométricas (Pendiente, Orientación y TPI)...")
    rasters = compute_terrain_derivatives(dem_2d, clipped_meta, clipped_transform, out_gis_dir)

    print("[INFO] 3/5 Extrayendo perfil topográfico de las 15 estaciones de monitoreo...")
    station_terrain_df = extract_station_terrain_metrics(engine, rasters, clipped_transform)

    print("[INFO] 4/5 Construyendo malla territorial (~2.5 km) e interpolación IDW...")
    grid_df = build_territorial_risk_grid(engine, bbox, rasters, clipped_transform, step_deg=0.025)

    print("[INFO] 5/5 Persistiendo tablas en PostGIS, GeoPackage y generando mapas...")
    persist_gis_to_postgis_and_files(engine, station_terrain_df, grid_df, out_gis_dir)
    maps = generate_gis_maps(
        rasters,
        clipped_transform,
        station_terrain_df,
        grid_df,
        root_dir / "reports" / "phase9_gis_maps",
    )

    report_path = root_dir / "docs" / "09_gis" / "01_informe_analisis_geoespacial.md"
    write_gis_report(report_path, rasters, station_terrain_df, grid_df, maps)

    print(f"[OK] Fase 9 completada. {len(grid_df):,} celdas espaciales cargadas en PostGIS.")
    print(f"[OK] Informe GIS generado en: {report_path}")


if __name__ == "__main__":
    main()