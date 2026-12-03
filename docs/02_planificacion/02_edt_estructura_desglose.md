# Fase 2.2 – Estructura de Desglose del Trabajo (EDT / WBS)

```text
ClimateRisk v1.0 (Proyecto Integral)
│
├── 1.0 Etapa I: Investigación y Planificación (Semanas 1–3)
│   ├── 1.1 Planteamiento del problema, preguntas de investigación y objetivos (Fase 1)
│   ├── 1.2 Revisión bibliográfica y marco de antecedentes (Fase 1)
│   ├── 1.3 Definición de alcance, EDT, cronograma y plan de riesgos (Fase 2)
│   └── 1.4 Especificación de Requisitos de Software (ERS) y trazabilidad (Fase 3)
│
├── 2.0 Etapa II: Datos e Ingeniería de Datos (Semanas 4–11)
│   ├── 2.1 Auditoría de fuentes, catálogo de datasets y diccionario de variables (Fase 4)
│   ├── 2.2 Scripts de adquisición automatizada y control de versiones raw (Fase 5)
│   ├── 2.3 Análisis Exploratorio de Datos (EDA) e informe de calidad (Fase 6)
│   └── 2.4 Diseño de Data Warehouse, PostgreSQL/PostGIS y pipelines ETL (Fase 7)
│
├── 3.0 Etapa III: Inteligencia, GIS y Machine Learning (Semanas 12–19)
│   ├── 3.1 Cálculo de indicadores climatológicos (SPI, anomalías) e hidrológicos (Fase 8)
│   ├── 3.2 Procesamiento morfométrico DEM, capas vectoriales e interpolación (Fase 9)
│   ├── 3.3 Experimentación, validación temporal/espacial y registro MLflow (Fase 10)
│   └── 3.4 Mapas de susceptibilidad (deslizamientos e inundaciones) (Fase 10)
│
├── 4.0 Etapa IV: Desarrollo de Software (Semanas 20–27)
│   ├── 4.1 Diseño de arquitectura de software, diagramas UML y ADRs (Fase 11)
│   ├── 4.2 Desarrollo de API REST en FastAPI, seguridad JWT y servicios (Fase 12)
│   ├── 4.3 Desarrollo de interfaz base en React + TypeScript + filtros globales (Fase 13)
│   └── 4.4 Implementación de los 9 módulos interactivos del Dashboard (Fase 14)
│
├── 5.0 Etapa V: Calidad, Publicación y Documentación (Semanas 28–32)
│   ├── 5.1 Pruebas funcionales, unitarias, integración, rendimiento y seguridad (Fase 15)
│   ├── 5.2 Contenedorización Docker, CI/CD en GitHub Actions y despliegue (Fase 16)
│   └── 5.3 Documentación técnica, manuales y artículo/informe científico (Fase 17)
│
└── 6.0 Etapa VI: Operación y Mejora Continua (Post-Lanzamiento)
    ├── 6.1 Monitoreo de pipelines ETL y calidad de datos (Fase 18)
    └── 6.2 Monitoreo de deriva de modelos (data drift) y reentrenamiento (Fase 18)
