r"""
Descarga modular por año de Copernicus ERA5-Land para Tungurahua y Chimborazo
evitando el límite de tamaño por petición (cost limits exceeded) de CDS API.
"""

import json
from datetime import datetime, timezone
from pathlib import Path
import cdsapi
from phase5_ingestion import build_inventory_manifest, setup_logger


def main() -> None:
    root_dir = Path(__file__).resolve().parent.parent
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    logger = setup_logger(root_dir / "logs", f"era5_{run_id}")

    scope = json.loads((root_dir / "config" / "project_scope.json").read_text(encoding="utf-8-sig"))
    bbox = scope["study_area_bbox"]
    # Formato CDS: [North, West, South, East]
    area = [bbox["max_lat"], bbox["min_lon"], bbox["min_lat"], bbox["max_lon"]]

    output_dir = root_dir / "data" / "raw" / "era5"
    output_dir.mkdir(parents=True, exist_ok=True)

    client = cdsapi.Client()
    years = ["2020", "2021", "2022", "2023", "2024", "2025"]
    results = {}

    for year in years:
        target_nc = output_dir / f"era5_land_tungurahua_chimborazo_{year}.nc"
        if target_nc.exists() and target_nc.stat().st_size > 10_000:
            logger.info(f"Archivo ya existe, se omite: {target_nc.name}")
            results[year] = "ALREADY_EXISTS"
            continue

        logger.info(f"Solicitando ERA5-Land año {year} a Copernicus CDS (puede tardar 1-3 min en cola)...")
        try:
            client.retrieve(
                "reanalysis-era5-land",
                {
                    "variable": [
                        "2m_temperature",
                        "total_precipitation",
                        "10m_u_component_of_wind",
                        "10m_v_component_of_wind",
                    ],
                    "year": [year],
                    "month": [f"{m:02d}" for m in range(1, 13)],
                    "day": [f"{d:02d}" for d in range(1, 32)],
                    "time": ["00:00", "06:00", "12:00", "18:00"],
                    "area": area,
                    "data_format": "netcdf",
                },
                str(target_nc),
            )
            logger.info(f"Descargado correctamente: {target_nc.name}")
            results[year] = "DOWNLOADED"
        except Exception as exc:
            logger.error(f"Error descargando año {year}: {exc}")
            results[year] = f"FAILED: {exc}"

    build_inventory_manifest(root_dir, run_id, {"era5_yearly": results}, logger)
    logger.info("Proceso ERA5-Land por año finalizado.")


if __name__ == "__main__":
    main()
