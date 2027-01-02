# Integration contract | FIDA–FAO

Date: 2026-12-19. Independent DeltaX implementation. Source commit, license and runtime are pinned in catalog.json. Submodules reference **original** upstream repositories, not rewrites or copies of their interfaces. Native CI run 50619135066 verified EX-ACT ValueChain in Python 3.11, GLEAM-X (556 assertions), CAVA Analytics (9 assertions), and CAVA Python using two archived SV-05 reference cells. Full territorial EX-ACT, GLEAM-X and CAVA Analytics runs remain pending. Do not claim FAO/IFAD endorsement.

## Architecture
- DeltaX-ImpactModels owns source version/metadata, adapters, exact native runtime and evidence validation. Consumers use versioned results; they do not recreate official engines.
- MRV and EarthEngine remain the exclusive sources for satellite observations. Read canonical geometry and coordinates by territory ID; do not copy the masters or publish credentials. No satellite acquisition is initiated here.
- CAVA historical and projected climate data are independent FAO climate products. Retrieve available numerical climate products within the authorized project scope and applicable source terms; reuse existing compatible archives before requesting missing data. It is not a real-time meteorological forecast. Use archived compatible inputs and document observation vs projection, scenario, time range and units.
- EX-ACT measures agrifood intervention GHG balance (including scenarios), not individual travel footprint. GLEAM measures livestock supply-chain emissions. Neither is a carbon credit certification or observed CO2 stock. Avoid double counting GLEAM livestock flows inside EX-ACT.
- SECAP/PESAC is risk screening and evidence assessment, not an executable model; a qualified human assesses applicability, risks and mitigation. IFAD RMF metadata/framework is reporting guidance, not official portfolio reporting by DeltaX.

## Model acceptance
1. Check exact commit, native dependencies and separate license/data terms. For AGPL preserve notices and provide the corresponding source if required for network use. Apache software notices retained; don't assume input data are Apache-licensed. Apply the actual upstream license obligations to the noncommercial implementation.
2. For a new native source revision, initialize the four gitlinks, verify pinned hashes and run official upstream tests in independent native environments; do not call external data APIs. EX-ACT: Python 3.11 pure math tests then Django API/reference fixtures. GLEAM: R 4.4+ and testthat. CAVAanalytics: R and Java; cavapy: Python 3.11 and upstream tests with egress disabled, suppress startup announcements.
3. Build adapters against actual documented signatures and test representative official examples. Native calculation results must retain input evidence hash, engine commit, run ID, units, period, territory ID, scope, uncertainty and scenario assumptions.
4. Connect actual observations or verified local records, mark unavailable when evidence is missing. Do not substitute a country average for missing project inputs. Public source data may be displayed at their available resolution with provenance; protect personal and genuinely confidential records.
5. Only then publish a read-only, versioned result manifest and integrate applicable consumers. CAVA Python results are published and read-only consumer code is integrated in Chat, ClimateIntelligence and CoffeeProbability; Chat CI passed. Other consumer mappings remain proposals until verified. No per-app duplicate engine.

## GHG reporting
For an IFAD RMF 2.2.13-aligned display, report a documented 20-year project scenario comparison in tCO2e and the equivalent in MtCO2e. Confirm the same system boundary, GWP basis and time horizon. Retain signed differences (negative means increase, not avoided emissions). Never multiply one yearly result by 20 without an accepted scenario. Do not mix MRV stocks with avoided flows. The validation utility is DeltaX reporting logic, not an official FIDA calculation engine and not itself EX-ACT or GLEAM.

## Evidence and scope
Source indicators 2.2.1 supported beneficiaries; 2.2.2 water-related farmland; 2.2.3 training; 2.2.4 rural finance access; 2.2.7 supported members; 2.2.10 climate-resilient land; 2.2.12 adoption; 2.2.13 GHG. Definitions and survey requirements are in RMF metadata and COI guidelines; no implementation implies data exist. SECAP standards in the evidence checklist are summarized from the official source.

## EX-ACT ValueChain adapter
After initializing the pinned EX-ACT source, run `python3 impact-models/exact_value_chain.py --self-test`. `--input` opens a local JSON object matching the documented native fields; no defaults are inferred for quantities or factors. Compare the native unit and evidence before reporting GHG. The source blob hashes are checked before import. This is a single component, not the complete EX-ACT project assessment.

## Project purpose
Noncommercial technological research, territorial, climate, environmental, agricultural and financial analysis, pilots and demonstrations. This is not cadastral or legal ownership certification. Use canonical territorial geometries with their provenance and limitations; do not impose legal boundary validation as a general analytical prerequisite.

## Forest carbon (FAO/IPCC)

See [method and input contract](FAO-FOREST-CARBON.md). ImpactModels owns independently implemented carbon accounting; MRV/EarthEngine remain satellite observation providers. Read existing archives by current master ID and geometry digest. SoilGrids, inventory and species providers must supply numerical inputs with compatible area, date, units and provenance. No complete five-pool result or downstream production integration may be claimed until those inputs are supplied and verified.

The SoilGrids adapter is executed against EarthEngine’s existing point archive; those point-only results have a distinct schema and cannot enter territorial five-pool sums. For complete soil accounting use representative polygon-scale sampling and correction where applicable. Selected field recipes now accept measurement records; obtain actual field evidence before operational use.

The newer institutional reference module and polygon adapter have actual archive
execution evidence. The four national inventory sources support conditional
reference scenarios without guessing missing field input. EarthEngine PR #7 owns
the single direct OCS source archive, read by ImpactModels' `fao_soil_polygon.py`.
It yields 18 complete modeled soil supports and ten partial supports across the
28 SV/PA master territories; not annual observations. No source download in
ImpactModels, no change to MRV, no automatic five-pool total or downstream
production deployment. See [FAO guide crosswalk](FAO-FOREST-CARBON.md).

National map overlap and GEDI sample comparisons use only numerical provider
archives. The versioned candidate crosswalk retains uncertain classes, operates
separately from operational accounting and does not assume a territory's declared
crop activity describes every polygon. The GEDI adapter reads MRV's actual archived
shots and applies conditional density calculations, never extrapolates those
shots and never downloads new satellite data. Soil and inventory references
still cannot be summed with annual ESA values.
