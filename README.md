# DeltaX-ImpactModels

Central de motores y metodologias FIDA–FAO para DeltaX, iniciativa independiente (sin aval institucional implicito).

## Estado verificable
Cuatro revisiones oficiales fijadas como submodulos Git. Los motores originales no han sido modificados. EX-ACT: prueba de un componente nativo superada con archivos originales verificados por hash. Instalacion integral, resto de interfaces nativas y ejecucion territorial pendientes. No se han descargado datos ni ejecutado nuevos procesos satelitales. Catalogo y contrato en `impact-models/`.

- [Catalogo y consumidores](impact-models/catalog.json)
- [Integracion, licencias y ruta de ejecucion](impact-models/INTEGRATION.md)
- [Marco FIDA y controles](impact-models/ifad.py)
- [Adaptador EX-ACT ValueChain y prueba nativa](impact-models/exact_value_chain.py) ([evidencia](impact-models/exact-value-chain-smoke.json))
- [Pruebas locales](impact-models/test_ifad.py)

```sh
python3 -m unittest discover -s impact-models -v
# Solo cuando se autorice obtener codigo fuente de terceros y sus dependencias:
# git submodule update --init -- upstream/ex-act upstream/gleam-x upstream/cava-analytics upstream/cava-python
# git submodule status
```

El proyecto historico TerritorialImpact se preserva, sin cambios, en la rama `legacy-territorial-impact-20261219`; su version integrada sigue en DeltaX-SocialImpact. La interfaz historica y los workflows existentes no se han reemplazado en esta fase.
