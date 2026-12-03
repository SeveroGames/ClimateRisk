# Fase 3.3 – Historias de Usuario y Casos de Uso

## 1. Historias de Usuario Prioritarias

### HU-01: Consulta de precipitación acumulada y detección de vacíos
- **Rol:** Analista Ambiental
- **Quiero:** Seleccionar una estación meteorológica en Tungurahua o Chimborazo y un rango de fechas para consultar su precipitación acumulada y serie temporal.
- **Para:** Identificar períodos secos o lluviosos respecto al promedio histórico sin sesgos por datos faltantes.
- **Criterios de Aceptación:**
  1. Permite filtrar estación por provincia y cantón.
  2. Permite definir fecha inicial y final validando que `fecha_inicio <= fecha_fin`.
  3. Muestra el total acumulado (mm) y el porcentaje de completitud de datos en el período.
  4. Renderiza una gráfica temporal interactiva en Apache ECharts diferenciando los días sin registro.
  5. Permite exportar la serie filtrada en formato CSV y XLSX.
- **Requisitos vinculados:** `RF-04`, `RF-05`, `RF-14`, `RF-15`, `RNF-01`.

### HU-02: Evaluación de respuesta hidrológica lluvia-caudal
- **Rol:** Hidrólogo / Investigador
- **Quiero:** Visualizar simultáneamente la precipitación media de una subcuenca (ej. río Ambato o río Chambo) y el caudal registrado en su estación de aforo.
- **Para:** Analizar el tiempo de concentración y la respuesta ante eventos de lluvia intensa.
- **Criterios de Aceptación:**
  1. Presenta gráfico de doble eje temporal sincronizado (precipitación en barras invertidas superiores, caudal en línea inferior).
  2. Calcula y muestra el coeficiente de correlación cruzada con distintos rezagos (*lags* diarios).
  3. Resalta automáticamente los registros que superan el percentil 95 histórico.
- **Requisitos vinculados:** `RF-06`, `RF-07`, `RF-10`, `RF-11`.

### HU-03: Exploración multicapa de susceptibilidad territorial
- **Rol:** Técnico de Gestión de Riesgos
- **Quiero:** Superponer en un mapa interactivo el mapa de susceptibilidad a deslizamientos o inundaciones junto con pendiente, red hídrica, estaciones e inventario histórico de eventos.
- **Para:** Priorizar zonas críticas a nivel cantonal y verificar la coherencia física del modelo.
- **Criterios de Aceptación:**
  1. Permite activar/desactivar capas y ajustar transparencia individual.
  2. Al hacer clic sobre una celda o polígono, muestra el nivel de susceptibilidad, variables dominantes y metadatos del modelo (versión, fecha, resolución y limitaciones).
  3. Advierte explícitamente si la capa corresponde a un modelo supervisado validado o a un índice multicriterio experimental.
- **Requisitos vinculados:** `RF-08`, `RF-12`, `RF-13`, `RNF-02`, `RNF-17`.

### HU-04: Auditoría de ingesta ETL y calidad de datos
- **Rol:** Administrador de Datos
- **Quiero:** Revisar el historial de ejecuciones ETL, archivos procesados, registros rechazados y métricas de completitud por fuente (INAMHI, NASA POWER, ERA5).
- **Para:** Garantizar la integridad científica del Data Warehouse antes de reentrenar modelos.
- **Criterios de Aceptación:**
  1. Muestra tabla paginada de ejecuciones con estado (`SUCCESS`, `WARNING`, `FAILED`), duración, hash SHA-256 y filas insertadas/rechazadas.
  2. Permite descargar el log detallado de errores de validación por ejecución.
  3. Solo accesible para usuarios autenticados con rol `Administrador` o `Investigador`.
- **Requisitos vinculados:** `RF-01`, `RF-02`, `RF-03`, `RF-16`, `RF-17`, `RNF-07`.

## 2. Casos de Uso del Sistema (Resumen Estructural)

| Código | Nombre del Caso de Uso | Actor Principal | Flujo Principal Resumido | Requisitos |
| :--- | :--- | :--- | :--- | :--- |
| **CU-01** | Ingestar y Validar Dataset | Administrador / ETL Scheduler | Descarga/carga archivo crudo → Calcula SHA-256 → Valida esquemas y rangos físicos → Inserta en PostGIS → Registra auditoría. | `RF-01`, `RF-02`, `RF-03`, `RF-17` |
| **CU-02** | Consultar Análisis Climático e Hidrológico | Analista Ambiental | Selecciona provincia/estación/fechas → Backend consulta PostGIS y calcula indicadores (SPI, anomalías) → Frontend renderiza ECharts. | `RF-04`, `RF-05`, `RF-06`, `RF-07`, `RF-10` |
| **CU-03** | Analizar Capas Geoespaciales | Técnico GIS | Selecciona capas vectoriales/raster → Backend entrega GeoJSON/tiles → MapLibre renderiza con leyenda e inspección por clic. | `RF-08`, `RF-09` |
| **CU-04** | Ejecutar Predicción y Evaluar Modelos | Investigador ML | Selecciona modelo y parámetros → Backend ejecuta inferencia versionada → Devuelve predicción, métricas y explicación de variables. | `RF-11`, `RF-12`, `RF-13` |
| **CU-05** | Generar y Exportar Reporte Técnico | Analista Ambiental | Configura período, provincia y variables → Backend compila datos y metadatos → Descarga CSV/XLSX/PDF. | `RF-14`, `RF-15` |
| **CU-06** | Autenticar y Gestionar Roles | Administrador | Inicia sesión con credenciales → Backend emite JWT con rol → Middleware autoriza acceso modular. | `RF-16`, `RNF-07` |
