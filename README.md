# 🏔️ ClimateRisk Sierra Centro – Plataforma de Ingeniería de Datos, Análisis Geoespacial y Predicción de Riesgos Climáticos

Sistema integral de monitoreo hidrometeorológico, análisis geomorfométrico y predicción temprana de amenazas climáticas (deslizamientos e inundaciones) para las provincias andinas de **Tungurahua y Chimborazo (Ecuador)**.

---

## 🎯 Alcance y Arquitectura del Sistema

El proyecto abarca **14 fases de desarrollo** desde la auditoría e ingesta de datos crudos hasta una plataforma web analítica en tiempo real:

1. **Ingesta y Auditoría de Datos (Fases 1–4):** Consolidación de series históricas y espaciales provenientes de **NASA POWER**, **INAMHI**, **IIGE**, **ERA5-Land** y **Copernicus DEM 30m**.
2. **Data Warehouse Espacial PostGIS (Fases 5–7):** Modelado relacional y geoespacial en **PostgreSQL + PostGIS (`EPSG:4326` / UTM 17S)** con malla territorial de $0.025^\circ$ (~2.5 km) y 15 estaciones hidrometeorológicas.
3. **Índices Climáticos y Morfometría (Fases 8–10):** Cálculo de extremos pluviométricos (**RX1day**, **RX5day**, rachas secas **CDD**), índice estandarizado de precipitación (**SPI-3**), pruebas de tendencia (**Mann-Kendall** y **Pendiente de Sen**), elevación DEM, pendiente media (radio 500 m) e Índice de Posición Topográfica (**TPI**).
4. **Modelado Predictivo Machine Learning (Fases 11–12):** Entrenamiento y evaluación de clasificadores de susceptibilidad y riesgo con métricas de desempeño, matriz de confusión y simulador interactivo de escenarios.
5. **API RESTful Backend (Fase 13):** Servicio de alto rendimiento construido con **FastAPI** y **SQLAlchemy / GeoAlchemy2**, exponiendo endpoints GeoJSON, series temporales, métricas ML y generación de reportes.
6. **Dashboard Web Ejecutivo en Tiempo Real (Fase 14):** Interfaz full-width en **React + Vite**, **Leaflet** y **Recharts** con diseño oscuro carbón (`#151519`) y acento coral (`#ff5a43`), barra lateral de navegación, buscador rápido y motor de telemetría **EN VIVO**.

---

## 📊 Módulos Analíticos del Frontend (Fase 14)

La plataforma web integra **9 dashboards especializados** alimentados por telemetría continua:

| # | Módulo | Descripción Funcional |
| :--- | :--- | :--- |
| **01** | **Overview (Centro de Comando)** | 6 KPIs ejecutivos en vivo, mapa general PostGIS con radar activo y evolución térmica/pluviométrica provincial. |
| **02** | **Clima Diario** | Series deslizantes de precipitación vs. temperaturas ($T_{\max}, T_{\text{media}}, T_{\min}$), comparación entre estaciones y tendencias Mann-Kendall / Sen. |
| **03** | **Hidrología** | Hidrogramas lluvia–caudal ($\text{m}^3/\text{s}$) y nivel de río ($\text{m}$) con umbral de crecida, distribución por cuencas (Pastaza–Chambo) y picos extremos. |
| **04** | **Geoespacial** | Visor multicapa interactivo (Estaciones, Precipitación IDW, DEM 30m, Pendiente, Red Hidrográfica, Cobertura e Inundación) y perfil morfométrico. |
| **05** | **Extremos** | Conteo de sequías y excesos severos ($\text{SPI-3}$), evolución histórica de RX1day/RX5day/CDD e intervalos de confianza al 95%. |
| **06** | **Susceptibilidad** | Lámina cartográfica dual de alta precisión: **Panel a (1:50,000)** susceptibilidad a deslizamientos y **Panel b (1:10,000)** amenaza combinada inundación + movimientos en masa. |
| **07** | **Machine Learning** | Métricas de validación del modelo, matriz de confusión, alertas tempranas y simulador interactivo de escenarios hidrometeorológicos. |
| **08** | **Reportes** | Generación, descarga y trazabilidad histórica de boletines técnicos en formato PDF/CSV. |
| **09** | **Admin y QA** | Auditoría de calidad de datos, gobernanza del Data Warehouse, estado de conexión PostGIS y salud de los modelos ML. |

---

## 🛠️ Stack Tecnológico

* **Base de Datos:** PostgreSQL 16 + PostGIS (`EPSG:4326`)
* **Backend & ETL:** Python 3.12, FastAPI, Uvicorn, Pandas, NumPy, GeoPandas, Rasterio, Scikit-Learn, SQLAlchemy
* **Frontend:** React 18, Vite, Leaflet, Recharts, Lucide Icons, CSS Grid/Flexbox Full-Width

---

## 🚀 Ejecución Local

### 1. Backend (FastAPI)

cd backend
..\venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --port 8000

### 2. Frontend (React + Vite)

cd frontend
npm install
npm run dev