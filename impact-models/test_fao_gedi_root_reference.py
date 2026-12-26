import json,unittest
from fao_gedi_root_reference import evaluate
class TestGEDIRoot(unittest.TestCase):
    def setUp(self):
        self.v={"master_sha256":"a"*64,"scope_errors":[],"rows":[{"territory_id":"SV-X","geometry_sha256":"b"*64,"area_ha":10}]}
        self.t={"geometry_sha256":"b"*64,"footprints_count":2,"footprints":[["2020-01-01",-88,13,100,10,"B","1"],["2021-01-01",-88,13,150,20,"B","2"]]}
        self.a={"schema":"deltax.gedi-biomass/1","product":"NASA GEDI L4A version 2.1","doi":"https://doi.org/10.3334/ORNLDAAC/2056","updated_at":"fixture","footprint_columns":["date","lon","lat","biomass_t_ha","se_t_ha","beam","shot"],"territories":{"SV-X":self.t}}
    def run_case(self,strata=None):
        return evaluate(json.dumps(self.a).encode(),json.dumps(self.v).encode(),json.dumps(strata).encode() if strata else None)
    def test_density(self):
        r=self.run_case()["territories"]["SV-X"]
        self.assertEqual(r["footprint_count"],2)
        self.assertAlmostEqual(r["sample_years"]["2020"]["root_scenario_tCO2_ha"]["tropical_dry/natural"]["mean"],100*.334*.47*44/12)
        self.assertIsNone(r["territorial_root_stock_tCO2"])
    def test_zone_only_candidate(self):
        s={"schema":"deltax.forest-stratum-candidates/1","master_sha256":"a"*64,"territories":{"SV-X":{"geometry_sha256":"b"*64,"ecozone_candidates":[{"area_ha":10,"zone":"tropical_moist"}]}}}
        r=self.run_case(s)["territories"]["SV-X"];self.assertEqual(list(r["all_dates_sample_summary"]["root_scenario_tCO2_ha"]),["tropical_moist/natural"]);self.assertIsNone(r["selected_model"])
    def test_multiple_full_zones(self):
        s={"schema":"deltax.forest-stratum-candidates/1","master_sha256":"a"*64,"territories":{"SV-X":{"geometry_sha256":"b"*64,"ecozone_candidates":[{"area_ha":6,"zone":"tropical_dry"},{"area_ha":4,"zone":"tropical_moist"}]}}}
        r=self.run_case(s)["territories"]["SV-X"];self.assertEqual(set(r["all_dates_sample_summary"]["root_scenario_tCO2_ha"]),{"tropical_dry/natural","tropical_moist/natural"})
    def test_duplicate(self):
        self.t["footprints"][1][-1]="1"
        with self.assertRaises(ValueError):self.run_case()
    def test_geometry(self):
        self.t["geometry_sha256"]="c"*64
        with self.assertRaises(ValueError):self.run_case()
    def test_no_footprints(self):
        self.t.update(footprints_count=0,footprints=[])
        self.assertIsNone(self.run_case()["territories"]["SV-X"]["all_dates_sample_summary"])
if __name__=="__main__":unittest.main()
