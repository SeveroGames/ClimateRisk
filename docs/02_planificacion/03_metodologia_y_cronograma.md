# Fase 2.3 – Metodología, Cronograma e Hitos (Milestones)

## 1. Marco Metodológico
Se adopta un enfoque **híbrido incremental (Scrum + CRISP-DM / Ingeniería de Datos)**:
- **Iteraciones (Sprints):** 8 Sprints estructurados de **4 semanas cada uno** (total: **32 semanas**), con revisiones técnicas al cierre de cada sprint basadas en entregables verificables (*Definition of Done*).
- **Control de Versiones Semántico (`SemVer`):**
  - `v0.1.0`: **Hito Data Foundation** (Fases 1–6: investigación, catálogo, descarga raw y EDA).
  - `v0.2.0`: **Data Warehouse & Analytics Core** (Fases 7–9: PostGIS, ETL, estadística y capas GIS).
  - `v0.3.0`: **ML Models Validated** (Fase 10: modelos entrenados, evaluados y versionados en MLflow).
  - `v0.4.0`: **Backend API & Auth** (Fases 11–12: arquitectura y endpoints FastAPI operativos).
  - `v0.5.0`: **Interactive Web Platform** (Fases 13–14: React + TypeScript + 9 dashboards).
  - `v1.0.0`: **Production Release** (Fases 15–17: QA completo, despliegue público y documentación).

## 2. Cronograma Maestro por Sprints

| Sprint | Semanas | Fases Cubiertas | Entregable Principal / Hito |
| :--- | :--- | :--- | :--- |
| **Sprint 1** | Sem 1 – 4 | Fases 1, 2, 3, 4 | Documentación científica, ERS, catálogo de fuentes y diccionario de variables. |
| **Sprint 2** | Sem 5 – 8 | Fases 5, 6 | Scripts de ingesta, repositorio `data/raw` con hashes, notebooks EDA e informe de calidad (**Hito v0.1**). |
| **Sprint 3** | Sem 9 – 12 | Fase 7 | Modelo dimensional en PostgreSQL + PostGIS y pipelines ETL automatizados. |
| **Sprint 4** | Sem 13 – 16 | Fases 8, 9 | Indicadores climáticos/hidrológicos (SPI, anomalías) y capas GIS procesadas (**Hito v0.2**). |
| **Sprint 5** | Sem 17 – 20 | Fase 10 | Modelos ML (precipitación, anomalías, deslizamientos, inundaciones) en MLflow (**Hito v0.3**). |
| **Sprint 6** | Sem 21 – 24 | Fases 11, 12 | Arquitectura UML/ADRs y Backend FastAPI con JWT y endpoints analíticos (**Hito v0.4**). |
| **Sprint 7** | Sem 25 – 28 | Fases 13, 14 | Frontend React + TypeScript con los 9 módulos del dashboard y mapas interactivos (**Hito v0.5**). |
| **Sprint 8** | Sem 29 – 32 | Fases 15, 16, 17 | Suite de pruebas QA, despliegue Docker + CI/CD y documentación final (**Hito v1.0**). |
