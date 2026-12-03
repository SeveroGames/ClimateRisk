# Fase 3.4 – Matriz de Trazabilidad de Requisitos

Esta matriz garantiza que cada pregunta de investigación definida en la Fase 1 esté cubierta por requisitos verificables, implementada en un módulo específico del sistema y asociada a un criterio de verificación en la Fase 15.

| Pregunta Inv. (Fase 1) | Requisitos Funcionales | Requisitos No Funcionales | Historias / Casos de Uso | Módulos Dashboard (Fase 14) | Método de Verificación (Fase 15) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **PI-1** (Evolución precipitación) | `RF-01`, `RF-04`, `RF-05`, `RF-14`, `RF-15` | `RNF-01`, `RNF-14`, `RNF-16` | `HU-01`, `CU-02`, `CU-05` | Dashboard 1 (Overview), Dashboard 2 (Clima), Dashboard 8 (Reportes) | Pruebas de integración API + validación numérica contra series crudas. |
| **PI-2** (Variaciones temperatura) | `RF-04`, `RF-05`, `RF-10`, `RF-14` | `RNF-01`, `RNF-11`, `RNF-16` | `CU-02`, `CU-05` | Dashboard 1 (Overview), Dashboard 2 (Clima) | Pruebas unitarias de agregación térmica y contraste UI. |
| **PI-3** (Relación lluvia-hidrología) | `RF-06`, `RF-07`, `RF-10` | `RNF-01`, `RNF-16` | `HU-02`, `CU-02` | Dashboard 3 (Hidrología) | Verificación de correlación cruzada y alineación temporal en Pytest. |
| **PI-4** (Eventos extremos y SPI) | `RF-02`, `RF-10`, `RF-11` | `RNF-05`, `RNF-17` | `HU-02`, `CU-02`, `CU-04` | Dashboard 5 (Eventos extremos y anomalías) | Validación estadística de umbrales P95/P99 y algoritmo SPI. |
| **PI-5** (Susceptibilidad territorial) | `RF-08`, `RF-09`, `RF-12` | `RNF-02`, `RNF-14`, `RNF-17` | `HU-03`, `CU-03`, `CU-04` | Dashboard 4 (GIS), Dashboard 6 (Susceptibilidad) | Validación de CRS (`EPSG:4326`/`32717`) y renderizado MapLibre. |
| **PI-6** (Desempeño modelos ML) | `RF-12`, `RF-13`, `RF-17` | `RNF-05`, `RNF-15`, `RNF-17` | `CU-04` | Dashboard 7 (Machine Learning) | Auditoría de no-fuga de datos (*no data leakage*) y reproducibilidad MLflow. |
| *Transversal (Gobernanza y Seguridad)* | `RF-03`, `RF-16`, `RF-17` | `RNF-03` a `RNF-13` | `HU-04`, `CU-01`, `CU-06` | Dashboard 9 (Administración y calidad) | Pruebas de seguridad JWT/RBAC, backups PostGIS y auditoría WCAG 2.2. |
