import json
import math
import tempfile
import sqlite3
import unittest
from pathlib import Path
from fao_reference_stock import open_registry, profile_result, root_reference_cases, cairns, dom_reference_cases, archive_scenarios

class ReferenceTest(unittest.TestCase):
    def setUp(self):
        self.con,self.factor=open_registry()
    def tearDown(self):
        self.con.close()
    def test_catalog(self):
        self.assertEqual(self.con.execute("SELECT count(*) FROM forest_reference_profiles").fetchone()[0],20)
        self.assertEqual(self.con.execute("SELECT count(*) FROM forest_reference_root_factors").fetchone()[0],11)
        self.assertEqual(self.con.execute("SELECT count(*) FROM forest_reference_dom_factors").fetchone()[0],7)
        self.assertEqual(self.con.execute("SELECT count(DISTINCT country) FROM forest_reference_profiles").fetchone()[0],4)
    def test_shade_coffee_components(self):
        r=profile_result(self.con,self.factor,"sv_shade_coffee",1)
        self.assertTrue(r["all_five_reference_pools"])
        self.assertAlmostEqual(r["pools"]["aboveground"]["scenario_co2_stock_t"],135.41)
        self.assertAlmostEqual(r["scenario_complete_co2_t"],608.61)
        self.assertEqual(r["source_published_total_density"],608.56)
        self.assertEqual(r["pools"]["soil"]["depth_cm"],20)
        self.assertIsNone(r["operational_territorial_total"])
    def test_panama_mom_not_double_counted(self):
        r=profile_result(self.con,self.factor,"pa_secondary",3)
        self.assertFalse(r["all_five_reference_pools"])
        self.assertAlmostEqual(r["scenario_subtotal_carbon_t"],(94.17+12.74+2.44)*3)
        self.assertIsNone(r["pools"]["belowground"]["scenario_carbon_t"])
        self.assertIsNone(r["scenario_complete_co2_t"])
        self.assertFalse(r["source_published_total_used"])
    def test_peru_conflict_and_partial(self):
        r=profile_result(self.con,self.factor,"pe_hydromorphic",1)
        self.assertIsNone(r["pools"]["aboveground"]["scenario_carbon_t"])
        self.assertEqual(r["pools"]["deadwood"]["status"],"reference_partial_component")
        self.assertFalse(r["all_five_reference_pools"])
    def test_dominican_30cm(self):
        r=profile_result(self.con,self.factor,"do_national_forest",2)
        self.assertTrue(r["all_five_reference_pools"])
        self.assertEqual(r["pools"]["soil"]["depth_cm"],30)
        self.assertAlmostEqual(r["scenario_subtotal_carbon_t"],513)
    def test_mangrove_excluded_unassessed_zero(self):
        r=profile_result(self.con,self.factor,"sv_mangrove")
        self.assertIsNone(r["pools"]["litter"]["scenario_carbon_t"])
        self.assertEqual(r["pools"]["soil"]["depth_cm"],100)
    def test_invalid_input(self):
        for p,a in (("sv_shade_coffee",0),("unknown",1),("sv_shade_coffee",float("nan"))):
            with self.assertRaises(ValueError):
                profile_result(self.con,self.factor,p,a)
    def test_root_class_exact_boundary(self):
        lo=root_reference_cases(self.con,self.factor,125,1,.47)
        hi=root_reference_cases(self.con,self.factor,125.01,1,.47)
        self.assertEqual(lo["biomass_class"],"le125")
        self.assertEqual(hi["biomass_class"],"gt125")
        self.assertAlmostEqual(lo["cases"]["tropical_mountain/planted"]["ratio"],.205)
        self.assertNotIn("tropical_mountain/planted",hi["cases"])
        self.assertAlmostEqual(hi["cases"]["tropical_dry/natural"]["ratio"],.379)
    def test_cairns(self):
        r=cairns(self.con,self.factor,100,10,.47)
        self.assertAlmostEqual(r["belowground_dry_t"],10*math.exp(-1.0587+.8836*math.log(10)))
        self.assertEqual(cairns(self.con,self.factor,0,10,.47)["belowground_dry_t"],0)
    def test_dom_missing_not_zero(self):
        r=dom_reference_cases(self.con,self.factor)
        self.assertNotIn("litter",r["tropical_mountain"])
        self.assertAlmostEqual(r["tropical_dry"]["deadwood"]["density_tC_ha"],9)
    def test_unreconciled_archive_rejected(self):
        with self.assertRaises(ValueError):
            archive_scenarios(self.con,self.factor,b"{}",json.dumps(dict(archive_sha256="wrong")).encode())
    def test_existing_shared_registry(self):
        with tempfile.TemporaryDirectory() as t:
            db=Path(t)/"shared.sql"
            with sqlite3.connect(db) as c:
                c.executescript("CREATE TABLE territories(id TEXT); CREATE TABLE sources(id TEXT); CREATE TABLE deltax_results(id TEXT);")
            a,_=open_registry(db); a.close()
            b,_=open_registry(db); b.close()
            with sqlite3.connect(db) as c:
                self.assertEqual(c.execute("SELECT count(*) FROM forest_reference_profiles").fetchone()[0],20)
                self.assertEqual(c.execute("SELECT count(*) FROM deltax_results").fetchone()[0],0)
if __name__=="__main__":
    unittest.main()
