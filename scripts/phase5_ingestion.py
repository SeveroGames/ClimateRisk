r"""
Fase 5: Pipeline de Adquisición, Ingesta Automatizada y Control de Integridad (SHA-256).
- Descarga series históricas diarias (2000-2025) de NASA POWER para las estaciones semilla.
- Descarga cuadrículas GeoTIFF de Copernicus DEM 30m (S02_W079 y S03_W079) desde AWS S3.
- Descarga ERA5-Land si existe configuración en %USERPROFILE%\.cdsapirc.
- Calcula hashes SHA-256 de todos los archivos en data/raw y data/external y genera
  el manifiesto de trazabilidad data/raw/ingestion_manifest.json.
"""

import csv
import hashlib
import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List
import requests
from tqdm import tqdm


def setup_logger(log_dir: Path, run_id: str) -> logging.Logger:
    log_file = log_dir / f"ingestion_{run_id}.log"
    logger = logging.getLogger("ClimateRiskIngestion")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
    fh = logging.FileHandler(log_file, encoding="utf-8")
    fh.setFormatter(formatter)
    ch = logging.StreamHandler()
    ch.setFormatter(formatter)

    logger.addHandler(fh)
    logger.addHandler(ch)
    return logger


def compute_sha256(file_path: Path) -> str:
    sha256 = hashlib.sha256()
    with file_path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def download_nasa_power_stations(
    stations_csv: Path,
    output_dir: Path,
    start_ymd: str,
    end_ymd: str,
    logger: logging.Logger,
) -> Dict[str, int]:
    """Descarga series diarias completas en formato CSV desde NASA POWER API."""
    endpoint = "https://power.larc.nasa.gov/api/temporal/daily/point"
    params_list = "T2M,T2M_MAX,T2M_MIN,PRECTOTCORR,RH2M,WS10M,WD10M"

    with stations_csv.open(encoding="utf-8-sig") as f:
        stations = list(csv.DictReader(f))

    stats = {"downloaded": 0, "skipped_existing": 0, "failed": 0}
    logger.info(f"Iniciando ingesta NASA POWER ({start_ymd} -> {end_ymd}) para {len(stations)} puntos...")

    for st in tqdm(stations, desc="NASA POWER", unit="estación"):
        code = st["station_code"].strip()
        province = st["province"].strip().lower().replace(" ", "_")
        target_file = output_dir / f"nasa_power_{code}_{province}_{start_ymd}_{end_ymd}.csv"

        if target_file.exists() and target_file.stat().st_size > 500:
            stats["skipped_existing"] += 1
            continue

        query_params = {
            "parameters": params_list,
            "community": "AG",
            "longitude": float(st["longitude"]),
            "latitude": float(st["latitude"]),
            "start": start_ymd,
            "end": end_ymd,
            "format": "CSV",
        }

        try:
            resp = requests.get(endpoint, params=query_params, timeout=60)
            if resp.status_code == 200 and len(resp.text) > 500:
                target_file.write_text(resp.text, encoding="utf-8")
                stats["downloaded"] += 1
            else:
                logger.error(f"Error HTTP {resp.status_code} en estación {code}")
                stats["failed"] += 1
        except requests.RequestException as exc:
            logger.error(f"Excepción de red en estación {code}: {exc}")
            stats["failed"] += 1

        time.sleep(0.5)  # Pausa cortesía para evitar rate-limit de NASA API

    return stats


def download_copernicus_dem_tiles(output_dir: Path, logger: logging.Logger) -> Dict[str, int]:
    """Descarga cuadrículas GeoTIFF GLO-30 que cubren Tungurahua y Chimborazo desde AWS S3."""
    tiles = [
        "Copernicus_DSM_COG_10_S02_00_W079_00_DEM",
        "Copernicus_DSM_COG_10_S03_00_W079_00_DEM",
    ]
    base_url = "https://copernicus-dem-30m.s3.amazonaws.com"
    stats = {"downloaded": 0, "skipped_existing": 0, "failed": 0}

    logger.info("Verificando/descargando modelos digitales de elevación Copernicus DEM 30m...")
    for tile in tiles:
        url = f"{base_url}/{tile}/{tile}.tif"
        target_file = output_dir / f"{tile}.tif"

        if target_file.exists() and target_file.stat().st_size > 1_000_000:
            stats["skipped_existing"] += 1
            logger.info(f"DEM ya existe localmente: {target_file.name}")
            continue

        try:
            with requests.get(url, stream=True, timeout=120) as r:
                r.raise_for_status()
                total_size = int(r.headers.get("content-length", 0))
                with target_file.open("wb") as f, tqdm(
                    total=total_size, unit="B", unit_scale=True, desc=tile[-15:]
                ) as pbar:
                    for chunk in r.iter_content(chunk_size=1024 * 256):
                        if chunk:
                            f.write(chunk)
                            pbar.update(len(chunk))
            stats["downloaded"] += 1
            logger.info(f"DEM descargado correctamente: {target_file.name}")
        except Exception as exc:
            logger.error(f"No se pudo descargar el tile DEM {tile}: {exc}")
            if target_file.exists():
                target_file.unlink()
            stats["failed"] += 1

    return stats


def try_download_era5_sample(output_dir: Path, bbox: Dict[str, float], logger: logging.Logger) -> str:
    """Descarga ERA5-Land solo si el usuario configuró %USERPROFILE%\\.cdsapirc."""
    cdsapirc = Path.home() / ".cdsapirc"
    if not cdsapirc.exists():
        logger.warning(
            "No se detectó %USERPROFILE%\\.cdsapirc. Se omite descarga automática de ERA5-Land."
        )
        return "SKIPPED_NO_CREDENTIALS"

    target_nc = output_dir / "era5_land_tungurahua_chimborazo_2020_2025.nc"
    if target_nc.exists() and target_nc.stat().st_size > 10_000:
        return "ALREADY_EXISTS"

    try:
        import cdsapi

        client = cdsapi.Client()
        # Formato área CDS: [North, West, South, East]
        area = [bbox["max_lat"], bbox["min_lon"], bbox["min_lat"], bbox["max_lon"]]
        logger.info("Enviando solicitud a Copernicus CDS (ERA5-Land)...")
        client.retrieve(
            "reanalysis-era5-land",
            {
                "variable": [
                    "2m_temperature",
                    "total_precipitation",
                    "10m_u_component_of_wind",
                    "10m_v_component_of_wind",
                ],
                "year": ["2020", "2021", "2022", "2023", "2024", "2025"],
                "month": [f"{m:02d}" for m in range(1, 13)],
                "day": [f"{d:02d}" for d in range(1, 32)],
                "time": ["00:00", "06:00", "12:00", "18:00"],
                "area": area,
                "data_format": "netcdf",
            },
            str(target_nc),
        )
        return "DOWNLOADED"
    except Exception as exc:
        logger.error(f"Error en solicitud Copernicus CDS: {exc}")
        return f"FAILED: {exc}"


def build_inventory_manifest(
    root_dir: Path, run_id: str, execution_summary: Dict[str, Any], logger: logging.Logger
) -> Path:
    """Cataloga todos los archivos en data/raw y data/external con su hash SHA-256."""
    records: List[Dict[str, Any]] = []
    scan_dirs = [root_dir / "data" / "raw", root_dir / "data" / "external"]

    for base_dir in scan_dirs:
        if not base_dir.exists():
            continue
        for file_path in sorted(base_dir.rglob("*")):
            if file_path.is_file() and file_path.name not in {".gitkeep", "ingestion_manifest.json"}:
                rel_path = file_path.relative_to(root_dir).as_posix()
                source_folder = file_path.parent.name
                records.append(
                    {
                        "file_name": file_path.name,
                        "relative_path": rel_path,
                        "source_group": source_folder,
                        "extension": file_path.suffix.lower(),
                        "size_bytes": file_path.stat().st_size,
                        "sha256": compute_sha256(file_path),
                        "modified_utc": datetime.fromtimestamp(
                            file_path.stat().st_mtime, tz=timezone.utc
                        ).isoformat(),
                    }
                )

    manifest = {
        "project": "ClimateRisk",
        "phase": "Fase 5 - Adquisición e ingesta de datos",
        "execution_id": run_id,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_summary": execution_summary,
        "total_cataloged_files": len(records),
        "files": records,
    }

    manifest_path = root_dir / "data" / "raw" / "ingestion_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    logger.info(f"Manifiesto SHA-256 generado con {len(records)} archivos en: {manifest_path}")
    return manifest_path


def main() -> None:
    root_dir = Path(__file__).resolve().parent.parent
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    logger = setup_logger(root_dir / "logs", run_id)

    scope_path = root_dir / "config" / "project_scope.json"
    stations_csv = root_dir / "config" / "stations_reference_seed.csv"

    scope = json.loads(scope_path.read_text(encoding="utf-8-sig"))
    bbox = scope["study_area_bbox"]

    # 1. Descargar NASA POWER (2000-01-01 a 2025-12-31)
    nasa_stats = download_nasa_power_stations(
        stations_csv=stations_csv,
        output_dir=root_dir / "data" / "raw" / "nasa_power",
        start_ymd="20000101",
        end_ymd="20251231",
        logger=logger,
    )

    # 2. Descargar Copernicus DEM 30m (Tungurahua y Chimborazo)
    dem_stats = download_copernicus_dem_tiles(
        output_dir=root_dir / "data" / "raw" / "copernicus_dem",
        logger=logger,
    )

    # 3. Intentar ERA5-Land si existe .cdsapirc
    era5_status = try_download_era5_sample(
        output_dir=root_dir / "data" / "raw" / "era5",
        bbox=bbox,
        logger=logger,
    )

    # 4. Generar manifiesto SHA-256 de todos los datos crudos y externos
    summary = {
        "nasa_power": nasa_stats,
        "copernicus_dem": dem_stats,
        "era5_land": era5_status,
    }
    build_inventory_manifest(root_dir, run_id, summary, logger)
    logger.info("Fase 5 finalizada con éxito.")


if __name__ == "__main__":
    main()

