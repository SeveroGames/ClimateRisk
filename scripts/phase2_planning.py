"""
Fase 2: Generador y validador del Plan de Proyecto y Product Backlog de ClimateRisk.
Lee config/project_scope.json (Fase 1) y genera:
  - config/backlog.csv (Product Backlog priorizado por Sprint)
  - config/project_plan.json (Metadatos maestros de Sprints, Milestones y Riesgos)
"""

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import List
from pydantic import BaseModel, Field


class BacklogItem(BaseModel):
    item_id: str
    sprint: str
    phase: str
    milestone: str
    epic: str
    title: str
    priority: str = Field(..., pattern="^(Alta|Media|Baja)$")
    story_points: int = Field(..., ge=1, le=13)
    acceptance_criteria: str


def main() -> None:
    root_dir = Path(__file__).resolve().parent.parent
    scope_path = root_dir / "config" / "project_scope.json"
    backlog_csv_path = root_dir / "config" / "backlog.csv"
    plan_json_path = root_dir / "config" / "project_plan.json"

    if not scope_path.exists():
        raise FileNotFoundError(
            "No se encontró config/project_scope.json. Ejecuta primero la Fase 1."
        )

    scope_data = json.loads(scope_path.read_text(encoding="utf-8-sig"))

    backlog_items: List[BacklogItem] = [
        BacklogItem(
            item_id="CR-001", sprint="Sprint 1", phase="Fase 1", milestone="v0.1.0",
            epic="Investigación", title="Definir planteamiento del problema, preguntas y objetivos",
            priority="Alta", story_points=3,
            acceptance_criteria="Documentos aprobados en docs/01_investigacion y referencias.bib validado."
        ),
        BacklogItem(
            item_id="CR-002", sprint="Sprint 1", phase="Fase 2", milestone="v0.1.0",
            epic="Planificación", title="Establecer alcance, EDT, cronograma de 32 semanas y matriz de riesgos",
            priority="Alta", story_points=3,
            acceptance_criteria="Documentos en docs/02_planificacion y backlog.csv generados."
        ),
        BacklogItem(
            item_id="CR-003", sprint="Sprint 1", phase="Fase 3", milestone="v0.1.0",
            epic="Requisitos", title="Redactar Especificación de Requisitos de Software (ERS) e Historias de Usuario",
            priority="Alta", story_points=5,
            acceptance_criteria="ERS con métricas ISO/IEC 25010, 27001, WCAG 2.2, FAIR y matriz de trazabilidad."
        ),
        BacklogItem(
            item_id="CR-004", sprint="Sprint 1", phase="Fase 4", milestone="v0.1.0",
            epic="Ingeniería de Datos", title="Construir catálogo verificable de fuentes y diccionario de variables",
            priority="Alta", story_points=5,
            acceptance_criteria="Inventario real de estaciones en Tungurahua/Chimborazo y licencias documentadas."
        ),
        BacklogItem(
            item_id="CR-005", sprint="Sprint 2", phase="Fase 5", milestone="v0.1.0",
            epic="Ingeniería de Datos", title="Desarrollar conectores de descarga automatizada con hash SHA-256",
            priority="Alta", story_points=8,
            acceptance_criteria="Scripts ejecutables para INAMHI, NASA POWER, ERA5, DEM y WorldCover con logs."
        ),
        BacklogItem(
            item_id="CR-006", sprint="Sprint 2", phase="Fase 6", milestone="v0.1.0",
            epic="Calidad de Datos", title="Ejecutar Análisis Exploratorio de Datos (EDA) e informe de completitud",
            priority="Alta", story_points=8,
            acceptance_criteria="Notebooks EDA reproduciendo estadísticas, vacíos y decisión de cobertura temporal."
        ),
        BacklogItem(
            item_id="CR-007", sprint="Sprint 3", phase="Fase 7", milestone="v0.2.0",
            epic="Data Warehouse", title="Implementar esquema dimensional en PostgreSQL + PostGIS y pipelines ETL",
            priority="Alta", story_points=13,
            acceptance_criteria="Tablas dim_* y fact_* creadas, índices espaciales activos y carga trazable."
        ),
        BacklogItem(
            item_id="CR-008", sprint="Sprint 4", phase="Fase 8", milestone="v0.2.0",
            epic="Analítica", title="Calcular indicadores climatológicos (SPI, anomalías) e hidrológicos",
            priority="Alta", story_points=8,
            acceptance_criteria="Indicadores validados por estación y cuenca almacenados para consulta."
        ),
        BacklogItem(
            item_id="CR-009", sprint="Sprint 4", phase="Fase 9", milestone="v0.2.0",
            epic="GIS", title="Procesar DEM (pendiente, orientación, flujo), interpolación IDW y capas vectoriales",
            priority="Alta", story_points=8,
            acceptance_criteria="Capas raster y vectoriales homologadas en EPSG:4326 y EPSG:32717 en PostGIS."
        ),
        BacklogItem(
            item_id="CR-010", sprint="Sprint 5", phase="Fase 10", milestone="v0.3.0",
            epic="Machine Learning", title="Entrenar y validar Modelos A y B (Predicción de lluvia y Detección de anomalías)",
            priority="Alta", story_points=8,
            acceptance_criteria="Partición cronológica estricta y experimentos registrados en MLflow."
        ),
        BacklogItem(
            item_id="CR-011", sprint="Sprint 5", phase="Fase 10", milestone="v0.3.0",
            epic="Machine Learning", title="Desarrollar Modelos C y D (Susceptibilidad a deslizamientos e inundaciones)",
            priority="Alta", story_points=13,
            acceptance_criteria="Validación espacial aplicada; si faltan inventarios, implementar índice multicriterio."
        ),
        BacklogItem(
            item_id="CR-012", sprint="Sprint 6", phase="Fase 11", milestone="v0.4.0",
            epic="Arquitectura", title="Elaborar diagramas UML, modelo ER y registros de decisión (ADR)",
            priority="Media", story_points=5,
            acceptance_criteria="Diagramas de contexto, componentes, secuencia, despliegue y DER documentados."
        ),
        BacklogItem(
            item_id="CR-013", sprint="Sprint 6", phase="Fase 12", milestone="v0.4.0",
            epic="Backend", title="Implementar API REST en FastAPI con JWT, Pydantic y endpoints analíticos/GIS",
            priority="Alta", story_points=13,
            acceptance_criteria="OpenAPI (/docs) operativo, consultas PostGIS paginadas y pruebas unitarias."
        ),
        BacklogItem(
            item_id="CR-014", sprint="Sprint 7", phase="Fase 13", milestone="v0.5.0",
            epic="Frontend", title="Construir arquitectura base en React + TypeScript con filtros globales y temas",
            priority="Alta", story_points=8,
            acceptance_criteria="Navegación lateral, autenticación, filtros sincronizados y diseño responsive."
        ),
        BacklogItem(
            item_id="CR-015", sprint="Sprint 7", phase="Fase 14", milestone="v0.5.0",
            epic="Dashboard", title="Implementar los 9 módulos de visualización con Apache ECharts y MapLibre",
            priority="Alta", story_points=13,
            acceptance_criteria="Los 9 dashboards funcionales consumiendo la API real y exportando reportes."
        ),
        BacklogItem(
            item_id="CR-016", sprint="Sprint 8", phase="Fase 15", milestone="v1.0.0",
            epic="Calidad QA", title="Ejecutar pruebas funcionales, integración, rendimiento y seguridad",
            priority="Alta", story_points=8,
            acceptance_criteria="Pytest, Vitest y Playwright aprobados; reporte de rendimiento y cumplimiento ERS."
        ),
        BacklogItem(
            item_id="CR-017", sprint="Sprint 8", phase="Fase 16", milestone="v1.0.0",
            epic="Despliegue", title="Dockerizar servicios, configurar CI/CD en GitHub Actions y desplegar en la nube",
            priority="Alta", story_points=8,
            acceptance_criteria="Plataforma accesible vía HTTPS con backups y variables de entorno separadas."
        ),
        BacklogItem(
            item_id="CR-018", sprint="Sprint 8", phase="Fase 17", milestone="v1.0.0",
            epic="Documentación", title="Publicar manuales técnico/usuario y documentación científica reproducible",
            priority="Alta", story_points=5,
            acceptance_criteria="Repositorio público completo con licencia, README detallado y guías."
        ),
    ]

    # Exportar Backlog a CSV (UTF-8 con BOM para correcta apertura en Excel en Windows)
    with backlog_csv_path.open("w", newline="", encoding="utf-8-sig") as csvfile:
        fieldnames = list(BacklogItem.model_fields.keys())
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        for item in backlog_items:
            writer.writerow(item.model_dump())

    # Exportar resumen estructurado del plan
    total_points = sum(i.story_points for i in backlog_items)
    plan_summary = {
        "project_name": scope_data["project_name"],
        "phase_completed": "Fase 2 - Alcance, planificación y metodología",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "methodology": "Scrum incremental (8 Sprints x 4 semanas = 32 semanas) + CRISP-DM",
        "total_backlog_items": len(backlog_items),
        "total_story_points": total_points,
        "milestones": [
            {"tag": "v0.1.0", "name": "Data Foundation", "target_sprint": "Sprint 2"},
            {"tag": "v0.2.0", "name": "Data Warehouse & GIS Core", "target_sprint": "Sprint 4"},
            {"tag": "v0.3.0", "name": "ML Models Validated", "target_sprint": "Sprint 5"},
            {"tag": "v0.4.0", "name": "Backend API & Auth", "target_sprint": "Sprint 6"},
            {"tag": "v0.5.0", "name": "Interactive Dashboard", "target_sprint": "Sprint 7"},
            {"tag": "v1.0.0", "name": "Production Release", "target_sprint": "Sprint 8"}
        ]
    }

    plan_json_path.write_text(
        json.dumps(plan_summary, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    print(f"[OK] Backlog exportado a: {backlog_csv_path} ({len(backlog_items)} ítems, {total_points} puntos).")
    print(f"[OK] Plan maestro estructurado guardado en: {plan_json_path}")


if __name__ == "__main__":
    main()
