# Fase 3.1 – Especificación de Requisitos Funcionales (ERS – Parte I)

## 1. Convenciones de Priorización (MoSCoW)
- **Must Have (M):** Obligatorio para la versión `v1.0.0`. Sin este requisito el sistema no cumple su propósito científico o técnico.
- **Should Have (S):** Alta prioridad para `v1.0.0`, pero cuenta con alternativas operativas temporales.
- **Could Have (C):** Deseable si el cronograma lo permite; candidato directo a `v1.1.0+`.

## 2. Catálogo de Requisitos Funcionales

| ID | Módulo | Nombre del Requisito | Descripción Técnica Verificable | Prioridad |
| :--- | :--- | :--- | :--- | :---: |
| **RF-01** | Datos / Ingesta | Importación multiformato trazable | El sistema debe permitir ingestar archivos CSV, Excel, GeoJSON, Shapefile, GeoPackage, GeoTIFF y NetCDF registrando automáticamente fecha UTC, fuente, versión y hash SHA-256. | Must |
| **RF-02** | Datos / Calidad | Validación estructural y de rangos físicos | El pipeline ETL debe rechazar o marcar registros con fechas inválidas, coordenadas fuera del bounding box de estudio o valores físicamente imposibles (ej. precipitación < 0 mm, humedad > 100%). | Must |
| **RF-03** | Datos / Ingesta | Actualización incremental idempotente | El sistema debe ejecutar actualizaciones de series sin duplicar registros existentes, conservando inmutable el archivo original en `data/raw/`. | Must |
| **RF-04** | Meteorología | Consulta filtrada de series climáticas | El usuario debe poder consultar temperatura (media, máx., mín.), precipitación, humedad relativa y viento filtrando por provincia (Tungurahua/Chimborazo), cantón, estación, fuente y rango de fechas. | Must |
| **RF-05** | Meteorología | Agregación temporal dinámica | El sistema debe calcular y servir agregaciones diarias, mensuales, estacionales y anuales, indicando explícitamente el porcentaje de completitud de cada ventana agregada. | Must |
| **RF-06** | Hidrología | Consulta de niveles y caudales | El sistema debe permitir visualizar series de nivel de río (m) y caudal (m³/s) por estación hidrológica y cuenca, destacando umbrales históricos máximos. | Must |
| **RF-07** | Hidrología | Análisis conjunto lluvia-caudal | El sistema debe permitir superponer series de precipitación acumulada con respuestas de caudal en una misma ventana temporal para analizar desfases hidrológicos. | Should |
| **RF-08** | GIS | Visualización de capas vectoriales y raster | El visor cartográfico debe renderizar límites provinciales/cantonales, estaciones, red hídrica, cuencas, DEM, pendiente, cobertura WorldCover y áreas de inundación con control de opacidad y leyenda. | Must |
| **RF-09** | GIS | Interpolación espacial con incertidumbre | El sistema debe generar superficies interpoladas de precipitación (IDW) acompañadas obligatoriamente de su error de validación cruzada (RMSE) y advertencia metodológica. | Should |
| **RF-10** | Analítica | Cálculo de indicadores climatológicos y SPI | El sistema debe calcular anomalías térmicas/pluviométricas, días lluviosos e Índice de Precipitación Estandarizado (SPI-1, SPI-3, SPI-6, SPI-12) en series que cumplan el mínimo estadístico. | Must |
| **RF-11** | Analítica | Detección de anomalías y extremos | El sistema debe identificar eventos extremos mediante umbrales percentilares (P95/P99) y modelos no supervisados (Isolation Forest), diferenciando dato atípico válido de error de sensor. | Must |
| **RF-12** | Machine Learning | Ejecución y consulta de predicciones | El sistema debe permitir ejecutar inferencias bajo demanda y consultar resultados versionados para predicción de precipitación (Modelo A) y susceptibilidad territorial (Modelos C y D). | Must |
| **RF-13** | Machine Learning | Auditoría de métricas e interpretabilidad | El módulo ML debe exponer versiones de modelos, variables de entrada, hiperparámetros, métricas (MAE, RMSE, R², F1, ROC-AUC, PR-AUC), matrices de confusión e importancia de variables. | Must |
| **RF-14** | Dashboard | Sincronización de filtros globales | Los 9 módulos del dashboard deben compartir filtros coherentes (provincia, cantón, estación, fechas, variable, fuente), bloqueando o advirtiendo cruces incompatibles de resolución espacial. | Must |
| **RF-15** | Reportes | Exportación multiformato reproducible | El usuario debe poder exportar tablas filtradas, gráficos e informes técnicos en CSV, XLSX y PDF incluyendo metadatos de consulta (fecha, filtros aplicados y fuentes). | Must |
| **RF-16** | Administración | Gestión de usuarios y control de acceso (RBAC) | El sistema debe gestionar roles diferenciados (`Administrador`, `Investigador/Analista`, `Consulta Pública`) con permisos granulares sobre ingesta, entrenamiento ML y lectura. | Must |
| **RF-17** | Auditoría | Bitácora inmutable de operaciones y ETL | El sistema debe registrar cada ejecución ETL, carga de datos, entrenamiento de modelo y cambio de permisos en tablas de auditoría consultables desde el Dashboard 9. | Must |
