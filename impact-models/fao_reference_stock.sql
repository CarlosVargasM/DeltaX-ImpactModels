-- Institutional reference densities. Not territorial observations; never use as MRV measurements.
CREATE TABLE IF NOT EXISTS forest_reference_sources (
 source_id TEXT PRIMARY KEY, institution TEXT NOT NULL, url TEXT NOT NULL,
 reference_period TEXT NOT NULL, source_scope TEXT NOT NULL
);
INSERT OR IGNORE INTO forest_reference_sources VALUES
 ('sv_inb_2018','MARN El Salvador','https://visorsima.ambiente.gob.sv/storage/ecosistema_documentos/1/WjvY6Ap5pMKIwQAX3lqEwPLvs2Gs4thhOBIbmVET.pdf','2017-2018','National forest inventory, strata'),
 ('pa_infc_2021','MiAMBIENTE Panama','https://transparencia-climatica.miambiente.gob.pa/wp-content/uploads/2022/10/Nivel-de-Referencia-Forestal-de-Panama.pdf','2013-2018','National forest and carbon inventory, table 14 p.61 and eq.7 p.54'),
 ('pe_inffs_2020','SERFOR Peru','https://repositorio.serfor.gob.pe/bitstream/SERFOR/906/1/SERFOR%202020%20INFFS%20Informe%20de%20Resultados%20del%20Panel%201.pdf','Panel 1, published 2020','National forest and wildlife inventory, ecozones'),
 ('do_fra_2020','Ministerio de Ambiente / FAO FRA','https://sinia.ambiente.gob.do/documentacion/descarga/recursosforestales-evaluacionrecursosforestales-2020/EvaluacionRecursosForestales_2020.pdf','Inventory 2018, FRA 2020','National forest mean, p.37; repeated historical figures are not annual observations'),
 ('ipcc_2019_roots','IPCC','https://www.ipcc-nggip.iges.or.jp/public/2019rf/pdf/4_Volume4/19R_V4_Ch04_Forest%20Land.pdf','2019 refinement, corrected edition','Table 4.4 p.4.18; North and South America tropical forests'),
 ('ipcc_2019_dom','IPCC','https://www.ipcc-nggip.iges.or.jp/public/2019rf/pdf/4_Volume4/19R_V4_Ch02_Generic%20Methods.pdf','2019 refinement','Table 2.2 pp.2.27–2.28; all vegetation types in forest ecological zone');
CREATE TABLE IF NOT EXISTS forest_reference_profiles (
 profile_id TEXT NOT NULL, version TEXT NOT NULL, country TEXT NOT NULL,
 stratum TEXT NOT NULL, source_id TEXT NOT NULL REFERENCES forest_reference_sources(source_id),
 locator TEXT NOT NULL, unit TEXT NOT NULL CHECK(unit IN ('tC/ha','tCO2/ha')),
 woody REAL, herbaceous REAL, roots REAL, deadwood REAL, litter REAL, soil REAL,
 soil_depth_cm REAL, source_total REAL, notes TEXT NOT NULL,
 PRIMARY KEY(profile_id,version)
);
-- Values below preserve the respective source units. Subtotals are not added twice.
INSERT OR IGNORE INTO forest_reference_profiles VALUES
 ('sv_shade_coffee','1','SV','Cafetal bajo sombra','sv_inb_2018','Table 105 pp.177–178','tCO2/ha',134.64,.77,27.85,18.79,8.18,418.38,20,608.56,'Published national means; soil is 0–20 cm; source total differs from sum of component means by 0.05 tCO2/ha.'),
 ('sv_broadleaf','1','SV','Bosque latifoliado','sv_inb_2018','Table 81 pp.163–164','tCO2/ha',200.03,.50,40.81,20.44,7.04,642.43,20,910.95,'National stratum mean; depth 0–20 cm.'),
 ('sv_conifer','1','SV','Bosque de coníferas','sv_inb_2018','Table 93 pp.170–171','tCO2/ha',189.97,.17,37.41,13.60,6.68,452,20,699.83,'National stratum mean; depth 0–20 cm.'),
 ('sv_mangrove','1','SV','Bosque salado / manglar','sv_inb_2018','Section 5.5.6; section 3.4.5.6.2','tCO2/ha',145.82,NULL,85.76,28.25,NULL,1513.86,100,1773.69,'Source reports no associated herbaceous or litter carbon (zero); treat as unassessed/not included, not a measured zero. Soil 0–100 cm.'),
 ('pa_mature','1','PA','Bosque maduro','pa_infc_2021','Table 14 p.61','tC/ha',160.55,NULL,NULL,18.49,2.41,NULL,NULL,202.35,'Source total includes MOM (deadwood+litter) again; exclude reported total. Roots and SOC not separately quantified in this table.'),
 ('pa_secondary','1','PA','Bosque secundario','pa_infc_2021','Table 14 p.61','tC/ha',94.17,NULL,NULL,12.74,2.44,NULL,NULL,124.53,'Same duplicate MOM; do not use published total.'),
 ('pa_fallow','1','PA','Rastrojo','pa_infc_2021','Table 14 p.61','tC/ha',28.72,NULL,NULL,11.99,1.60,NULL,NULL,55.90,'Same duplicate MOM; do not use published total.'),
 ('pa_mangrove','1','PA','Manglar','pa_infc_2021','Table 14 p.61','tC/ha',75.67,NULL,NULL,10.86,.02,NULL,NULL,97.43,'Same duplicate MOM; do not use published total.'),
 ('pa_broadleaf_plantation','1','PA','Plantación de latifoliadas','pa_infc_2021','Table 14 p.61','tC/ha',41.49,NULL,NULL,3.83,2.31,NULL,NULL,53.77,'Same duplicate MOM; do not use published total.'),
 ('pa_conifer_plantation','1','PA','Plantación de coníferas','pa_infc_2021','Table 14 p.61','tC/ha',162.61,NULL,NULL,6.13,0,NULL,NULL,174.87,'Same duplicate MOM; litter zero as published. Do not use published total.'),
 ('pa_pasture','1','PA','Pastos','pa_infc_2021','Table 14 p.61','tC/ha',12.72,NULL,NULL,1.45,.30,NULL,NULL,16.22,'Same duplicate MOM; do not use published total.'),
 ('pa_annual_crops','1','PA','Cultivos anuales','pa_infc_2021','Table 14 p.61','tC/ha',9.59,NULL,NULL,7.55,1.17,NULL,NULL,27.03,'Same duplicate MOM; do not use published total.'),
 ('pa_permanent_crops','1','PA','Cultivos permanentes','pa_infc_2021','Table 14 p.61','tC/ha',48.96,NULL,NULL,4.05,1,NULL,NULL,59.06,'Same duplicate MOM; do not use published total.'),
 ('pe_coast','1','PE','Costa','pe_inffs_2020','Ecozona Costa, pp.54–55','tC/ha',7.56,NULL,NULL,NULL,NULL,NULL,NULL,NULL,'Roots, litter, deadwood and soil not reported in the selected reference summary.'),
 ('pe_sierra','1','PE','Sierra','pe_inffs_2020','Ecozona Sierra, pp.64–65','tC/ha',18.74,NULL,NULL,NULL,.49,NULL,NULL,NULL,'Roots, soil and fallen wood not supplied in selected summary.'),
 ('pe_high_forest_accessible','1','PE','Selva alta accesible','pe_inffs_2020','Ecozona Selva Alta Accesible','tC/ha',68.33,NULL,NULL,4.52,1.35,NULL,NULL,NULL,'Deadwood only fallen woody material; not necessarily whole deadwood pool.'),
 ('pe_high_forest_remote','1','PE','Selva alta de difícil acceso','pe_inffs_2020','Ecozona Selva Alta de Difícil Acceso','tC/ha',78.23,NULL,NULL,4.55,1.45,NULL,NULL,NULL,'Deadwood only fallen woody material; not necessarily whole deadwood pool.'),
 ('pe_low_forest','1','PE','Selva baja','pe_inffs_2020','Ecozona Selva Baja, pp.92–93','tC/ha',138.84,NULL,NULL,7.33,1.50,NULL,NULL,NULL,'Deadwood only fallen woody material; not necessarily whole deadwood pool.'),
 ('pe_hydromorphic','1','PE','Hidromórfica','pe_inffs_2020','Ecozona Hidromórfica; comparison Fig.41','tC/ha',NULL,NULL,NULL,1.40,1.60,NULL,NULL,NULL,'AGB unresolved: chapter 88.63 vs comparative 85.63 tC/ha. Do not silently select. Deadwood only fallen material.'),
 ('do_national_forest','1','DO','Promedio nacional de bosque','do_fra_2020','p.37','tC/ha',41.30,NULL,11.20,4.0,.90,199.10,30,NULL,'Aboveground already aggregate; no separate herbaceous value. Repeated FRA figures are not annual measurements.');
CREATE TABLE IF NOT EXISTS forest_reference_root_factors (
 factor_id TEXT NOT NULL, version TEXT NOT NULL, ecological_zone TEXT NOT NULL,
 origin TEXT NOT NULL, agb_class TEXT NOT NULL CHECK(agb_class IN ('le125','gt125')),
 ratio REAL NOT NULL, uncertainty REAL NOT NULL, uncertainty_type TEXT NOT NULL,
 source_id TEXT NOT NULL REFERENCES forest_reference_sources(source_id),
 PRIMARY KEY(factor_id,version)
);
INSERT OR IGNORE INTO forest_reference_root_factors VALUES
 ('rainforest_natural_le125','1','tropical_rainforest','natural','le125',.221,.036,'SD','ipcc_2019_roots'),
 ('rainforest_natural_gt125','1','tropical_rainforest','natural','gt125',.221,.036,'SD','ipcc_2019_roots'),
 ('rainforest_planted_le125','1','tropical_rainforest','planted','le125',.170,.11,'SD','ipcc_2019_roots'),
 ('rainforest_planted_gt125','1','tropical_rainforest','planted','gt125',.170,.11,'SD','ipcc_2019_roots'),
 ('moist_natural_le125','1','tropical_moist','natural','le125',.2845,.061,'SD','ipcc_2019_roots'),
 ('moist_natural_gt125','1','tropical_moist','natural','gt125',.284,.061,'SD','ipcc_2019_roots'),
 ('dry_natural_le125','1','tropical_dry','natural','le125',.334,.040,'SD','ipcc_2019_roots'),
 ('dry_natural_gt125','1','tropical_dry','natural','gt125',.379,.040,'SD','ipcc_2019_roots'),
 ('mountain_natural_le125','1','tropical_mountain','natural','le125',.348,.90,'default_relative','ipcc_2019_roots'),
 ('mountain_natural_gt125','1','tropical_mountain','natural','gt125',.283,.16,'SD','ipcc_2019_roots'),
 ('mountain_planted_le125','1','tropical_mountain','planted','le125',.205,.90,'default_relative','ipcc_2019_roots');
CREATE TABLE IF NOT EXISTS forest_reference_dom_factors (
 zone TEXT NOT NULL, version TEXT NOT NULL, pool TEXT NOT NULL,
 mean_tc_ha REAL NOT NULL, min_tc_ha REAL, max_tc_ha REAL,
 source_id TEXT NOT NULL REFERENCES forest_reference_sources(source_id),
 PRIMARY KEY(zone,version,pool)
);
INSERT OR IGNORE INTO forest_reference_dom_factors VALUES
 ('tropical_rainforest','1','litter',4.8,2.1,16.4,'ipcc_2019_dom'),
 ('tropical_rainforest','1','deadwood',14.8,.6,218.9,'ipcc_2019_dom'),
 ('tropical_moist','1','litter',5.9,1.9,14.8,'ipcc_2019_dom'),
 ('tropical_moist','1','deadwood',8,1.2,21.2,'ipcc_2019_dom'),
 ('tropical_dry','1','litter',2.4,2.1,2.7,'ipcc_2019_dom'),
 ('tropical_dry','1','deadwood',9,1.3,17.3,'ipcc_2019_dom'),
 ('tropical_mountain','1','deadwood',3.3,NULL,NULL,'ipcc_2019_dom');
CREATE TABLE IF NOT EXISTS forest_reference_model_parameters (
 model_id TEXT NOT NULL, version TEXT NOT NULL, parameter TEXT NOT NULL, value REAL NOT NULL,
 source_id TEXT NOT NULL REFERENCES forest_reference_sources(source_id), PRIMARY KEY(model_id,version,parameter)
);
INSERT OR IGNORE INTO forest_reference_model_parameters VALUES
 ('cairns_panama','1','intercept',-1.0587,'pa_infc_2021'),
 ('cairns_panama','1','slope',.8836,'pa_infc_2021');
