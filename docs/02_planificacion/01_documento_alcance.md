# Fase 2.1 – Documento de Alcance del Proyecto (Project Scope Statement)

## 1. Propósito del Documento
Definir con precisión los límites funcionales, geográficos, temporales y técnicos de la primera versión operativa (**ClimateRisk v1.0**), diferenciando lo que forma parte del producto mínimo viable científico-tecnológico frente a las expansiones planificadas para versiones posteriores (**v2.0+**).

## 2. Alcance Incluido (In-Scope – Versión 1.0)
1. **Cobertura Geográfica:**
   - Provincias de **Tungurahua** (9 cantones) y **Chimborazo** (10 cantones), más un *buffer* perimetral de **15 km** para evitar efectos de borde en interpolaciones y delimitación de cuencas.
   - Cuencas hidrográficas con instrumentación verificada (subcuencas tributarias del río Pastaza: Ambato, Cutuchi, Patate, Chambo; y cabeceras hacia el Pacífico: Chanchán, Chimbo).
2. **Cobertura Temporal:**
   - Ventana objetivo: **2000-01-01 a 2025-12-31**, condicionada a la completitud real verificada en la Fase 4 y Fase 6.
3. **Fuentes de Datos e Ingeniería (ETL + DW):**
   - Ingesta trazable con control de hashes SHA-256 desde: **INAMHI** (estaciones meteorológicas e hidrológicas), **NASA POWER** (API REST), **Copernicus ERA5** (CDS API), **Copernicus DEM** (30 m), **ESA WorldCover** (10 m) e inventarios oficiales de eventos históricos (SNGRE / SNGR / INAMHI).
   - Almacenamiento en **PostgreSQL + PostGIS** bajo modelo dimensional estrella/copo de nieve.
4. **Analítica, GIS y Machine Learning:**
   - Indicadores climatológicos (acumulados, anomalías térmicas/pluviométricas, días lluviosos, SPI) e hidrológicos (evolución de niveles/caudales, correlación lluvia-caudal).
   - Procesamiento morfométrico del relieve (elevación, pendiente, orientación, curvatura, acumulación de flujo) e interpolación espacial con reporte explícito de incertidumbre.
   - Cuatro líneas de modelado independiente: (A) Predicción de precipitación, (B) Detección de anomalías climáticas, (C) Susceptibilidad a deslizamientos y (D) Susceptibilidad a inundaciones (sujeto a suficiencia de inventarios históricos; caso contrario, índice multicriterio documentado).
5. **Plataforma Web (Software):**
   - API REST documentada en **FastAPI** con autenticación JWT y control de roles.
   - Aplicación web en **React + TypeScript** con **Apache ECharts** y **MapLibre GL** estructurada en los 9 módulos de dashboard definidos.
   - Pruebas automatizadas, contenedorización con **Docker**, despliegue en la nube y documentación técnica/científica completa.

## 3. Exclusiones Explícitas (Out-of-Scope – Diferido a v2.0+)
- Cobertura de las 22 provincias restantes del Ecuador continental o región insular.
- Ingesta en tiempo real con latencia sub-horaria mediante estaciones IoT propias o radares meteorológicos.
- Modelos de circulación atmosférica acoplados (WRF) o simulación hidráulica hidrodinámica 2D (HEC-RAS).
- Aplicación móvil nativa para iOS/Android.
- Imputación sintética de series históricas con vacíos superiores al umbral de calidad definido en la Fase 6.

## 4. Criterios Globales de Aceptación del Proyecto
- **Trazabilidad 100%:** Todo registro en la base de datos y todo resultado de modelo ML debe poder rastrearse hasta su archivo crudo original, versión de script ETL y ejecución registrada.
- **Rigor Experimental:** Ningún modelo de series temporales puede evaluarse con partición aleatoria (*random split*); debe aplicarse división cronológica estricta. Ningún modelo espacial puede reportar métricas sin validación cruzada espacial (*Spatial CV*) cuando exista autocorrelación geográfica.
- **Reproducibilidad:** Cualquier investigador puede levantar el entorno completo mediante Docker Compose y reproducir los resultados documentados.
