import json,unittest
from fao_stratum_candidates import evaluate
def part(class_area):
    covered=sum(class_area.values());return dict(area_ha=10,class_area_ha=class_area,classified_ha=covered,ambiguous_ha=0,unlabelled_ha=0,uncovered_ha=10-covered,coverage_pct=covered*10)
class TestStrata(unittest.TestCase):
    def setUp(self):
        self.v={"master_sha256":"a"*64,"scope_errors":[],"rows":[{"territory_id":"T","geometry_sha256":"b"*64,"area_ha":10}]}
        self.t={"country":"SV","name":"synthetic fixture","geometry_sha256":"b"*64,"land_cover_source":"marn","land_cover":part({"Bosque latifoliado secundario":3,"Cafetal (media altura)":5}),"ecological_zone":part({"Tropical dry forest":10})}
        self.a={"schema":"deltax.forest-reference-strata/1","master_sha256":"a"*64,"area_crs":"EPSG:6933","sources":{"marn":{"reference_year":None},"gez":{"reference_year":2000}},"territories":{"T":self.t}}
    def get(self):
        return evaluate(json.dumps(self.a).encode(),json.dumps(self.v).encode())["territories"]["T"]
    def test_candidate_only(self):
        r=self.get();self.assertAlmostEqual(r["mapped_inventory_area_ha"],3);self.assertAlmostEqual(r["pools"]["deadwood"]["conditional_co2_stock_t"],3*20.44)
        self.assertAlmostEqual(r["pools"]["belowground"]["conditional_co2_stock_t"],3*40.81)
        self.assertIsNone(r["pools"]["deadwood"]["operational_territorial_co2_stock_t"])
    def test_no_shade_inference(self):
        self.assertEqual(self.get()["unmapped_classes"]["Cafetal (media altura)"],5)
    def test_ecozone_not_selection(self):
        r=self.get()["ecozone_candidates"][0];self.assertEqual(r["zone"],"tropical_dry")
        self.assertIsNone(r["selected_model"]);self.assertEqual(len(r["candidate_root_factors"]),2)
    def test_partition_mismatch(self):
        self.t["land_cover"]["uncovered_ha"]=9
        with self.assertRaises(ValueError):self.get()
    def test_geometry_mismatch(self):
        self.t["geometry_sha256"]="c"*64
        with self.assertRaises(ValueError):self.get()
    def test_zero_is_not_missing(self):
        self.t.update(country="PA",land_cover_source="panama_2021",land_cover=part({"Bosque plantado de coníferas":4}))
        r=self.get();self.assertEqual(r["pools"]["litter"]["conditional_co2_stock_t"],0.)
        self.assertIsNone(r["pools"]["belowground"]["conditional_co2_stock_t"])
    def test_unmapped_not_zero(self):
        self.t["land_cover"]=part({"Cafetal (bajio)":10})
        r=self.get();self.assertIsNone(r["pools"]["litter"]["conditional_co2_stock_t"])
    def test_country_conflict(self):
        self.t["country"]="PA"
        with self.assertRaises(ValueError): self.get()
if __name__=="__main__":unittest.main()
