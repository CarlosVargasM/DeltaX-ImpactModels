import json
import math
import unittest
from fao_forest_carbon import calculate, registry
from fao_forest_recipes import individual_kg, inventory_density, deadwood_density, litter_density, organic_matter_density
from fao_soilgrids import evaluate_archive

class RecipeTest(unittest.TestCase):
    def setUp(self):
        self.c,_=registry()
    def row(self,method,**kwargs):
        return dict(allometry=method,allometry_selection_reference="synthetic test only",**kwargs)
    def test_tree_shrub_liana_bamboo_palm(self):
        for r,want in [
            (self.row("tree_chave",dbh_cm=20,height_m=10,wood_density_t_m3=.6),.0673*2400**.976),
            (self.row("shrub_conti",mean_crown_diameter_m=2,height_m=3),math.exp(-.37+1.903*math.log(2)+.652*math.log(3))+1.403),
            (self.row("liana_schnitzer",dbh_cm=10),math.exp(-1.484+2.657*math.log(10))),
            (self.row("bamboo_xayalath",dbh_cm=10),.1794*10**2.2214),
            (self.row("palm_goodman",dbh_cm=20,stem_height_m=10,dry_mass_fraction=.463),.55512**4*.463*400*10)
        ]:
            with self.subTest(r=r):
                self.assertAlmostEqual(individual_kg(r,self.c),want)
    def test_inventory_expansion(self):
        r=self.row("local_dry_biomass",dry_biomass_kg=100,expansion_to_ha=20)
        self.assertEqual(inventory_density([r],self.c),2)
    def test_invalid_palm_domain(self):
        with self.assertRaises(ValueError):
            individual_kg(self.row("palm_goodman",dbh_cm=20,stem_height_m=.9,dry_mass_fraction=.4),self.c)
    def components(self):
        s={"source_reference":"synthetic", "carbon_fraction":.32,"factor_reference":"synthetic"}
        return [
            dict(s,kind="standing",pieces=[dict(dbh_cm=15,live_equivalent_kg=100,expansion_to_ha=10)]),
            dict(s,kind="dead_roots",root_to_shoot_ratio=.2,root_ratio_reference="synthetic"),
            dict(s,kind="fallen_coarse",transect_m=20,pieces=[dict(diameter_cm=10,decay_adjusted_density_t_m3=.5)]),
            dict(s,kind="fallen_fine_medium",categories=[dict(transect_m=10,count=5,quadratic_mean_diameter_cm=2,density_t_m3=.3)]),
            dict(s,kind="stumps",pieces=[dict(diameter_cm=30,height_m=.3,expansion_to_ha=10,decay_adjusted_density_t_m3=.4)])
        ]
    def test_deadwood_components(self):
        dry,carbon,d=deadwood_density(self.components(),self.c)
        self.assertAlmostEqual(d["standing"]["dry_biomass_t_ha"],.969)
        self.assertAlmostEqual(d["dead_roots"]["dry_biomass_t_ha"],.1938)
        self.assertAlmostEqual(d["fallen_coarse"]["dry_biomass_t_ha"],math.pi**2/160*50)
        self.assertAlmostEqual(d["fallen_fine_medium"]["dry_biomass_t_ha"],math.pi**2/80*6)
        self.assertAlmostEqual(d["stumps"]["dry_biomass_t_ha"],math.pi*900*.3*10*.4/40000)
        self.assertAlmostEqual(carbon,dry*.32)
    def test_deadwood_missing_not_zero(self):
        with self.assertRaises(ValueError):
            deadwood_density(self.components()[:-1],self.c)
    def test_litter_units(self):
        self.assertAlmostEqual(litter_density(dict(sample_area_m2=1,thickness_m=.02,wet_bulk_density_t_m3=.2,wet_basis_moisture_fraction=.5,expansion_to_ha=10000),self.c),20)
    def test_soil_organic_matter(self):
        v,details=organic_matter_density([dict(top_cm=0,bottom_cm=30,organic_matter_g_kg=17.24,bulk_density_t_m3=1.2)],self.c)
        self.assertAlmostEqual(v,36)
        self.assertFalse(details[0]["coarse_fragment_corrected"])
        v,details=organic_matter_density([dict(top_cm=0,bottom_cm=30,organic_matter_g_kg=17.24,bulk_density_t_m3=1.2,coarse_fragment_volume_fraction=.25)],self.c)
        self.assertAlmostEqual(v,27)
    def test_estimated_bulk_density(self):
        _,details=organic_matter_density([dict(top_cm=0,bottom_cm=30,organic_matter_g_kg=10)],self.c)
        self.assertAlmostEqual(details[0]["bulk_density_t_m3"],100/(1/.244+99/1.64))
    def test_full_inventory_integration(self):
        h="a"*64
        scope=dict(geometry_sha256=h,period="2025",source_reference="synthetic")
        r=calculate(dict(territory_id="TEST",geometry_sha256=h,period="2025",area_ha=2,pools={
            "aboveground":dict(scope,method="fao_aboveground_inventory",individuals=[self.row("local_dry_biomass",dry_biomass_kg=100,expansion_to_ha=20)]),
            "belowground":dict(scope,method="root_ratio",root_to_shoot_ratio=.2,carbon_fraction=.47,factor_reference="synthetic"),
            "deadwood":dict(scope,method="fao_deadwood_components",components=self.components()),
            "litter":dict(scope,method="fao_litter_sample",sample_area_m2=1,thickness_m=.02,wet_bulk_density_t_m3=.2,wet_basis_moisture_fraction=.5,expansion_to_ha=10000,carbon_fraction=.32,factor_reference="synthetic"),
            "soil":dict(scope,method="fao_soil_organic_matter",layers=[dict(top_cm=0,bottom_cm=30,organic_matter_g_kg=17.24,bulk_density_t_m3=1.2)])}))
        self.assertTrue(r["complete"])
        self.assertAlmostEqual(r["pools"]["aboveground"]["carbon_t"],1.88)
        self.assertAlmostEqual(r["pools"]["belowground"]["carbon_t"],.376)
        self.assertAlmostEqual(r["pools"]["soil"]["carbon_t"],72)
        self.assertAlmostEqual(r["pools"]["litter"]["carbon_t"],12.8)

class SoilGridsTest(unittest.TestCase):
    def archive(self,fragment=None):
        props={"soc":{"unit":"g/kg"},"bdod":{"unit":"kg/dm3"}}
        values={"soc":[[10,2,20],[20,3,30]],"bdod":[[1.2,.9,1.5],[1,.8,1.3]]}
        if fragment is not None:
            props["cfvo"]={"unit":"%"}
            values["cfvo"]=[[fragment,0,100],[fragment,0,100]]
        return dict(schema=1,source="ISRIC SoilGrids 2.0",doi="test",license="test",retrieved_at="test",
                    properties=props,statistics=["mean","Q0.05","Q0.95"],depths_cm=["0-10","10-30"],
                    territories=[dict(id="TEST",status="available",values=values),dict(id="MISSING",status="no_soilgrids_value_at_point")])
    def calc(self,a,**kw):
        return evaluate_archive(json.dumps(a).encode(),**kw)
    def test_uncorrected_and_missing(self):
        r=self.calc(self.archive())
        self.assertEqual(r["estimated_points"],1)
        self.assertEqual(r["corrected_points"],0)
        self.assertEqual(r["territorial_totals_available"],0)
        self.assertAlmostEqual(r["territories"][0]["soil_carbon_t_ha"],52)
        self.assertIsNone(r["territories"][0]["territory_carbon_t"])
        self.assertIsNone(r["territories"][1]["soil_carbon_t_ha"])
    def test_corrected(self):
        r=self.calc(self.archive(25))
        self.assertEqual(r["corrected_points"],1)
        self.assertAlmostEqual(r["territories"][0]["soil_carbon_t_ha"],39)
    def test_missing_fragment_uses_one_consistent_method(self):
        a=self.archive(25)
        a["territories"][0]["values"]["cfvo"][1][0]=None
        r=self.calc(a)
        self.assertAlmostEqual(r["territories"][0]["soil_carbon_t_ha"],52)
    def test_depth_and_selection(self):
        r=self.calc(self.archive(),depth_cm=10,territory_id="TEST")
        self.assertEqual(r["total_points"],1)
        self.assertAlmostEqual(r["territories"][0]["soil_carbon_t_ha"],12)
        with self.assertRaises(ValueError):
            self.calc(self.archive(),depth_cm=15)
    def test_decoded_units(self):
        a=self.archive()
        a["properties"]["soc"]["unit"]="dg/kg"
        with self.assertRaises(ValueError):
            self.calc(a)
if __name__=="__main__":
    unittest.main()
