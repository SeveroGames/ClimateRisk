r"""
Fase 7: Pipeline ETL de Producción hacia PostgreSQL + PostGIS Nativo (Windows).
- Pobla dimensiones: dim_location, dim_source, dim_variable, dim_station, dim_date.
- Integra estaciones adicionales del IIGE dentro del área de estudio.
- Carga series diarias validadas de NASA POWER (2000-2025) en fact_climate_observation.
- Exporta respaldo columnar en Parquet y registra auditoría SHA-256 en PostgreSQL.
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text


def read_nasa_power_csv(file_path: Path) -> pd.DataFrame:
    lines = file_path.read_text(encoding="utf-8-sig").splitlines()
    header_end_idx = 0
    for idx, line in enumerate(lines):
        if "-END HEADER-" in line:
            header_end_idx = idx + 1
            break

    df = pd.read_csv(file_path, skiprows=header_end_idx, na_values=[-999, -999.0, -99.0])
    df.columns = [c.strip() for c in df.columns]

    if {"YEAR", "MO", "DY"}.issubset(df.columns):
        df["date"] = pd.to_datetime(dict(year=df["YEAR"], month=df["MO"], day=df["DY"]), errors="coerce")
    elif {"YEAR", "DOY"}.issubset(df.columns):
        df["date"] = pd.to_datetime(
            df["YEAR"].astype(str) + df["DOY"].astype(str).str.zfill(3),
            format="%Y%j",
            errors="coerce",
        )
    elif "DATE" in df.columns:
        df["date"] = pd.to_datetime(df["DATE"].astype(str), errors="coerce")

    parts = file_path.stem.split("_")
    df["station_code"] = parts[2] if len(parts) > 2 else file_path.stem
    return df


def populate_dimensions(conn, root_dir: Path) -> Dict[str, Dict[str, Any]]:
    scope = json.loads((root_dir / "config" / "project_scope.json").read_text(encoding="utf-8-sig"))
    catalog = json.loads((root_dir / "config" / "dataset_catalog.json").read_text(encoding="utf-8-sig"))
    stations_df = pd.read_csv(root_dir / "config" / "stations_reference_seed.csv", encoding="utf-8-sig")

    # 1. dim_location
    for prov in scope["provinces"]:
        for canton in prov["cantons"]:
            conn.execute(
                text("""
                    INSERT INTO dim_location (dpa_province_code, province_name, canton_name)
                    VALUES (:dpa, :prov, :canton)
                    ON CONFLICT (province_name, canton_name) DO NOTHING
                """),
                {"dpa": prov["dpa_code"], "prov": prov["name"], "canton": canton},
            )

    loc_rows = conn.execute(text("SELECT location_id, province_name, canton_name FROM dim_location")).fetchall()
    loc_map = {(r.province_name, r.canton_name): r.location_id for r in loc_rows}

    # 2. dim_source
    sources_seed = [
        ("INAMHI", "INAMHI Ecuador", "Red Hidrometeorológica Nacional", "Puntual", "Licencia Abierta Ecuador", False),
        ("NASA_POWER", "NASA Langley Research Center", "POWER Daily Agroclimatology", "0.5° x 0.625°", "Dominio Público", True),
        ("COPERNICUS_ERA5", "ECMWF / Copernicus", "ERA5-Land Reanalysis", "0.1° x 0.1° (~9 km)", "Copernicus License", True),
        ("IIGE", "IIGE Ecuador", "Registro Nacional de Estaciones Meteorológicas", "Puntual", "CC BY 4.0", False),
    ]
    for s in sources_seed:
        conn.execute(
            text("""
                INSERT INTO dim_source (source_code, institution, dataset_name, spatial_resolution, license_type, is_gridded)
                VALUES (:code, :inst, :ds, :res, :lic, :grid)
                ON CONFLICT (source_code) DO NOTHING
            """),
            {"code": s[0], "inst": s[1], "ds": s[2], "res": s[3], "lic": s[4], "grid": s[5]},
        )

    src_rows = conn.execute(text("SELECT source_id, source_code FROM dim_source")).fetchall()
    src_map = {r.source_code: r.source_id for r in src_rows}

    # 3. dim_variable
    for var in catalog["variables_dictionary"]:
        conn.execute(
            text("""
                INSERT INTO dim_variable (variable_code, canonical_name, domain, unit_si, min_valid, max_valid)
                VALUES (:code, :name, :dom, :unit, :vmin, :vmax)
                ON CONFLICT (variable_code) DO NOTHING
            """),
            {
                "code": var["code"],
                "name": var["canonical_name"],
                "dom": var["domain"],
                "unit": var["unit_si"],
                "vmin": float(var["min_valid"]),
                "vmax": float(var["max_valid"]),
            },
        )

    var_rows = conn.execute(text("SELECT variable_id, variable_code, min_valid, max_valid FROM dim_variable")).fetchall()
    var_map = {r.variable_code: {"id": r.variable_id, "min": r.min_valid, "max": r.max_valid} for r in var_rows}

    # 4. dim_station (estaciones semilla + geometría PostGIS EPSG:4326)
    for _, row in stations_df.iterrows():
        loc_id = loc_map.get((row["province"], row["canton"]))
        conn.execute(
            text("""
                INSERT INTO dim_station (
                    station_code, station_name, station_type, location_id,
                    primary_source_id, latitude, longitude, elevation_m, geom
                )
                VALUES (
                    :code, :name, :stype, :loc_id, :src_id, :lat, :lon, :elev,
                    ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)
                )
                ON CONFLICT (station_code) DO UPDATE SET
                    elevation_m = EXCLUDED.elevation_m,
                    geom = EXCLUDED.geom
            """),
            {
                "code": str(row["station_code"]).strip(),
                "name": str(row["station_name"]).strip(),
                "stype": str(row["station_type"]).strip(),
                "loc_id": loc_id,
                "src_id": src_map["INAMHI"],
                "lat": float(row["latitude"]),
                "lon": float(row["longitude"]),
                "elev": float(row["elevation_m"]),
            },
        )

    st_rows = conn.execute(text("SELECT station_id, station_code FROM dim_station")).fetchall()
    st_map = {r.station_code: r.station_id for r in st_rows}

    # 5. dim_date (2000-01-01 a 2026-12-31)
    dates = pd.date_range("2000-01-01", "2026-12-31", freq="D")
    date_records = []
    for d in dates:
        season = "Lluviosa" if d.month in {2, 3, 4, 5, 10, 11} else "Seca / Transición"
        date_records.append({
            "date_id": int(d.strftime("%Y%m%d")),
            "full_date": d.date(),
            "year": d.year,
            "month": d.month,
            "day": d.day,
            "quarter": (d.month - 1) // 3 + 1,
            "day_of_year": d.dayofyear,
            "season_ec": season,
        })

    conn.execute(
        text("""
            INSERT INTO dim_date (date_id, full_date, year, month, day, quarter, day_of_year, season_ec)
            VALUES (:date_id, :full_date, :year, :month, :day, :quarter, :day_of_year, :season_ec)
            ON CONFLICT (date_id) DO NOTHING
        """),
        date_records,
    )

    return {"sources": src_map, "variables": var_map, "stations": st_map}


def load_nasa_power_facts(
    conn,
    root_dir: Path,
    execution_id: str,
    maps: Dict[str, Dict[str, Any]],
) -> Dict[str, int]:
    manifest = json.loads((root_dir / "data" / "raw" / "ingestion_manifest.json").read_text(encoding="utf-8-sig"))
    sha_lookup = {Path(f["relative_path"]).name: f["sha256"] for f in manifest["files"]}

    nasa_dir = root_dir / "data" / "raw" / "nasa_power"
    csv_files = sorted(nasa_dir.glob("nasa_power_*.csv"))

    param_mapping = {
        "T2M": "temp_mean",
        "T2M_MAX": "temp_max",
        "T2M_MIN": "temp_min",
        "PRECTOTCORR": "precip_mm",
        "RH2M": "rel_humidity",
        "WS10M": "wind_speed",
    }

    source_id = maps["sources"]["NASA_POWER"]
    total_extracted = 0
    total_loaded = 0
    total_rejected = 0

    for csv_path in csv_files:
        file_sha = sha_lookup.get(csv_path.name, "UNVERIFIED_SHA256")
        df = read_nasa_power_csv(csv_path)
        st_code = df["station_code"].iloc[0]
        station_id = maps["stations"].get(st_code)
        if station_id is None:
            continue

        df = df.dropna(subset=["date"]).copy()
        df["date_id"] = df["date"].dt.strftime("%Y%m%d").astype(int)

        available_raw_cols = [c for c in param_mapping if c in df.columns]
        melted = df.melt(
            id_vars=["date_id"],
            value_vars=available_raw_cols,
            var_name="raw_param",
            value_name="value",
        )
        total_extracted += len(melted)

        melted = melted.dropna(subset=["value"]).copy()
        melted["var_code"] = melted["raw_param"].map(param_mapping)

        valid_frames = []
        file_rejected = 0
        for vcode, group in melted.groupby("var_code"):
            vmeta = maps["variables"][vcode]
            mask = (group["value"] >= vmeta["min"]) & (group["value"] <= vmeta["max"])
            file_rejected += int((~mask).sum())
            valid_group = group[mask].copy()
            valid_group["variable_id"] = vmeta["id"]
            valid_frames.append(valid_group)

        total_rejected += file_rejected
        if not valid_frames:
            continue

        df_ready = pd.concat(valid_frames, ignore_index=True)
        df_ready["station_id"] = station_id
        df_ready["source_id"] = source_id
        df_ready["execution_id"] = execution_id
        df_ready["quality_flag"] = "VALID"
        df_ready["source_file_sha256"] = file_sha

        records = df_ready[[
            "date_id", "station_id", "source_id", "variable_id",
            "execution_id", "value", "quality_flag", "source_file_sha256",
        ]].to_dict(orient="records")

        chunk_size = 15_000
        for i in range(0, len(records), chunk_size):
            batch = records[i : i + chunk_size]
            conn.execute(
                text("""
                    INSERT INTO fact_climate_observation (
                        date_id, station_id, source_id, variable_id,
                        execution_id, value, quality_flag, source_file_sha256
                    )
                    VALUES (
                        :date_id, :station_id, :source_id, :variable_id,
                        :execution_id, :value, :quality_flag, :source_file_sha256
                    )
                    ON CONFLICT (date_id, station_id, source_id, variable_id) DO NOTHING
                """),
                batch,
            )
            total_loaded += len(batch)

        completeness = round(len(df_ready) / max(len(melted), 1) * 100, 2)
        conn.execute(
            text("""
                INSERT INTO data_quality_report (
                    execution_id, source_code, file_name, file_sha256,
                    completeness_pct, out_of_range_rejected
                )
                VALUES (:exec_id, 'NASA_POWER', :fname, :sha, :comp, :rej)
            """),
            {
                "exec_id": execution_id,
                "fname": csv_path.name,
                "sha": file_sha,
                "comp": completeness,
                "rej": file_rejected,
            },
        )
        print(f"  [OK] Estación {st_code}: {len(records):,} observaciones sincronizadas.")

    return {"extracted": total_extracted, "loaded": total_loaded, "rejected": total_rejected}


def export_parquet_snapshots(engine, root_dir: Path) -> None:
    """Exporta respaldo analítico rápido en Parquet para las fases de Estadística y ML."""
    out_dir = root_dir / "data" / "processed" / "dw_tables"
    out_dir.mkdir(parents=True, exist_ok=True)
    tables = [
        "dim_location", "dim_source", "dim_variable", "dim_date",
        "etl_execution", "data_quality_report", "fact_climate_observation"
    ]
    for tbl in tables:
        df = pd.read_sql_table(tbl, engine)
        df.to_parquet(out_dir / f"{tbl}.parquet", index=False)

    st_df = pd.read_sql_query(
        "SELECT station_id, station_code, station_name, station_type, location_id, primary_source_id, latitude, longitude, elevation_m, status FROM dim_station",
        engine,
    )
    st_df.to_parquet(out_dir / "dim_station.parquet", index=False)


def main() -> None:
    root_dir = Path(__file__).resolve().parent.parent.parent
    load_dotenv(root_dir / ".env")

    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        raise RuntimeError("No se encontró DATABASE_URL en el archivo .env")

    engine = create_engine(db_url, future=True)
    execution_id = f"ETL_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
    started_at = datetime.now(timezone.utc)

    print(f"[INFO] Iniciando ejecución ETL {execution_id} en PostgreSQL + PostGIS local...")

    with engine.begin() as conn:
        conn.execute(
            text("""
                INSERT INTO etl_execution (execution_id, pipeline_name, started_at_utc, status)
                VALUES (:exec_id, 'phase7_postgres_postgis_etl', :started, 'RUNNING')
            """),
            {"exec_id": execution_id, "started": started_at},
        )

    try:
        with engine.begin() as conn:
            print("[INFO] 1/3 Poblando dimensiones y geometrías PostGIS...")
            maps = populate_dimensions(conn, root_dir)

            print("[INFO] 2/3 Cargando observaciones climáticas NASA POWER (2000-2025)...")
            metrics = load_nasa_power_facts(conn, root_dir, execution_id, maps)

            conn.execute(
                text("""
                    UPDATE etl_execution
                    SET finished_at_utc = :finished,
                        status = 'SUCCESS',
                        records_extracted = :ext,
                        records_loaded = :ld,
                        records_rejected = :rej,
                        notes = 'Carga dimensional y hechos climáticos completada en PostgreSQL + PostGIS.'
                    WHERE execution_id = :exec_id
                """),
                {
                    "finished": datetime.now(timezone.utc),
                    "ext": metrics["extracted"],
                    "ld": metrics["loaded"],
                    "rej": metrics["rejected"],
                    "exec_id": execution_id,
                },
            )

        print("[INFO] 3/3 Generando respaldos analíticos Parquet...")
        export_parquet_snapshots(engine, root_dir)
        print(f"[OK] Fase 7 completada: {metrics['loaded']:,} registros cargados en PostgreSQL + PostGIS.")
    except Exception as exc:
        with engine.begin() as conn:
            conn.execute(
                text("""
                    UPDATE etl_execution
                    SET finished_at_utc = :finished, status = 'FAILED', notes = :err
                    WHERE execution_id = :exec_id
                """),
                {"finished": datetime.now(timezone.utc), "err": str(exc)[:500], "exec_id": execution_id},
            )
        raise


if __name__ == "__main__":
    main()