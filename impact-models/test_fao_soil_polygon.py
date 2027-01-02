import json
import unittest
from fao_soil_polygon import evaluate

class TestSoilPolygon(unittest.TestCase):
    def setUp(self):
        self.v={"master_sha256":"a"*64,"scope_errors":[],"rows":[{"territory_id":"X","geometry_sha256":"b"*64,"area_ha":5}]}
        self.t={"name":"Fixture","geometry_sha256":"b"*64,"geometry_area_ha":5,"covered_ha":4,"coverage_pct":80,
            "status":"partial_modelled","covered_soil_tC":40,"covered_mean_tC_ha":10,"territorial_soil_tC":None}
        self.a={"schema":"deltax.soilgrids-ocs-polygons/1","layer":"ocs_0-30cm_mean","unit":"tC/ha","depth_cm":30,
            "temporal_scope":"static_soil_prediction_not_annual","master_sha256":"a"*64,"source":"ISRIC SoilGrids 2.0 OCS",
            "source_url":"fixture","source_doi":"10.5194/soil-7-217-2021","source_license":"CC BY 4.0","retrieved_at":"fixture",
            "native_resolution_m":250,"uncertainty":"unavailable","territories":{"X":self.t}}
    def run_case(self):
        return evaluate(json.dumps(self.a).encode(),json.dumps(self.v).encode())
    def test_partial(self):
        r=self.run_case()["territories"]["X"]
        self.assertAlmostEqual(r["covered_soil_co2_stock_t"],40*44/12)
        self.assertIsNone(r["territorial_soil_co2_stock_t"])
        self.assertIsNone(r["period"])
    def test_complete(self):
        self.t.update(covered_ha=5,coverage_pct=100,status="complete_modelled",covered_soil_tC=50,territorial_soil_tC=50)
        r=self.run_case()
        self.assertEqual(r["complete_modelled"],1)
        self.assertAlmostEqual(r["territories"]["X"]["territorial_soil_co2_stock_t"],50*44/12)
        self.assertIsNone(r["territories"]["X"]["complete_five_pool_total"])
    def test_unavailable(self):
        self.t.update(covered_ha=0,coverage_pct=0,status="unavailable",covered_soil_tC=None,covered_mean_tC_ha=None)
        self.assertEqual(self.run_case()["unavailable"],1)
    def test_geometry(self):
        self.t["geometry_sha256"]="c"*64
        with self.assertRaises(ValueError): self.run_case()
    def test_master(self):
        self.a["master_sha256"]="c"*64
        with self.assertRaises(ValueError): self.run_case()
    def test_invalid_stock(self):
        self.t["covered_mean_tC_ha"]=20
        with self.assertRaises(ValueError): self.run_case()
    def test_no_extrapolation(self):
        self.t["territorial_soil_tC"]=50
        with self.assertRaises(ValueError): self.run_case()
    def test_unit(self):
        self.a["unit"]="kg/ha"
        with self.assertRaises(ValueError): self.run_case()

if __name__=="__main__": unittest.main()
