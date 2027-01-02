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
-- Selected recipes checked against FAO 2026, Spanish edition, pp. 10–21.
INSERT OR IGNORE INTO forest_carbon_constant_registry VALUES
 ('fao_living_cf','1',0.47,'fraction','FAO 2026 p.11'),
 ('fao_om_to_soc','1',1.724,'ratio','FAO 2026 p.20'),
 ('fao_organic_density','1',0.244,'t/m3','FAO 2026 p.20 Post and Kwon'),
 ('fao_mineral_density','1',1.64,'t/m3','FAO 2026 p.20 Post and Kwon'),
 ('chave_a','1',0.0673,'coefficient','FAO 2026 p.10 Chave 2014'),
 ('chave_b','1',0.976,'exponent','FAO 2026 p.10 Chave 2014'),
 ('shrub_a','1',-0.37,'coefficient','FAO 2026 p.10 Conti 2019'),
 ('shrub_b','1',1.903,'coefficient','FAO 2026 p.10 Conti 2019'),
 ('shrub_c','1',0.652,'coefficient','FAO 2026 p.10 Conti 2019'),
 ('shrub_d','1',1.403,'kg','FAO 2026 p.10 Conti 2019'),
 ('palm_a','1',0.55512,'coefficient','FAO 2026 p.10 Goodman 2013 table 3'),
 ('liana_a','1',-1.484,'coefficient','FAO 2026 p.10 Schnitzer 2006'),
 ('liana_b','1',2.657,'coefficient','FAO 2026 p.10 Schnitzer 2006'),
 ('bamboo_a','1',0.1794,'coefficient','FAO 2026 p.11 Xayalath 2019'),
 ('bamboo_b','1',2.2214,'exponent','FAO 2026 p.11 Xayalath 2019'),
 ('fao_deadwood_cf_intermediate','1',0.32,'fraction','FAO 2026 pp.16–18'),
 ('fao_deadwood_cf_advanced','1',0.17,'fraction','FAO 2026 p.16');
INSERT OR IGNORE INTO forest_carbon_method_registry VALUES
 ('fao_aboveground_inventory','1','aboveground','sum(individual allometry kg * expansion_to_ha / kg_per_tonne) * area_ha * CF','https://doi.org/10.4060/ce2704es#page=19','FAO 2026 pp.10–11; selected life-form equations, explicit model selection'),
 ('fao_deadwood_components','1','deadwood','sum(component dry biomass t/ha * applicable CF) * area_ha','https://doi.org/10.4060/ce2704es#page=22','FAO 2026 pp.13–18; separate components and field factors'),
 ('fao_litter_sample','1','litter','sample area m2 * depth m * wet density t/m3 * (1-wet-basis moisture) * FE * CF * area_ha','https://doi.org/10.4060/ce2704es#page=28','FAO 2026 p.19 dimensional correction; no extra 0.001 with t/m3'),
 ('fao_soil_organic_matter','1','soil','sum(MO_g_kg / 1.724 * density_t_m3 * depth_cm * 0.1) * area_ha','https://doi.org/10.4060/ce2704es#page=29','FAO 2026 p.20; uncorrected for coarse fragments, explicitly flagged'),
 ('soilgrids_reference_point','1','soil','sum(SOC_g_kg * bdod_kg_dm3 * depth_cm * 0.1 * optional fragment correction)','https://docs.isric.org/globaldata/soilgrids/','Point prediction only, never expand to territory');
