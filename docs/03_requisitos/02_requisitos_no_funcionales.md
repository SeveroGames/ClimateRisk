# Fase 3.2 – Especificación de Requisitos No Funcionales (ERS – Parte II)

Todos los requisitos no funcionales están vinculados a estándares internacionales y poseen métricas objetivas verificables en la **Fase 15 (Pruebas y QA)**.

## 1. Calidad del Producto Software (ISO/IEC 25010)

| ID | Característica ISO 25010 | Subcaracterística | Métrica Verificable | Umbral Objetivo |
| :--- | :--- | :--- | :--- | :--- |
| **RNF-01** | Eficiencia de desempeño | Comportamiento temporal | Tiempo de respuesta (percentil 95) de endpoints REST de consulta tabulada y series temporales (< 50.000 registros). | `< 800 ms` |
| **RNF-02** | Eficiencia de desempeño | Comportamiento temporal | Tiempo de carga inicial del Dashboard (First Contentful Paint) y renderizado de capas vectoriales GeoJSON en MapLibre. | `< 2.5 s` |
| **RNF-03** | Fiabilidad | Disponibilidad y tolerancia a fallos | Disponibilidad operativa del servicio web en producción y recuperación automática de contenedores ante fallos no críticos. | `>= 99.0%` |
| **RNF-04** | Fiabilidad | Recuperabilidad | Capacidad de restauración completa de la base de datos PostgreSQL + PostGIS desde copias de seguridad automatizadas (RPO / RTO). | `RPO <= 24 h`, `RTO <= 1 h` |
| **RNF-05** | Mantenibilidad | Modularidad y capacidad de prueba | Cobertura mínima de pruebas unitarias e integración en servicios críticos del backend (ETL, analítica, API). | `>= 75%` |
| **RNF-06** | Portabilidad | Instalabilidad | Despliegue reproducible del stack completo (PostgreSQL/PostGIS, FastAPI, React) mediante un único comando `docker compose up`. | `100% automatizado` |

## 2. Seguridad de la Información (ISO/IEC 27001)

| ID | Control / Dominio | Especificación de Seguridad | Mecanismo de Verificación |
| :--- | :--- | :--- | :--- |
| **RNF-07** | Control de acceso (A.5 / A.8) | Autenticación stateless mediante tokens **JWT** con expiración corta (`<= 30 min`), refresh tokens rotativos y hash de contraseñas con **Argon2id** o **bcrypt** (factor >= 12). | Pruebas de penetración de API y revisión de código. |
| **RNF-08** | Criptografía en tránsito | Todas las comunicaciones cliente-servidor en producción deben operar exclusivamente sobre **HTTPS (TLS 1.2+)** con cabeceras HSTS activas. | Escaneo SSL/TLS y verificación de cabeceras HTTP. |
| **RNF-09** | Prevención de inyecciones | Uso estricto de consultas parametrizadas (SQLAlchemy / Pydantic) y sanitización de entradas espaciales (WKT/GeoJSON) para mitigar SQL Injection y XSS. | Análisis estático (Bandit) y pruebas OWASP ZAP. |
| **RNF-10** | Gestión de secretos | Prohibición absoluta de credenciales en el código fuente o historial Git; inyección exclusiva vía variables de entorno (`.env` excluido en `.gitignore`). | Escaneo automatizado de secretos en CI/CD. |

## 3. Accesibilidad Web (WCAG 2.2 Nivel AA)

| ID | Principio WCAG 2.2 | Especificación de Accesibilidad | Mecanismo de Verificación |
| :--- | :--- | :--- | :--- |
| **RNF-11** | Perceptible (Contraste) | Relación de contraste mínima de **4.5:1** para texto normal y **3:1** para texto grande y elementos gráficos esenciales tanto en tema claro como en tema oscuro. | Auditoría automatizada Lighthouse / axe-core (`score >= 90`). |
| **RNF-12** | Operable (Teclado) | Navegación completa por teclado (`Tab`, `Enter`, `Esc`) en menús laterales, filtros globales, selectores de fecha y tablas paginadas sin trampas de foco. | Pruebas E2E con Playwright y navegación manual. |
| **RNF-13** | Comprensible (Etiquetas) | Todos los controles de formulario, gráficos ECharts y leyendas de mapas deben incluir atributos `aria-label`, títulos descriptivos y alternativas textuales. | Inspección DOM y validación axe-core. |

## 4. Gestión Científica de Datos (Principios FAIR)

| ID | Principio FAIR | Especificación Técnica en ClimateRisk | Evidencia Verificable |
| :--- | :--- | :--- | :--- |
| **RNF-14** | **F**indable (Localizable) | Cada dataset, estación, capa GIS y modelo ML posee un identificador único persistente (`UUID` / código institucional) y metadatos estructurados indexados. | Esquema de Data Warehouse y catálogo JSON. |
| **RNF-15** | **A**ccessible (Accesible) | Los datos procesados y metadatos son recuperables mediante protocolos estándar abiertos (**HTTP/REST** con JSON/CSV/GeoJSON) bajo políticas de acceso explícitas. | Documentación OpenAPI (`/docs`) operativa. |
| **RNF-16** | **I**nteroperable | Uso de vocabularios estandarizados: fechas en **ISO 8601 (UTC)**, unidades del **Sistema Internacional (SI)**, coordenadas en **EPSG:4326 / EPSG:32717** y formatos abiertos OGC. | Validadores Pydantic y diccionario de variables. |
| **RNF-17** | **R**eusable (Reutilizable) | Todo registro y predicción conserva procedencia completa (*provenance*): institución origen, URL, licencia, hash SHA-256 del archivo crudo y versión del pipeline ETL. | Tablas `dim_source` y `etl_execution`. |
