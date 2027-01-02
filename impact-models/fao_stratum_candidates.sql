-- Explicit candidate crosswalk of institutional land-cover labels to inventory
-- strata. Same general vegetation class is a reference comparison, not ground truth.
CREATE TABLE IF NOT EXISTS forest_reference_stratum_crosswalk (
 source_id TEXT NOT NULL, normalized_label TEXT NOT NULL, version TEXT NOT NULL,
 profile_id TEXT NOT NULL, rationale TEXT NOT NULL, PRIMARY KEY(source_id,normalized_label,version)
);
INSERT OR IGNORE INTO forest_reference_stratum_crosswalk VALUES
 ('marn','bosque latifoliado secundario','1','sv_broadleaf','Broadleaf inventory class; mapped secondary subclass, no dated equivalence verified'),
 ('marn','bosque latifoliado perennifolio maduro','1','sv_broadleaf','Broadleaf inventory class; mapped evergreen mature subclass'),
 ('marn','bosque latifoliado caducifolio/semicaducifolio maduro','1','sv_broadleaf','Broadleaf inventory class; mapped deciduous subclass'),
 ('marn','bosque latifoliado','1','sv_broadleaf','General broadleaf label'),
 ('marn','bosque de coniferas','1','sv_conifer','Conifer class'),
 ('marn','bosque salado','1','sv_mangrove','Mangrove label'),
 ('marn','manglar','1','sv_mangrove','Mangrove label'),
 ('marn','cafetal bajo sombra','1','sv_shade_coffee','Explicit shade only; no generic coffee inference'),
 ('panama_2021','bosque latifoliado mixto maduro','1','pa_mature','Map 2021 mature broadleaf versus INFC mature'),
 ('panama_2021','bosque maduro','1','pa_mature','Map 2021 mature versus INFC mature'),
 ('panama_2021','bosque latifoliado mixto secundario','1','pa_secondary','Map 2021 secondary broadleaf versus INFC secondary'),
 ('panama_2021','bosque secundario','1','pa_secondary','Map 2021 secondary versus INFC secondary'),
 ('panama_2021','bosque de mangle','1','pa_mangrove','Map 2021 mangrove versus INFC mangrove'),
 ('panama_2021','manglar','1','pa_mangrove','Map 2021 mangrove versus INFC mangrove'),
 ('panama_2021','bosque plantado de coniferas','1','pa_conifer_plantation','Map 2021 plantation class'),
 ('panama_2021','bosque plantado de latifoliadas','1','pa_broadleaf_plantation','Map 2021 plantation class'),
 ('panama_2021','rastrojo','1','pa_fallow','Explicit rastrojo only; combined shrub/rastrojo unresolved'),
 ('panama_2021','pasto','1','pa_pasture','Map 2021 pasture class'),
 ('panama_2021','pastos','1','pa_pasture','Map 2021 pasture class'),
 ('panama_2021','otro cultivo permanente','1','pa_permanent_crops','Map 2021 other perennial crop to broad inventory class'),
 ('panama_2021','otro cultivo anual','1','pa_annual_crops','Map 2021 other annual crop to broad inventory class'),
 ('panama_2021','cultivos permanentes','1','pa_permanent_crops','Generic perennial crop class'),
 ('panama_2021','cultivos anuales','1','pa_annual_crops','Generic annual crop class');
-- Do not conflate coffee/cafetal with coffee under shade, gallery forest with
-- inventory broadleaf without equivalence, or a combined class with one stratum.
CREATE TABLE IF NOT EXISTS forest_reference_ecozone_crosswalk (
 label TEXT PRIMARY KEY, zone TEXT NOT NULL
);
INSERT OR IGNORE INTO forest_reference_ecozone_crosswalk VALUES
 ('tar','tropical_rainforest'),('tropical rain forest','tropical_rainforest'),('tropical rainforest','tropical_rainforest'),
 ('tawa','tropical_moist'),('tropical moist deciduous forest','tropical_moist'),
 ('tawb','tropical_dry'),('tropical dry forest','tropical_dry'),
 ('tm','tropical_mountain'),('tropical mountain system','tropical_mountain'),('tropical mountain systems','tropical_mountain');
