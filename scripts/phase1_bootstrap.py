"""
Fase 1: Inicialización de configuración científica y delimitación espacial de ClimateRisk.
Genera el archivo canónico config/project_scope.json que servirá como entrada
para la catalogación y descarga de datos (Fases 4 y 5).
"""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List
import bibtexparser
from pydantic import BaseModel, Field, field_validator


class BoundingBox(BaseModel):
    min_lon: float = Field(..., description="Longitud mínima (Oeste) en EPSG:4326")
    min_lat: float = Field(..., description="Latitud mínima (Sur) en EPSG:4326")
    max_lon: float = Field(..., description="Longitud máxima (Este) en EPSG:4326")
    max_lat: float = Field(..., description="Latitud máxima (Norte) en EPSG:4326")
    buffer_km: float = Field(default=15.0, description="Buffer perimetral para evitar efecto borde")
    crs: str = Field(default="EPSG:4326")

    @field_validator("min_lon", "max_lon")
    @classmethod
    def validate_ecuador_lon(cls, v: float) -> float:
        if not (-82.0 <= v <= -75.0):
            raise ValueError(f"Longitud fuera de rango continental de Ecuador: {v}")
        return v

    @field_validator("min_lat", "max_lat")
    @classmethod
    def validate_ecuador_lat(cls, v: float) -> float:
        if not (-5.5 <= v <= 1.6):
            raise ValueError(f"Latitud fuera de rango continental de Ecuador: {v}")
        return v


class ProvinceScope(BaseModel):
    name: str
    dpa_code: str
    cantons: List[str]


class ProjectScopeConfig(BaseModel):
    project_name: str = "ClimateRisk"
    version: str = "0.1.0-phase1"
    generated_at_utc: str
    temporal_window: Dict[str, str]
    provinces: List[ProvinceScope]
    study_area_bbox: BoundingBox
    research_questions: Dict[str, str]
    target_sources: List[str]


def validate_bibliography(bib_path: Path) -> int:
    if not bib_path.exists():
        raise FileNotFoundError(f"No se encontró el archivo bibliográfico: {bib_path}")

    raw_bib = bib_path.read_text(encoding="utf-8-sig")

    # Compatibilidad con bibtexparser v2.x y v1.x
    if hasattr(bibtexparser, "parse_string"):
        library = bibtexparser.parse_string(raw_bib)
        entries = library.entries
    else:
        bib_database = bibtexparser.loads(raw_bib)
        entries = bib_database.entries

    if len(entries) < 5:
        raise ValueError("La bibliografía base debe contener al menos 5 referencias científicas.")
    return len(entries)


def main() -> None:
    root_dir = Path(__file__).resolve().parent.parent
    bib_path = root_dir / "docs" / "01_investigacion" / "referencias.bib"
    output_config_path = root_dir / "config" / "project_scope.json"

    ref_count = validate_bibliography(bib_path)

    scope = ProjectScopeConfig(
        generated_at_utc=datetime.now(timezone.utc).isoformat(),
        temporal_window={
            "start_date": "2000-01-01",
            "end_date": "2025-12-31",
            "note": "Sujeto a auditoría de disponibilidad real en Fase 4 y Fase 6."
        },
        provinces=[
            ProvinceScope(
                name="Tungurahua",
                dpa_code="18",
                cantons=[
                    "Ambato", "Baños de Agua Santa", "Cevallos", "Mocha",
                    "Patate", "Quero", "San Pedro de Pelileo",
                    "Santiago de Píllaro", "Tisaleo"
                ]
            ),
            ProvinceScope(
                name="Chimborazo",
                dpa_code="06",
                cantons=[
                    "Riobamba", "Alausí", "Colta", "Cumandá", "Chambo",
                    "Chunchi", "Guamote", "Guano", "Pallatanga", "Penipe"
                ]
            )
        ],
        study_area_bbox=BoundingBox(
            min_lon=-79.25,
            min_lat=-2.55,
            max_lon=-78.00,
            max_lat=-0.95,
            buffer_km=15.0,
            crs="EPSG:4326"
        ),
        research_questions={
            "PI-1": "Evolución histórica de la precipitación en Tungurahua y Chimborazo.",
            "PI-2": "Variaciones y tendencias de temperatura media, máxima y mínima.",
            "PI-3": "Relación estadística y temporal entre precipitación y variables hidrológicas.",
            "PI-4": "Patrones temporales e indicadores en eventos climáticos extremos (SPI, máximos).",
            "PI-5": "Factores geográficos e hidrológicos asociados a susceptibilidad territorial.",
            "PI-6": "Desempeño comparativo de modelos ML bajo validación temporal y espacial."
        },
        target_sources=[
            "INAMHI",
            "NASA_POWER",
            "COPERNICUS_ERA5",
            "COPERNICUS_DEM",
            "ESA_WORLDCOVER",
            "INAMHI_GIS_AND_EVENT_INVENTORIES"
        ]
    )

    output_config_path.write_text(
        json.dumps(scope.model_dump(), indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    print(f"[OK] Bibliografía verificada: {ref_count} referencias científicas válidas.")
    print(f"[OK] Configuración espacial y alcance exportados a: {output_config_path}")


if __name__ == "__main__":
    main()
