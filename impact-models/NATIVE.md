# Native execution — 2026-12-20

The independent jobs in `.github/workflows/impact-native.yml` initialize the original pinned source, install the native dependencies, then isolate network access **before** model execution. Source and dependencies are not new satellite or climate observations. The CAVA job reads the existing, SHA-256-pinned SV-05 archive in CoffeeProbability (original MRV archive documented in `archive-sv05-pin.json`). It never invokes `get_climate_data` or a provider. CAVA's historical means are compared with independently computed reference means; the archive covers two regional cells, one complete year (2025) and one partial year (2026). No climate risk projection is produced from this short series.

EX-ACT: the original ValueChain component in Python 3.11; GLEAM-X: original full-pipeline and enteric test suites; CAVA Analytics: original chunk merge raster tests; CAVA Python: official bias-correction regression and real archive analysis. Test fixtures, including the GLEAM example inputs and EX-ACT synthetic scenario, are never attributed to a territory. No computed project carbon balance without a documented baseline/intervention, activity, factors and scope; no livestock result without herd/ration/manure evidence; no CAVA future change signal without projections.

Evidence artifacts are produced by four independent jobs. A job not finished or with a failed dependency remains pending: the presence of this workflow is not proof that it passed. Results should only be released to downstream consumers after review of artifact and source hash, and no raw records or credentials should be duplicated. Existing satellite engines remain intact.

For local preparatory check (does not require CAVA):
`python impact-models/cava_archive.py --archive /path/to/existing/archive --output /tmp/reference.json --reference-only`

## Verified run
All four jobs completed successfully in [run 50619135066](https://github.com/CarlosVargasM/DeltaX-ImpactModels/actions/runs/50619135066). See `native-execution-20261220.json` for artifact IDs, test counts, and exact limitations. The verified native CAVA result is published at `../results/cava-sv05.json`. No data acquisition was performed; source and packages were initialized, and model execution was network-isolated.
