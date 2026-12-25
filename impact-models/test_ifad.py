import copy
import unittest
from ifad import CATALOG, MODEL_PINS, STANDARDS, rmf_2213, secap_review

class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.a = dict(country="SV", territory_id="TEST", model="ex-act",
            model_commit=MODEL_PINS["ex-act"], unit="tCO2e", horizon_years=20,
            start_year=2027, period_kind="scenario_projection",
            boundary_id="test-boundary", gwp_basis="test", scenario_id="baseline",
            scenario_role="baseline", source_reference="synthetic test fixture",
            run_id="fixture-a", input_sha256="a"*64, data_status="evidence_backed",
            net_emissions_tco2e=120)
        self.b = dict(self.a, scenario_id="intervention", scenario_role="intervention",
                      run_id="fixture-b", net_emissions_tco2e=80)
    def test_pinned_models(self):
        self.assertEqual(len(MODEL_PINS), 4)
        self.assertTrue(all(len(x)==40 for x in MODEL_PINS.values()))
        # Owner policy 2026-12-24: reuse archives first, no blanket download prohibition.
        # Satellite acquisition stays with DeltaX-MRV and DeltaX-EarthEngine.
        self.assertFalse(CATALOG["policy"]["satellite_downloads"])
        self.assertIn("reuse archives first", CATALOG["policy"]["external_climate_downloads"])
    def test_signed_avoidance(self):
        result = rmf_2213(self.a, self.b)
        self.assertEqual(result["avoided_tco2e"], 40)
        self.assertEqual(result["avoided_mtco2e"], .00004)
        self.assertFalse(result["credit_certification"])
    def test_increase_not_clipped(self):
        result = rmf_2213(self.a, dict(self.b, net_emissions_tco2e=140))
        self.assertEqual(result["avoided_tco2e"], -20)
        self.assertEqual(result["direction"], "increase")
    def test_reject_missing_or_wrong_inputs(self):
        for patch in ({"country":"CL"}, {"data_status":"missing"}, {"model_commit":"bad"},
                      {"horizon_years":1}, {"unit":"kg"}, {"period_kind":"stock"},
                      {"boundary_id":"other"}, {"start_year":2028}, {"gwp_basis":"other"},
                      {"input_sha256":"bad"}, {"net_emissions_tco2e":float("nan")},
                      {"net_emissions_tco2e":True}, {"scenario_id":"baseline"}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                rmf_2213(self.a, dict(self.b, **patch))
    def test_secaps_missing_are_not_assessed(self):
        result = secap_review({})
        self.assertEqual(len(result["standards"]), 9)
        self.assertFalse(result["review_complete"])
        self.assertIsNone(result["risk_category"])
    def test_secaps_evidence_required(self):
        with self.assertRaises(ValueError):
            secap_review({"biodiversity":{"status":"applicable"}})
    def test_secaps_completion_not_approval(self):
        rows = {s: dict(status="not_applicable", evidence_reference="fixture",
                         rationale="unit test only", reviewer_role="tester") for s in STANDARDS}
        result = secap_review(rows)
        self.assertTrue(result["review_complete"])
        self.assertFalse(result["official_approval"])
        self.assertIsNone(result["risk_category"])

if __name__ == "__main__":
    unittest.main()
