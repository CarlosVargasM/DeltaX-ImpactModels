# DeltaX forest-carbon accounting | FAO / IPCC

Date: 2026-12-26. This is an independent, noncommercial DeltaX research implementation. It is **not** a FAO software distribution, formal approval, forest inventory, credit verification or legal/cadastral assessment.

## Sources and verification boundary

- Cuchietti, A., Cóndor-Golec, R. y García-Pérez Gamarra, J. (2026). *Datos que cuentan: recetas prácticas para la estimación transparente del carbono forestal*. Roma, FAO. [Spanish DOI](https://doi.org/10.4060/ce2704es), [English DOI](https://doi.org/10.4060/ce2704en), [official PDF](https://openknowledge.fao.org/server/api/core/bitstreams/35c940d2-2b1a-41f6-a77f-07e16bfaabd2/content). Full Spanish PDF retrieved and main section 3, pp. 9–21, checked against the actual displayed equations. 45 bibliographic pages (46 physical PDF pages); SHA-256 `c93a717ddcd2f1d3ae8777c7c291d75fabdb0f98d0c66b12598fa57ebc1899f8`. License [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The core recipes selected below are adapted; not all annex alternatives have been implemented.
- La presente adaptación no es obra de la Organización de las Naciones Unidas para la Alimentación y la Agricultura (FAO). La FAO no se hace responsable del contenido ni de la exactitud de la adaptación. La edición original en español será el texto autorizado.
- IPCC 2006 AFOLU [forest land, chapter 4](https://www.ipcc-nggip.iges.or.jp/public/2006gl/pdf/4_Volume4/V4_04_Ch4_Forest_Land.pdf), [equation summary](https://www.ipcc-nggip.iges.or.jp/public/2006gl/pdf/4_Volume4/V4_14_An2_SumEqua.pdf), and 2019 refinement [generic methods equation 2A.1.1](https://www.ipcc-nggip.iges.or.jp/public/2019rf/pdf/4_Volume4/19R_V4_Ch02_Generic%20Methods.pdf). These support generic calculations, including dry biomass conversion, roots ratios and soil carbon by depth. The generic volume-density methods are retained; the separately named FAO main-section recipes and explicit unit corrections are described below.

## Architecture

- **ImpactModels** owns accounting primitives, versioned formulas, unit conversion and calculation evidence.
- **MRV / EarthEngine** supply existing numerical satellite observations only; no satellite download, master rebuild, replacement or duplicate source archive here.
- **MRV canonical masters** identify spatial support. The archive adapter compares the geometry SHA-256 against the current canonical master. Monitoring scope is not asserted to be a legal property boundary.
- TreeIntelligence, NatureIntelligence, national forest inventory and field records may supply diameter, height, species, local allometry and dry biomass. SoilGrids depth-specific point inputs are read from the canonical EarthEngine numeric archive by a separate adapter. Source-specific whole-territory estimates and empirical evidence for the other pools remain pending. Do not fill gaps with invented values.
- DeltaX-AI, Chat and other consumers should read versioned results, not replicate the accounting code. Their live integrations have not been installed.
- Formula and constant registry is SQL. Apply the idempotent migration to the existing shared SQL registry with the optional `--shared-db` flag; it checks for the existing tables and won't create a second persistent database. It has been tested on a temporary registry, not applied to the production database. Standalone runs load the versioned SQL in memory. Publication of results into the deployed shared `deltax_results` table remains pending; the CLI emits a structured derived result.

## Inputs and output

Use `python impact-models/fao_forest_carbon.py --mrv-root /path/to/DeltaX-MRV --territory SV-05 --year 2024`. The MRV checkout is read only. Other territory/year combinations work when the archive contains records. The ESA CCI v7 source is annual **woody aboveground biomass**; it does not cover the other pools and does not independently verify whole forest inventory. The adapter uses complete coverage for a whole-territory calculation; it does not extrapolate partial coverage. A later adapter can calculate a distinct covered support, with its own geometry and coverage metadata.

For inventory- or field-based estimates use `--input /path/to/record.json`. Required record fields:

- `territory_id`, `geometry_sha256`, `period` (ISO chronological identifier), `area_ha`, `scope`, and `pools`. Use a common spatial and temporal support; the caller selects compatible data and avoids double counting.
- Each supplied pool has `method`, `source_reference`, `geometry_sha256`, `period`; biomass-based methods require `carbon_fraction` in [0,1] and `factor_reference`. Use authoritative, ecosystem-specific factors; no universal root ratio, litter or wood density is assumed.
- `aboveground`: `dry_biomass` with `dry_biomass_t`. Use upstream dry biomass, or the explicit selected allometry via the inventory method below.
- `belowground`: `root_ratio` with `root_to_shoot_ratio` from compatible evidence and available aboveground biomass, or `dry_biomass`.
- `deadwood`: `deadwood_volume` with `volume_m3` and decay-adjusted `dry_density_t_m3` for the support, or `dry_biomass`. Upstream must account for standing, fallen and other dead components without duplication.
- `litter`: `litter_layer` with `thickness_m` and **dry** `dry_density_t_m3` for the support, or `dry_biomass`.
- `soil`: `soil_layers`; each layer has `top_cm`, `bottom_cm`, `bulk_density_t_m3`, `organic_carbon_g_kg`, and `coarse_fragment_volume_fraction`. Use fine-earth bulk density consistent with the coarse fragment correction. Depth starts at the surface with no overlapping layers. Do not mix incompatible soil supports or count fine roots/dead matter twice.
- Optional `carbon_sd_t` and `uncertainty_reference` retain uncertainty supplied by the source or a documented propagation calculation. No uncertainty is invented; summed standard deviations are an upper bound under unknown correlation, not a confidence interval and not an allowance for unquantified biases.
- Any absent pool is unavailable, not zero. The partial subtotal and full total are separately labeled; full total stays null until all five calculations are available. Completeness means computational coverage of the five supplied pools, not scientific validation of inputs.

The output contains source references, intermediate inputs, method version, carbon in tonnes, carbon converted to CO₂ equivalent mass, uncertainty information and spatial/temporal support. Stock is not a removal, net emissions balance or credit. `stock_difference` compares compatible time periods and returns signed changes only for pools with comparable method, source and scope, not a net atmospheric flow; temporal covariance and change uncertainty are not estimated.

## Main-recipe crosswalk and dimensional checks

| Guide section | Implementation | Required support |
|---|---|---|
| 3.1 pp. 9–11 | `fao_aboveground_inventory`: Chave (tree), Conti (shrub), Goodman (palm), Schnitzer (liana), Xayalath (bamboo), or supplied local dry biomass, then factor of expansion | Individual measurements with selection provenance; user chooses compatible allometry, local preferred |
| 3.2 pp. 11–12 | `root_ratio` | Aboveground dry biomass of same analysis unit; locally appropriate or published biome/biomass-class ratio with reference |
| 3.3 pp. 12–18 | `fao_deadwood_components`: standing dead, dead roots, coarse line intercept, count/QMD fine-medium intercept, stump | Non-overlapping components, unit-specific sampling and decay factors |
| 3.4 pp. 18–19 | `fao_litter_sample` or `litter_layer` | Sample area, depth, wet-basis moisture, wet density and expansion, or already dry density |
| 3.5 p. 20 | `fao_soil_organic_matter` / `soil_layers` / point-only SoilGrids adapter | Depth, measured/estimated density, OM or directly measured/modelled SOC, optional or required fragments depending on method |
| 3.6 p. 21 | `calculate`, `stock_difference` | Compatible spatial and temporal support; partial vs complete results |

**Dimensional audit:** The guide p. 19 prints 0.001 in the litter equation while stating density in g/cm³ and volume in m³; 1 g/cm³ = 1 t/m³, so no additional 0.001 is applied here. If density is supplied in kg/m³ it must first be converted to t/m³. For the palm coefficient, the fourth power in the guide matches [Goodman et al., original Table 3](https://eprints.whiterose.ac.uk/77906/7/Amazon%20Palm%20Biomass_Goodman_with_coversheet.pdf#page=29); its stem-height domain starts at 1 m. The standing-dead reduction table uses lower-inclusive boundaries, and finer stems outside the table require separately supplied local biomass. All allometries need documented applicability to the species, structure and domain; there is no universal assumption for root ratios, deadwood densities, or litter carbon fraction. The soil organic-matter method applies 1.724 only to OM; directly supplied SOC must not be divided by that factor. Where fragment correction is absent, the estimate is explicitly marked uncorrected and can overestimate stocks. Neither a point estimate nor mixed temporal support enters a territorial total.

Field inputs: use `method=fao_aboveground_inventory` with `individuals` and per-row `allometry`, `allometry_selection_reference`, `expansion_to_ha`, and the corresponding documented units. For deadwood, use `method=fao_deadwood_components` with one entry each for standing, dead_roots, fallen_coarse, fallen_fine_medium and stumps; every entry supplies a source and either dry biomass density or its measurement fields. A zero requires evidence, not an omitted component. For litter, provide sample_area_m2, thickness_m, wet_bulk_density_t_m3, wet_basis_moisture_fraction, expansion_to_ha and explicit carbon_fraction/factor_reference. For soil OM supply continuous layers with organic_matter_g_kg, bulk_density_t_m3 (optional when Post–Kwon is justified), and optional coarse_fragment_volume_fraction. These contracts are exercised in `test_fao_forest_recipes.py` using test fixtures only.

## SoilGrids shared data adapter (executed)

`python impact-models/fao_soilgrids.py --earthengine-root /path/to/DeltaX-EarthEngine --depth-cm 30 --out results/fao-soilgrids-reference-points.json`

Source: EarthEngine `data/soilgrids/territories.json`, shared archive Git blob `e66aa96d243ceb6696d198ce2ea57112a197ed56`, SHA-256 `4ff6c69a42f18b1f224b9a6f0532ab4167d1c51eb8c26683731792e0904c880c`; ISRIC SoilGrids 2.0, DOI [10.5194/soil-7-217-2021](https://doi.org/10.5194/soil-7-217-2021), CC BY 4.0. Retrieved upstream 2026-12-25. Existing data units decoded by EarthEngine, not divided twice. Supports exact source layer boundaries and optional decoded coarse fragment correction. It produces derived point results only; no second source download or persistence. [Evidence](../results/fao-soilgrids-reference-points.json): 24/28 reference points at 0–30 cm; four absent (SV-06, SV-07, SV-22, PA-BIOMUSEO-01); zero corrected/totals because cfvo is absent. Source prediction quantiles cannot be combined into a joint stock interval without valid dependence information. For SV-05, 131.424 tC/ha or 481.888 t CO2/ha is a **point model density** before coarse fragment correction, not a territorial average, time-series observation or a flux; do not multiply by the 488.6801 ha area or add to the 2024 ESA result. The shared source will need coverage across canonical geometry and additional cfvo or an appropriate direct stock product before validating polygon-wide soil stocks.

## Executed evidence

- Unit test command: `python -m unittest discover -s impact-models -v`. Twenty-seven added tests covering all pools, selected field recipes and SoilGrids with labeled synthetic fixtures, signed changes, unknown/zero, units, incompatible spatial/temporal scope, depth, invalid input, uncertainty and existing SQL migration.
- Real archived data: `python impact-models/verify_fao_forest_carbon.py --mrv-root /path/to/DeltaX-MRV --out results/fao-forest-carbon-archive-validation.json`.
- Verified current GitHub MRV blob IDs: ESA archive `8d95585a126c456fbe5d7693982928f34f53bfe9`; master geometries `d5f54a40840635e0ce3b93c4bbcf324dacd4fe65`. The report records byte-level SHA-256 and each territorial geometry hash.
- 28 monitoring territories × 10 annual entries (2015–2024): 280 arithmetic reconciliations, zero mismatches at 0.002 t rounding tolerance, zero geometry mismatches. This is reconciliation against the existing ESA calculation, not independent field validation. No source numerical dataset committed to ImpactModels, only derived evidence.
- San Carlos Dos (SV-05), 488.6801 ha monitoring geometry, 2024 woody AGB equivalent to 5,994.7167 t CO₂ stored; change in this pool versus 2023: +510.0084 t CO₂-equivalent stock. Neither is a complete ecosystem estimate nor verified capture or credits.

## Remaining verification

Obtain representative biomass-class and biome inputs for roots, independently measured deadwood and litter, polygon-wide or representative soil stock data including coarse fragments, and validate full five-pool estimates against independent records. Implement additional annex alternatives as needed. Deploy into the shared SQL result registry and wire the consumers. Preserve institutional sources and licenses; do not describe partial integration as finalized.

## Institutional inventory references and root sensitivity (executed)

The independent reference registry `fao_reference_stock.sql` has 20 strata in four
countries, 11 IPCC 2019 Americas root factors and seven dead-organic-matter
reference factors. `fao_reference_stock.py` evaluates component densities on a
caller-specified hypothetical area, separately from the operational accounting.
The idempotent migration reuses the authorized existing SQL registry via
`--shared-db`; no second persistent DB. No country mean is used as a territorial
measurement or as an unexplained default.

| Source | Scope and caveat |
|---|---|
| [El Salvador MARN INB 2017–2018](https://visorsima.ambiente.gob.sv/storage/ecosistema_documentos/1/WjvY6Ap5pMKIwQAX3lqEwPLvs2Gs4thhOBIbmVET.pdf) | Four strata including shade coffee. Table 105 component sum 608.61 vs reported 608.56 t CO2/ha; soil to 20 cm, not 30. |
| [Panama INFC](https://transparencia-climatica.miambiente.gob.pa/wp-content/uploads/2022/10/Nivel-de-Referencia-Forestal-de-Panama.pdf) | Nine strata; Table 14 p.61 apparent overlap of MOM subtotal and its wood/litter components. Retain source total only for traceability; never add MOM twice. Eq.7 p.54 Cairns root model. |
| [Peru SERFOR INFFS](https://repositorio.serfor.gob.pe/bitstream/SERFOR/906/1/SERFOR%202020%20INFFS%20Informe%20de%20Resultados%20del%20Panel%201.pdf) | Six ecozones; fallen wood is not the entire deadwood pool. Hidromorphic AGB discrepancy in chapter vs figure 41 left unset. |
| [Dominican Republic FRA 2020](https://sinia.ambiente.gob.do/documentacion/descarga/recursosforestales-evaluacionrecursosforestales-2020/EvaluacionRecursosForestales_2020.pdf) | National forest mean; 2018 inventory and 30 cm SOC. Repeated reported values are not a historical annual series. |
| [IPCC 2019 Ch.4](https://www.ipcc-nggip.iges.or.jp/public/2019rf/pdf/4_Volume4/19R_V4_Ch04_Forest%20Land.pdf), [Ch.2](https://www.ipcc-nggip.iges.or.jp/public/2019rf/pdf/4_Volume4/19R_V4_Ch02_Generic%20Methods.pdf) | Ecological/biomass-class-specific root factors (table 4.4) and DOM (table 2.2). No automatic forest type assignment. |

```sh
python impact-models/fao_reference_stock.py --all-profiles
python impact-models/fao_reference_stock.py --profile sv_shade_coffee --area-ha 1
python impact-models/fao_reference_stock.py --esa-archive /path/to/verified/esa.json --validation results/fao-forest-carbon-archive-validation.json
```

[Validation summary](../results/fao-reference-validation.json) and [root
sensitivity calculations](../results/fao-root-sensitivity.json): 280 reconciled
ESA annual records, 1,670 IPCC root scenarios and 280 Cairns variants; no selected
model. The input ESA archive stays in MRV. A nonlinear root equation evaluated
on a territory-mean AGB is only a homogeneous-unit approximation, not a sum of
cell-level roots. Neither forest stratum nor coverage of that stratum is verified
for SV-05, so the calculations cannot supply operational roots.

## Shared direct SoilGrids polygon stock (executed)

EarthEngine [PR #7](https://github.com/CarlosVargasM/DeltaX-EarthEngine/pull/7)
acquired direct ISRIC OCS 0–30 cm (`ocs_0-30cm_mean`, raw tC/ha) from the
[product](https://maps.isric.org/generated/soilgrids/ocs.html) with an independent
pH soil mask and area intersection over the canonical MRV geometry. The provider
archive is versioned at commit `ed1c36edd24c2e2d6ef2177a3d21716f38020997`
(path `data/soilgrids/ocs-territories.json`, blob
`093b2752fd697f9bd7b4d05dc5ba6f1493597b3c`, SHA-256
`780f8b10549200db4ad63398c4bc2889bb7c79ffaf7fc4f69f8d0b9e8e4b36df`).
GitHub [run 52005687457](https://github.com/CarlosVargasM/DeltaX-EarthEngine/actions/runs/52005687457)
passed five provider tests and acquisition; the downloaded artifact 17933803039
ZIP hash was verified against GitHub. No stored raster or duplicate archive.
ISRIC source DOI 10.5194/soil-7-217-2021, CC BY 4.0.

```sh
python impact-models/fao_soil_polygon.py --earthengine-root /path/to/DeltaX-EarthEngine --spatial-validation results/fao-forest-carbon-archive-validation.json --out results/fao-soil-polygon-validation.json
```

[Actual conversion results](../results/fao-soil-polygon-validation.json):
28/28 geometries (25 SV and three PA), 18 complete modeled coverage, 10 partial, zero
unavailable. Adapter validates master/territorial geometry digest, area accounting,
coverage, direct-stock product identity, depth, density and stock arithmetic. The
direct product already accounts for coarse fragments; no second correction or
extrapolation of unobserved cells. For SV-05, coverage 484.479324 of 488.680054 ha
(99.140393%); modeled covered SOC 27,612.830468 tC = 101,247.045051 t CO2 stock.
Whole-territory stock remains null. SoilGrids is a static 250 m prediction with no
joint uncertainty estimate here, not a dated measurement or capture; cannot add
to the annual ESA 2024 figure or convert to credits. The original point archive
remains separately labeled; it is not a substitute for the direct polygon stock.
Peru and Dominican Republic references are not territorial runs: current MRV
archive/master includes only these 28 SV/PA territories.

Updated test count: 54 local tests (including 12 institutional reference tests
and eight polygon adapter tests). Provider and consumer updates are in separate
draft PRs; deployed shared SQL and five-pool annual verification are still pending.

## National map strata and GEDI sample comparisons

EarthEngine PR #7 uses the same canonical MRV stable geometry and reads the
existing MRV MARN feature query implementation and SQL parameter registry.
The national maps are from the [MARN ecosystems service](https://geoserver.ambiente.gob.sv/server/rest/services/Clasificacion_por_ecosistemas_y_tipos_de_cobertura/FeatureServer/156)
(undated map and scale not established) and the [MiAMBIENTE 2021 open land-use
dataset](https://sinia.gob.pa/datos-abiertos-y-geoservicios/) (scale 1:25,000).
Distinct class areas are intersected in EPSG:6933, same-class overlaps dissolved,
different-class overlaps excluded as ambiguous. The provider stores only numerical
areas, provenance and hashes, no new satellite observations, raw vector archive or
images. See [provider run](https://github.com/CarlosVargasM/DeltaX-EarthEngine/actions/runs/52009414594).
On the 28 current master territories all had mapped land-cover support. MARN
labels for San Carlos Dos disagree markedly with the declared coffee/cacao activity;
only 0.0172 ha of mapped generic coffee, 309.587 ha annual crop, 113.241 ha mapped
sugarcane. This is an undated reference discrepancy, not a current farming census,
not proof of land-use change, and not grounds for replacing authorized geometry.
Map classes for BioMuseo are urban; this does not exclude individual trees.

The SQL `fao_stratum_candidates.sql` defines explicit candidate crosswalks to
the four-country reference register. In particular generic coffee is not assigned
shade coffee; the mapped reference scenario does not assign gallery forest to
broadleaf unless an explicit documented equivalence is added. The adapter
`fao_stratum_candidates.py` reconciles area partitions and geometry hashes,
then computes conditional reference densities on matched areas only and leaves
unknown support unestimated. 19 territories have conditional deadwood/litter
reference scenarios and 17 have conditional roots via the national inventory.
The source map and national inventory periods are distinct: these are reference
scenarios, not territorial measurements or annual results.

```sh
python impact-models/fao_stratum_candidates.py --archive /path/to/DeltaX-EarthEngine/data/forest-reference/territories.json --spatial-validation results/fao-forest-carbon-archive-validation.json --out results/fao-stratum-candidates.json
python impact-models/fao_gedi_root_reference.py --gedi /path/to/DeltaX-MRV/data/gedi-biomass/territories.json --spatial-validation results/fao-forest-carbon-archive-validation.json --strata results/fao-stratum-candidates.json --out results/fao-gedi-root-reference.json
```

GEDI L4A v2.1 existing MRV numerical archive, Git blob
`058496d2320253cc541ac86253000c5319aee455` and SHA-256
`267d5795dda423a63b05ba69a77cc143a26d7a5240d2fc727a81750dcfcfb1bc`:
816 shots, 23 territories with shots (99 in SV-05), no new acquisitions. Each
shot uses its own AGBD and the appropriate biomass-class factor under conditional
root-model scenarios, preserving date and source error information in aggregated
sample statistics. Fully covered mapped ecological zones can narrow
the candidate menu; forest origin and local applicability remain unresolved.
The samples are not area-weighted or annual estimates and no extrapolation,
territorial roots total, capture or credit is generated. Cairns is a separate model
reference for Panama, not an automatically selected forest model.

The direct FAO GEZ 2010 catalog returned HTTP 502; no bypass. The public
[WRI carbon-budget source](https://github.com/wri/carbon-budget/blob/master/constants_and_names.py)
provides a processed **FAO FRA 2000** vector (2018 processing), explicitly an older
ecological reference, not the 2010 dataset. The first provider run identified field
GEZ_TERM; correction in [retry 52009984282](https://github.com/CarlosVargasM/DeltaX-EarthEngine/actions/runs/52009984282)
reused all 28 national land-cover partitions unchanged and retrieved GEZ separately.
The verified ZIP artifact 17935921790 hash is
`905dc0dcf1eb970f39cb0971f7082e85a6df62283558d8e9fe5526307c165106`.
The provider's numeric archive blob is `dbe3db99dffa65baf374708e6be80dda2ad80a49`,
SHA-256 `c0b715915d237cc484af7657734fe93c01934c8994013964643d9d87f96db5b5`.
Each of the 28 areas has classified ecological-zone support. SV-05 is split
between 315.342379 ha dry and 173.337675 ha moist deciduous ecological zones;
these are broad potential ecological regions, not current actual forest areas.
Using the zone menus, 1,152 conditional root-density cases on the 816 GEDI
footprints were evaluated. No automatic selection, no satellite acquisition and
no field-verified root stock. 68 local tests passed; the production deployment
and direct FAO 2010 source remain unverified.

Final shared provider archive commit:
`6399634fdfbe3d79fd8d92a9bc42c36e76320593` (EarthEngine draft PR #7).
