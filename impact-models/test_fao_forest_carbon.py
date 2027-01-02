import copy
import sqlite3
import tempfile
import unittest
from pathlib import Path
from fao_forest_carbon import calculate, esa_record, registry, stock_difference, POOLS

H = "a"*64

def pool(method, **kwargs):
    return dict(method=method, source_reference="synthetic test only",
                factor_reference="test", geometry_sha256=H, period="2024", **kwargs)

def fixture():
    return dict(territory_id="TEST", geometry_sha256=H, period="2024", area_ha=2,
                pools={
                  "aboveground":pool("dry_biomass",dry_biomass_t=100,carbon_fraction=.47),
                  "belowground":pool("root_ratio",root_to_shoot_ratio=.2,carbon_fraction=.5),
                  "deadwood":pool("deadwood_volume",volume_m3=10,dry_density_t_m3=.4,carbon_fraction=.5),
                  "litter":pool("litter_layer",thickness_m=.01,dry_density_t_m3=.1,carbon_fraction=.4),
                  "soil":pool("soil_layers",layers=[dict(top_cm=0,bottom_cm=30,bulk_density_t_m3=1.2,
                    organic_carbon_g_kg=20,coarse_fragment_volume_fraction=.1)])})

class ForestCarbonTest(unittest.TestCase):
    def test_five_pools(self):
        r=calculate(fixture())
        self.assertTrue(r["complete"])
        for key, v in zip(POOLS,(47,10,2,8,129.6)):
            self.assertAlmostEqual(r["pools"][key]["carbon_t"],v)
        self.assertAlmostEqual(r["total_carbon_t"],196.6)
        self.assertAlmostEqual(r["total_co2_stock_t"],196.6*44/12)
        self.assertFalse(r["credit_certification"])
        self.assertIsNone(r["available_pool_sd_upper_bound_tC"])
    def test_missing_not_zero(self):
        f=fixture()
        del f["pools"]["soil"]
        r=calculate(f)
        self.assertEqual(r["available_pools"],4)
        self.assertIsNone(r["total_carbon_t"])
        self.assertEqual(r["subtotal_carbon_t"],67)
        self.assertIsNone(r["pools"]["soil"]["carbon_t"])
    def test_zero_is_observed(self):
        f=fixture()
        f["pools"]["aboveground"]["dry_biomass_t"]=0
        self.assertEqual(calculate(f)["pools"]["aboveground"]["carbon_t"],0)
    def test_no_agb_root_unavailable(self):
        f=fixture()
        del f["pools"]["aboveground"]
        self.assertIsNone(calculate(f)["pools"]["belowground"]["carbon_t"])
    def test_incompatible_scope(self):
        for change in (dict(period="2023"),dict(geometry_sha256="b"*64)):
            f=fixture()
            f["pools"]["soil"].update(change)
            with self.assertRaises(ValueError):
                calculate(f)
    def test_bad_values(self):
        for field,value in (("carbon_fraction",1.1),("dry_biomass_t",-1),("dry_biomass_t",True),("dry_biomass_t",float("nan"))):
            f=fixture()
            f["pools"]["aboveground"][field]=value
            with self.assertRaises(ValueError):
                calculate(f)
    def test_depth_overlap_rejected(self):
        f=fixture()
        f["pools"]["soil"]["layers"].append(dict(f["pools"]["soil"]["layers"][0],top_cm=20,bottom_cm=40))
        with self.assertRaises(ValueError):
            calculate(f)
    def test_source_required(self):
        f=fixture()
        del f["pools"]["aboveground"]["source_reference"]
        with self.assertRaises(ValueError):
            calculate(f)
    def test_uncertainty_only_when_all_available(self):
        f=fixture()
        for p in f["pools"].values():
            p.update(carbon_sd_t=1,uncertainty_reference="fixture")
        self.assertEqual(calculate(f)["available_pool_sd_upper_bound_tC"],5)
    def test_mrv_archive_and_geometry(self):
        archive=dict(schema="deltax.esa-biomass/1",source="fixture",doi="fixture",variable="woody AGB",
                     carbon_fraction=.47,uncertainty="fixture",territories={"TEST":dict(
                        geometry_sha256=H,area_ha=2,years=[dict(year=2024,status="calculated",
                        coverage_pct=100,biomass_t=100,biomass_sd_t_ha=3,co2_t=172.333)])})
        master={"cooperatives":{"TEST":{"sha256":H}}}
        r=calculate(esa_record(archive,master,"TEST",2024,"fixture"))
        self.assertAlmostEqual(r["subtotal_co2_stock_t"],172.3333333333)
        self.assertEqual(r["available_pools"],1)
        self.assertIsNone(r["total_co2_stock_t"])
        archive["territories"]["TEST"]["years"][0]["coverage_pct"]=85
        self.assertEqual(calculate(esa_record(archive,master,"TEST",2024,"fixture"))["available_pools"],0)
        master["cooperatives"]["TEST"]["sha256"]="b"*64
        with self.assertRaises(ValueError):
            esa_record(archive,master,"TEST",2024,"fixture")
    def test_signed_difference_and_partial_total(self):
        f=fixture()
        a=calculate(f)
        f["period"]="2025"
        for p in f["pools"].values():
            p["period"]="2025"
        f["pools"]["aboveground"]["dry_biomass_t"]=80
        del f["pools"]["soil"]
        d=stock_difference(a,calculate(f))
        self.assertLess(d["pool_differences"]["aboveground"]["delta_co2_stock_t"],0)
        self.assertFalse(d["complete"])
        self.assertIsNone(d["total_delta_co2_stock_t"])
        self.assertIsNone(d["difference_uncertainty"])
    def test_shared_sql_migration(self):
        with tempfile.TemporaryDirectory() as temp:
            db=Path(temp)/"registry.sql"
            with sqlite3.connect(db) as c:
                for t in ("territories","sources","deltax_results"):
                    c.execute(f"CREATE TABLE {t}(id TEXT)")
            registry(db)
            registry(db)
            with sqlite3.connect(db) as c:
                self.assertEqual(c.execute("SELECT count(*) FROM forest_carbon_constant_registry").fetchone()[0],23)
                self.assertEqual(c.execute("SELECT count(*) FROM forest_carbon_method_registry").fetchone()[0],11)
    def test_no_second_database(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/"absent.sqlite"
            with self.assertRaises(ValueError):
                registry(p)
            self.assertFalse(p.exists())

if __name__=="__main__":
    unittest.main()
