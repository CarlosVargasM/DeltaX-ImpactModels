# DeltaX-ImpactModels

Central de motores y metodologias FIDA–FAO para DeltaX, iniciativa independiente (sin aval institucional implicito).

## Estado verificable
Cuatro revisiones oficiales fijadas como submodulos Git. Verificacion nativa en CI: los cuatro trabajos finalizaron correctamente. EX-ACT: componente ValueChain en Python 3.11; GLEAM-X: 556 aserciones del pipeline y emisiones entericas; CAVA Analytics: 9 aserciones de alineacion de raster; CAVA Python: prueba oficial y calculo real de dos celdas regionales archivadas de San Carlos Dos. No se ejecutaron nuevos procesos de adquisicion satelital ni climatica. No se ha completado aun una evaluacion territorial integral de emisiones o proyecciones. El catalogo y resultados estan en `impact-models/` y `results/`.

- [Evidencia de ejecucion nativa](impact-models/native-execution-20261220.json) · [GitHub Actions](https://github.com/CarlosVargasM/DeltaX-ImpactModels/actions/runs/50619135066)
- [Resultados CAVA Python, San Carlos Dos](results/cava-sv05.json)
- [Catalogo y consumidores](impact-models/catalog.json)
- [Integracion, licencias y ruta de ejecucion](impact-models/INTEGRATION.md)
- [Marco FIDA y controles](impact-models/ifad.py)
- [Adaptador EX-ACT ValueChain y prueba nativa](impact-models/exact_value_chain.py) ([evidencia](impact-models/exact-value-chain-smoke.json))
- [Pruebas locales](impact-models/test_ifad.py)

```sh
python3 -m unittest discover -s impact-models -v
# Para inicializar las revisiones originales fijadas:
# git submodule update --init -- upstream/ex-act upstream/gleam-x upstream/cava-analytics upstream/cava-python
# git submodule status
```

El proyecto historico TerritorialImpact se preserva, sin cambios, en la rama `legacy-territorial-impact-20261219`; su version integrada sigue en DeltaX-SocialImpact. La interfaz historica y los workflows existentes no se han reemplazado en esta fase.

## Carbono forestal — metodología FAO/IPCC

[Implementación independiente DeltaX, cinco reservorios](impact-models/FAO-FOREST-CARBON.md). Motor, registro SQL versionado y pruebas: biomasa aérea, raíces, madera muerta, hojarasca y carbono orgánico del suelo. La reconciliación aritmética de 280 registros anuales ESA de 28 territorios de MRV está documentada en [resultados de validación](results/fao-forest-carbon-archive-validation.json). No equivale a validación de campo u homologación FAO; la guía original se recuperó y se cotejaron recetas principales. Se ejecutó el [adaptador numérico SoilGrids](results/fao-soilgrids-reference-points.json) para 24 de 28 puntos, sin extrapolar al territorio; faltan datos compatibles para los reservorios restantes y el despliegue productivo. MRV y EarthEngine conservan su papel de proveedores satelitales.

### Ampliación de referencias y suelo
- [20 referencias institucionales, 4 países; 1.950 escenarios de raíces](results/fao-reference-validation.json) — no son mediciones territoriales ni captura.
- [Resultados de sensibilidad sobre 280 registros](results/fao-root-sensitivity.json).
- [Suelo por polígonos: 28 territorios](results/fao-soil-polygon-validation.json) — 18 completos, 10 parciales; fuente numérica única [EarthEngine PR #7](https://github.com/CarlosVargasM/DeltaX-EarthEngine/pull/7), sin extrapolación. No se combina el stock estático del suelo con mediciones anuales ESA.

### Estratos nacionales y huellas GEDI
- Cálculo reproducible a partir de [clasificaciones de referencia](results/fao-stratum-candidates.json) y [comparaciones de raíces con GEDI](results/fao-gedi-root-reference.json). Los registros originales permanecen en EarthEngine/MRV.
- Uso exclusivo de las superficies compatibles; no se asume café bajo sombra por actividad declarada ni se interpreta cobertura urbana como ausencia de árboles. No se publican capturas ni créditos.
