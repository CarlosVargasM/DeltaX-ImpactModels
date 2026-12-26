# Área de influencia territorial DeltaX — alcance operativo
Referencia conceptual: infografía Ciencia Ambiental, Área de influencia componente por componente, 30-11-2026, compartida por el usuario. Sus umbrales y cifras mineras ilustrativas no son parámetros agrícolas.

## Alcance
todas las cooperativas del maestro de DeltaX-MRV y territorios reales de El Salvador, República Dominicana y Perú (países documentados en la rama AFCIA/WFP existente). No pilotos de 1, 10 ni otra superficie; no truncar polígonos. Resolver territorios mediante identificadores y versiones del registro existente; nunca solicitar coordenadas al usuario como flujo normal. No inventar límites ni convertir centroides en predios. Las pruebas unitarias usan geometrías sintéticas exclusivamente para verificar software, no para producir resultados de campo.

## Integración con motores existentes
- EarthEngine, Satellite, GeoVerify: geometrías, cobertura, relieve, fechas, resolución y procedencia.
- Water: cuencas, D8 y redes aguas abajo/arriba, pozos, recarga y acuíferos con evidencia hidrogeológica; no inferir flujo subterráneo solo del DEM.
- Soil: erosión, humedad, pendientes, degradación.
- Climate, Forecast, EarlyWarning: viento, sequía, lluvia, calor e incendios; ruido y dispersión requieren fuente y modelo calibrado cuando aplicables.
- Biodiversity: hábitats, conectividad y polinizadores.
- FoodSecurity, AgroEconomy, MarketAccess: comunidades, rutas, mercados, producción y acceso.
- MRV: cobertura y biomasa circundante; no atribuir créditos de terceros ni modificar el área elegible.
- Risk, Insurance, WFP: consumo de resultados y alertas con incertidumbre explícita.

## Contrato inicial
El módulo territorial_influence.py integra GeoJSON WGS84 obtenido de los servicios existentes. Cada registro incluye territory_id, boundary_version, country, period, boundary_source, footprint y layers. Cada capa disponible exige component, direction (incoming/outgoing), status=available, aid, aii, source, source_date, method, aid_criterion, aii_criterion y confidence (high/medium/low). La AII incluye la AID. Una capa no aplicable requiere razón y fuente. Omitir capas sin evidencia: se informan como faltantes, nunca como cero. La unión por dirección evita duplicación espacial y reporta hectáreas geodésicas. Una unión parcial no equivale al resultado integral definitivo.

## Pendientes para puesta en producción
1. Conectar al catálogo territorial y a los proveedores reales existentes; utilizar las geometrías disponibles del maestro central con su procedencia y limitaciones y registrar cobertura por país. No cargar datos privados al repositorio público.
2. Implementar/validar criterios físicos por componente, según cultivo, territorio y fuentes; procesar predios completos y su entorno sin radio uniforme. Resolver límites de descarga por teselas, no por recorte de superficie.
3. Integrar interfaz existente DeltaX (mapas por componente, mapa consolidado, filtros, fechas, confianza, comparación MRV/EarthEngine y exportación GeoJSON). Conservar análisis socioeconómico original y estilo DeltaX.
4. Validar registros reales, cobertura, topología, reproducibilidad y rendimiento; documentar discrepancias, no imputar superficies ni resultados.
5. Publicar solo con pruebas y revisión. Este cambio inicia el núcleo de integración, no ejecuta los modelos físicos ni acredita despliegue.

## Pruebas del núcleo
`pip install -r requirements-influence.txt`
`python -m unittest discover -s tests -p 'test_territorial_influence.py'`
