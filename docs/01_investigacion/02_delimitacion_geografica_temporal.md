@'
# Fase 1.2 – Delimitación Geográfica y Temporal Preliminar

## 1. Delimitación Geográfica
El área de estudio comprende el territorio político-administrativo de dos provincias de la Sierra Centro del Ecuador:

1. **Provincia de Tungurahua (9 cantones):** Ambato, Baños de Agua Santa, Cevallos, Mocha, Patate, Quero, San Pedro de Pelileo, Santiago de Píllaro y Tisaleo.
2. **Provincia de Chimborazo (10 cantones):** Riobamba, Alausí, Colta, Cumandá, Chambo, Chunchi, Guamote, Guano, Pallatanga y Penipe.

### Enfoque Hidrológico y Topográfico
- **Sistemas hidrográficos principales:** Subcuencas de los ríos Ambato, Cutuchi, Patate y Chambo (tributarios de la cuenca alta del río Pastaza hacia la vertiente amazónica), así como cabeceras de drenaje hacia la vertiente del Pacífico (ej. subcuenca del río Chanchán en Alausí/Chunchi y río Chimbo/Pallatanga).
- **Criterio de inclusión espacial:** Se incluirán estaciones meteorológicas e hidrológicas ubicadas dentro de los límites provinciales y en un área de amortiguamiento (*buffer*) de **15 km** alrededor de sus fronteras, con el fin de evitar efectos de borde en las interpolaciones espaciales (IDW/Kriging) y el análisis de cuencas transfronterizas.

## 2. Delimitación Temporal
- **Ventana objetivo:** `2000-01-01` hasta `2025-12-31` (último año calendario completo previo al inicio del proyecto).
- **Regla de flexibilidad científica:** La ventana temporal definitiva por variable y estación se ajustará en la **Fase 4 (Catálogo de datasets)** y **Fase 6 (EDA)** tras auditar la completitud real de las series del INAMHI frente a los productos continuos de NASA POWER y Copernicus ERA5. No se forzarán imputaciones sobre vacíos prolongados sin respaldo físico o estadístico.
'@ | Set-Content -Path "docs\01_investigacion\02_delimitacion_geografica_temporal.md" -Encoding utf8