"""
Fase 3: Registro estructurado y validación de trazabilidad de la ERS de ClimateRisk.
Lee config/project_scope.json (Fase 1) y genera:
  - config/requirements_registry.json (Catálogo verificable de RF, RNF y Trazabilidad)
"""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List
from pydantic import BaseModel, Field


class FunctionalRequirement(BaseModel):
    req_id: str = Field(..., pattern=r"^RF-\d{2}$")
    module: str
    title: str
    priority: str = Field(..., pattern="^(Must|Should|Could)$")
    linked_pis: List[str]
    target_dashboards: List[str]


class NonFunctionalRequirement(BaseModel):
    req_id: str = Field(..., pattern=r"^RNF-\d{2}$")
    standard: str
    category: str
    metric: str
    threshold: str


class RequirementsRegistry(BaseModel):
    project_name: str = "ClimateRisk"
    phase_completed: str = "Fase 3 - Ingeniería de requisitos (ERS)"
    generated_at_utc: str
    standards_applied: List[str]
    functional_requirements: List[FunctionalRequirement]
    non_functional_requirements: List[NonFunctionalRequirement]
    coverage_summary: Dict[str, int]


def main() -> None:
    root_dir = Path(__file__).resolve().parent.parent
    scope_path = root_dir / "config" / "project_scope.json"
    docs_dir = root_dir / "docs" / "03_requisitos"
    output_path = root_dir / "config" / "requirements_registry.json"

    if not scope_path.exists():
        raise FileNotFoundError("Falta config/project_scope.json (Fase 1).")

    expected_docs = [
        "01_requisitos_funcionales.md",
        "02_requisitos_no_funcionales.md",
        "03_historias_usuario_casos_uso.md",
        "04_matriz_trazabilidad.md",
    ]
    for doc in expected_docs:
        if not (docs_dir / doc).exists():
            raise FileNotFoundError(f"Falta el entregable documental: {docs_dir / doc}")

    scope_data = json.loads(scope_path.read_text(encoding="utf-8-sig"))
    valid_pis = set(scope_data["research_questions"].keys())

    rfs: List[FunctionalRequirement] = [
        FunctionalRequirement(req_id="RF-01", module="Datos / Ingesta", title="Importación multiformato trazable con SHA-256", priority="Must", linked_pis=["PI-1", "PI-2", "PI-3"], target_dashboards=["Dashboard 9"]),
        FunctionalRequirement(req_id="RF-02", module="Datos / Calidad", title="Validación estructural y de rangos físicos", priority="Must", linked_pis=["PI-1", "PI-2", "PI-4"], target_dashboards=["Dashboard 9"]),
        FunctionalRequirement(req_id="RF-03", module="Datos / Ingesta", title="Actualización incremental idempotente sin sobrescribir raw", priority="Must", linked_pis=["PI-1", "PI-2"], target_dashboards=["Dashboard 9"]),
        FunctionalRequirement(req_id="RF-04", module="Meteorología", title="Consulta filtrada de series climáticas", priority="Must", linked_pis=["PI-1", "PI-2"], target_dashboards=["Dashboard 1", "Dashboard 2"]),
        FunctionalRequirement(req_id="RF-05", module="Meteorología", title="Agregación temporal dinámica con indicador de completitud", priority="Must", linked_pis=["PI-1", "PI-2"], target_dashboards=["Dashboard 1", "Dashboard 2"]),
        FunctionalRequirement(req_id="RF-06", module="Hidrología", title="Consulta de niveles de ríos y caudales", priority="Must", linked_pis=["PI-3"], target_dashboards=["Dashboard 3"]),
        FunctionalRequirement(req_id="RF-07", module="Hidrología", title="Análisis conjunto lluvia-caudal", priority="Should", linked_pis=["PI-3"], target_dashboards=["Dashboard 3"]),
        FunctionalRequirement(req_id="RF-08", module="GIS", title="Visualización de capas vectoriales y raster", priority="Must", linked_pis=["PI-5"], target_dashboards=["Dashboard 4", "Dashboard 6"]),
        FunctionalRequirement(req_id="RF-09", module="GIS", title="Interpolación espacial IDW con reporte de incertidumbre", priority="Should", linked_pis=["PI-1", "PI-5"], target_dashboards=["Dashboard 4"]),
        FunctionalRequirement(req_id="RF-10", module="Analítica", title="Cálculo de anomalías y SPI multiescala", priority="Must", linked_pis=["PI-1", "PI-2", "PI-4"], target_dashboards=["Dashboard 2", "Dashboard 5"]),
        FunctionalRequirement(req_id="RF-11", module="Analítica", title="Detección de eventos extremos y anomalías (P95/P99, Isolation Forest)", priority="Must", linked_pis=["PI-4", "PI-6"], target_dashboards=["Dashboard 5"]),
        FunctionalRequirement(req_id="RF-12", module="Machine Learning", title="Ejecución y consulta de predicciones y susceptibilidad", priority="Must", linked_pis=["PI-5", "PI-6"], target_dashboards=["Dashboard 6", "Dashboard 7"]),
        FunctionalRequirement(req_id="RF-13", module="Machine Learning", title="Auditoría de versiones, métricas e interpretabilidad ML", priority="Must", linked_pis=["PI-6"], target_dashboards=["Dashboard 7"]),
        FunctionalRequirement(req_id="RF-14", module="Dashboard", title="Sincronización de filtros globales y control de compatibilidad", priority="Must", linked_pis=["PI-1", "PI-2", "PI-3", "PI-4", "PI-5"], target_dashboards=["Dashboard 1..9"]),
        FunctionalRequirement(req_id="RF-15", module="Reportes", title="Exportación reproducible en CSV, XLSX y PDF", priority="Must", linked_pis=["PI-1", "PI-2", "PI-3"], target_dashboards=["Dashboard 8"]),
        FunctionalRequirement(req_id="RF-16", module="Administración", title="Gestión de usuarios y control de acceso basado en roles (RBAC)", priority="Must", linked_pis=["PI-6"], target_dashboards=["Dashboard 9"]),
        FunctionalRequirement(req_id="RF-17", module="Auditoría", title="Bitácora inmutable de operaciones ETL y entrenamientos", priority="Must", linked_pis=["PI-6"], target_dashboards=["Dashboard 9"]),
    ]

    # Verificar que todas las PI referenciadas existan en la Fase 1
    covered_pis = set()
    for rf in rfs:
        for pi in rf.linked_pis:
            if pi not in valid_pis:
                raise ValueError(f"Requisito {rf.req_id} referencia una PI inexistente: {pi}")
            covered_pis.add(pi)

    if covered_pis != valid_pis:
        missing = valid_pis - covered_pis
        raise ValueError(f"Preguntas de investigación sin cobertura de requisitos: {missing}")

    rnfs: List[NonFunctionalRequirement] = [
        NonFunctionalRequirement(req_id="RNF-01", standard="ISO/IEC 25010", category="Eficiencia de desempeño", metric="Latencia P95 endpoints REST", threshold="< 800 ms"),
        NonFunctionalRequirement(req_id="RNF-02", standard="ISO/IEC 25010", category="Eficiencia de desempeño", metric="Carga inicial Dashboard y capas MapLibre", threshold="< 2.5 s"),
        NonFunctionalRequirement(req_id="RNF-03", standard="ISO/IEC 25010", category="Fiabilidad", metric="Disponibilidad operativa", threshold=">= 99.0%"),
        NonFunctionalRequirement(req_id="RNF-04", standard="ISO/IEC 25010", category="Fiabilidad", metric="Recuperabilidad PostGIS", threshold="RPO <= 24h, RTO <= 1h"),
        NonFunctionalRequirement(req_id="RNF-05", standard="ISO/IEC 25010", category="Mantenibilidad", metric="Cobertura pruebas unitarias/integración", threshold=">= 75%"),
        NonFunctionalRequirement(req_id="RNF-06", standard="ISO/IEC 25010", category="Portabilidad", metric="Despliegue reproducible Docker", threshold="100% automatizado"),
        NonFunctionalRequirement(req_id="RNF-07", standard="ISO/IEC 27001", category="Control de acceso", metric="Autenticación JWT + Argon2id/bcrypt", threshold="TTL <= 30 min"),
        NonFunctionalRequirement(req_id="RNF-08", standard="ISO/IEC 27001", category="Criptografía", metric="Tráfico cifrado HTTPS", threshold="TLS 1.2+ obligatorio"),
        NonFunctionalRequirement(req_id="RNF-09", standard="ISO/IEC 27001", category="Seguridad aplicación", metric="Consultas parametrizadas y sanitización", threshold="0 vulnerabilidades críticas"),
        NonFunctionalRequirement(req_id="RNF-10", standard="ISO/IEC 27001", category="Gestión de secretos", metric="Secretos fuera del repositorio", threshold="0 credenciales expuestas"),
        NonFunctionalRequirement(req_id="RNF-11", standard="WCAG 2.2 AA", category="Perceptible", metric="Relación de contraste visual", threshold=">= 4.5:1 texto normal"),
        NonFunctionalRequirement(req_id="RNF-12", standard="WCAG 2.2 AA", category="Operable", metric="Navegación integral por teclado", threshold="100% controles accesibles"),
        NonFunctionalRequirement(req_id="RNF-13", standard="WCAG 2.2 AA", category="Comprensible", metric="Etiquetado ARIA en gráficos y mapas", threshold="Lighthouse >= 90"),
        NonFunctionalRequirement(req_id="RNF-14", standard="FAIR", category="Findable", metric="Identificadores persistentes y metadatos", threshold="100% entidades indexadas"),
        NonFunctionalRequirement(req_id="RNF-15", standard="FAIR", category="Accessible", metric="Recuperación vía protocolos abiertos REST", threshold="OpenAPI 3.x documentado"),
        NonFunctionalRequirement(req_id="RNF-16", standard="FAIR", category="Interoperable", metric="Estándares ISO 8601, SI y EPSG:4326/32717", threshold="100% cumplimiento esquema"),
        NonFunctionalRequirement(req_id="RNF-17", standard="FAIR", category="Reusable", metric="Trazabilidad de procedencia (SHA-256 + ETL)", threshold="100% registros auditables"),
    ]

    registry = RequirementsRegistry(
        generated_at_utc=datetime.now(timezone.utc).isoformat(),
        standards_applied=["ISO/IEC 25010", "ISO/IEC 27001", "WCAG 2.2 AA", "FAIR Principles"],
        functional_requirements=rfs,
        non_functional_requirements=rnfs,
        coverage_summary={
            "total_rf": len(rfs),
            "must_have_rf": sum(1 for r in rfs if r.priority == "Must"),
            "should_have_rf": sum(1 for r in rfs if r.priority == "Should"),
            "total_rnf": len(rnfs),
            "research_questions_covered": len(covered_pis),
        }
    )

    output_path.write_text(
        json.dumps(registry.model_dump(), indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    print(f"[OK] Entregables ERS verificados en: {docs_dir}")
    print(f"[OK] Trazabilidad 100% validada ({len(covered_pis)}/{len(valid_pis)} preguntas de investigación cubiertas).")
    print(f"[OK] Registro de requisitos exportado a: {output_path}")


if __name__ == "__main__":
    main()
