-- Versioned registry; apply to the authorized shared SQL registry, not satellite storage.
CREATE TABLE IF NOT EXISTS forest_carbon_method_registry (
  method_id TEXT NOT NULL, version TEXT NOT NULL, pool TEXT NOT NULL,
  formula TEXT NOT NULL, reference TEXT NOT NULL, status TEXT NOT NULL,
  PRIMARY KEY(method_id, version)
);
CREATE TABLE IF NOT EXISTS forest_carbon_constant_registry (
  code TEXT NOT NULL, version TEXT NOT NULL, value REAL NOT NULL,
  unit TEXT NOT NULL, reference TEXT NOT NULL, PRIMARY KEY(code, version)
);
INSERT OR IGNORE INTO forest_carbon_constant_registry VALUES
 ('co2_molecular_mass','1',44,'g/mol','IPCC 2006 AFOLU, conversion C to CO2'),
 ('c_molecular_mass','1',12,'g/mol','IPCC 2006 AFOLU, conversion C to CO2'),
 ('hectare_m2','1',10000,'m2/ha','SI unit conversion'),
 ('kg_per_tonne','1',1000,'kg/t','SI unit conversion'),
 ('cm_per_m','1',100,'cm/m','SI unit conversion'),
 ('g_per_kg','1',1000,'g/kg','SI unit conversion');
INSERT OR IGNORE INTO forest_carbon_method_registry VALUES
 ('dry_biomass','1','living biomass / dead organic matter','C_t = dry_biomass_t * carbon_fraction','https://www.ipcc-nggip.iges.or.jp/public/2006gl/pdf/4_Volume4/V4_04_Ch4_Forest_Land.pdf','IPCC calculation primitive'),
 ('root_ratio','1','belowground','C_t = AGB_dry_t * root_to_shoot_ratio * carbon_fraction','https://www.ipcc-nggip.iges.or.jp/public/2006gl/pdf/4_Volume4/V4_14_An2_SumEqua.pdf','IPCC calculation primitive'),
 ('deadwood_volume','1','deadwood','C_t = volume_m3 * dry_density_t_m3 * carbon_fraction','https://www.fao.org/in-action/boosting-transparency-forest-data/news-and-events/news/detail/what-s-cooking-in-the-forest--five-recipes-for-a-more-transparent-climate-future/en','DeltaX dimensional implementation; decay-adjusted density required'),
 ('litter_layer','1','litter','C_t = area_ha * hectare_m2 * thickness_m * dry_density_t_m3 * carbon_fraction','https://www.fao.org/in-action/boosting-transparency-forest-data/news-and-events/news/detail/what-s-cooking-in-the-forest--five-recipes-for-a-more-transparent-climate-future/en','DeltaX dimensional implementation; dry bulk density required'),
 ('soil_layers','1','soil','C_t = sum(area_ha * hectare_m2 * thickness_m * bulk_density_t_m3 * organic_carbon_g_kg / g_per_kg * (1-coarse_fragment_volume_fraction))','https://www.ipcc-nggip.iges.or.jp/public/2019rf/pdf/4_Volume4/19R_V4_Ch02_Generic%20Methods.pdf','IPCC 2019 eq 2A.1.1, unit-converted'),
 ('stock_difference','1','comparable stocks','delta_C_t = current_C_t - previous_C_t','https://www.ipcc-nggip.iges.or.jp/public/2006gl/pdf/4_Volume4/V4_04_Ch4_Forest_Land.pdf','Stock change, not credit or full flux accounting');
