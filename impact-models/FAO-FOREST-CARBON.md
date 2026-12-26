# DeltaX forest-carbon accounting | FAO / IPCC

Date: 2026-12-26. This is an independent, noncommercial DeltaX research implementation. It is **not** a FAO software distribution, formal approval, forest inventory, credit verification or legal/cadastral assessment.

## Sources and verification boundary

- FAO, *Data that count: Practical recipes for transparent forest carbon estimation* (2026): [English DOI](https://doi.org/10.4060/ce2704en); [Spanish DOI](https://doi.org/10.4060/ce2704es). FAO's [official announcement](https://www.fao.org/in-action/boosting-transparency-forest-data/news-and-events/news/detail/fao-launches-practical-cookbook-to-strengthen-forest-carbon-estimation-and-climate-transparency/en) and [technical overview](https://www.fao.org/in-action/boosting-transparency-forest-data/news-and-events/news/detail/what-s-cooking-in-the-forest--five-recipes-for-a-more-transparent-climate-future/en) confirm the five pools and input classes. The DOI/full PDF could not be retrieved in the current session. Exact recipe-by-recipe equivalence is **not verified**, and no guide-specific default factors or tables are assumed.
- IPCC 2006 AFOLU [forest land, chapter 4](https://www.ipcc-nggip.iges.or.jp/public/2006gl/pdf/4_Volume4/V4_04_Ch4_Forest_Land.pdf), [equation summary](https://www.ipcc-nggip.iges.or.jp/public/2006gl/pdf/4_Volume4/V4_14_An2_SumEqua.pdf), and 2019 refinement [generic methods equation 2A.1.1](https://www.ipcc-nggip.iges.or.jp/public/2019rf/pdf/4_Volume4/19R_V4_Ch02_Generic%20Methods.pdf). These support generic calculations, including dry biomass conversion, roots ratios and soil carbon by depth. Deadwood and litter volume-density calculations are dimensional implementations, not claimed exact FAO recipes.

## Architecture

- **ImpactModels** owns accounting primitives, versioned formulas, unit conversion and calculation evidence.
- **MRV / EarthEngine** supply existing numerical satellite observations only; no satellite download, master rebuild, replacement or duplicate source archive here.
- **MRV canonical masters** identify spatial support. The archive adapter compares the geometry SHA-256 against the current canonical master. Monitoring scope is not asserted to be a legal property boundary.
- TreeIntelligence, NatureIntelligence, national forest inventory and field records may supply diameter, height, species, local allometry and dry biomass. SoilGrids may supply compatible depth-specific soil inputs from the shared numeric archive; source-specific adapters, selection criteria and real evidence for these additional pools remain pending. Do not fill gaps with invented values.
- DeltaX-AI, Chat and other consumers should read versioned results, not replicate the accounting code. Their live integrations have not been installed.
- Formula and constant registry is SQL. Apply the idempotent migration to the existing shared SQL registry with the optional `--shared-db` flag; it checks for the existing tables and won't create a second persistent database. It has been tested on a temporary registry, not applied to the production database. Standalone runs load the versioned SQL in memory. Publication of results into the deployed shared `deltax_results` table remains pending; the CLI emits a structured derived result.

## Inputs and output

Use `python impact-models/fao_forest_carbon.py --mrv-root /path/to/DeltaX-MRV --territory SV-05 --year 2024`. The MRV checkout is read only. Other territory/year combinations work when the archive contains records. The ESA CCI v7 source is annual **woody aboveground biomass**; it does not cover the other pools and does not independently verify whole forest inventory. The adapter uses complete coverage for a whole-territory calculation; it does not extrapolate partial coverage. A later adapter can calculate a distinct covered support, with its own geometry and coverage metadata.

For inventory- or field-based estimates use `--input /path/to/record.json`. Required record fields:

- `territory_id`, `geometry_sha256`, `period` (ISO chronological identifier), `area_ha`, `scope`, and `pools`. Use a common spatial and temporal support; the caller selects compatible data and avoids double counting.
- Each supplied pool has `method`, `source_reference`, `geometry_sha256`, `period`; biomass-based methods require `carbon_fraction` in [0,1] and `factor_reference`. Use authoritative, ecosystem-specific factors; no universal root ratio, litter or wood density is assumed.
- `aboveground`: `dry_biomass` with `dry_biomass_t`. Use upstream selected allometry or dry biomass; no unverified allometric equation implemented here.
- `belowground`: `root_ratio` with `root_to_shoot_ratio` from compatible evidence and available aboveground biomass, or `dry_biomass`.
- `deadwood`: `deadwood_volume` with `volume_m3` and decay-adjusted `dry_density_t_m3` for the support, or `dry_biomass`. Upstream must account for standing, fallen and other dead components without duplication.
- `litter`: `litter_layer` with `thickness_m` and **dry** `dry_density_t_m3` for the support, or `dry_biomass`.
- `soil`: `soil_layers`; each layer has `top_cm`, `bottom_cm`, `bulk_density_t_m3`, `organic_carbon_g_kg`, and `coarse_fragment_volume_fraction`. Use fine-earth bulk density consistent with the coarse fragment correction. Depth starts at the surface with no overlapping layers. Do not mix incompatible soil supports or count fine roots/dead matter twice.
- Optional `carbon_sd_t` and `uncertainty_reference` retain uncertainty supplied by the source or a documented propagation calculation. No uncertainty is invented; summed standard deviations are an upper bound under unknown correlation, not a confidence interval and not an allowance for unquantified biases.
- Any absent pool is unavailable, not zero. The partial subtotal and full total are separately labeled; full total stays null until all five calculations are available. Completeness means computational coverage of the five supplied pools, not scientific validation of inputs.

The output contains source references, intermediate inputs, method version, carbon in tonnes, carbon converted to CO₂ equivalent mass, uncertainty information and spatial/temporal support. Stock is not a removal, net emissions balance or credit. `stock_difference` compares compatible time periods and returns signed changes only for pools with comparable method, source and scope, not a net atmospheric flow; temporal covariance and change uncertainty are not estimated.

## Executed evidence

- Unit test command: `python -m unittest discover -s impact-models -v`. Thirteen added tests covering all pools with labeled synthetic fixtures, signed changes, unknown/zero, units, incompatible spatial/temporal scope, depth, invalid input, uncertainty and existing SQL migration.
- Real archived data: `python impact-models/verify_fao_forest_carbon.py --mrv-root /path/to/DeltaX-MRV --out results/fao-forest-carbon-archive-validation.json`.
- Verified current GitHub MRV blob IDs: ESA archive `8d95585a126c456fbe5d7693982928f34f53bfe9`; master geometries `d5f54a40840635e0ce3b93c4bbcf324dacd4fe65`. The report records byte-level SHA-256 and each territorial geometry hash.
- 28 monitoring territories × 10 annual entries (2015–2024): 280 arithmetic reconciliations, zero mismatches at 0.002 t rounding tolerance, zero geometry mismatches. This is reconciliation against the existing ESA calculation, not independent field validation. No source numerical dataset committed to ImpactModels, only derived evidence.
- San Carlos Dos (SV-05), 488.6801 ha monitoring geometry, 2024 woody AGB equivalent to 5,994.7167 t CO₂ stored; change in this pool versus 2023: +510.0084 t CO₂-equivalent stock. Neither is a complete ecosystem estimate nor verified capture or credits.

## Remaining verification

Retrieve and review the full guide, map each recipe to actual supported equations, secure compatible root, deadwood, litter and soil numerical sources, validate the full five pools against independent records, deploy into the shared SQL result registry and wire the consumers. Preserve institutional sources and licenses; do not describe partial integration as finalized.
