"""Evidence gates for DeltaX reporting; not an official IFAD model."""
from math import isfinite
from pathlib import Path
import json
import re

CATALOG = json.loads(Path(__file__).with_name("catalog.json").read_text())
COUNTRIES = set(CATALOG["countries"])
MODEL_PINS = {m["id"]: m["commit"] for m in CATALOG["models"]}
STANDARDS = (
    "biodiversity", "resource_efficiency_pollution", "cultural_heritage",
    "indigenous_peoples", "labour", "community_health_safety",
    "resettlement", "financial_intermediaries_investments", "climate_change",
)

def nonempty(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Missing {name}")
    return value

def finite_number(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
        raise ValueError(f"Invalid {name}")
    return value

def validate_evidence(record):
    """Validate metadata; this cannot independently authenticate the evidence."""
    for key in ("territory_id", "source_reference", "run_id", "boundary_id",
                "gwp_basis", "scenario_id"):
        nonempty(record.get(key), key)
    if record.get("country") not in COUNTRIES:
        raise ValueError("Country outside DeltaX scope")
    if record.get("data_status") != "evidence_backed":
        raise ValueError("Missing actual project input evidence")
    digest = record.get("input_sha256")
    if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("Invalid input evidence fingerprint")
    engine = record.get("model")
    if engine not in ("ex-act", "gleam-x") or record.get("model_commit") != MODEL_PINS[engine]:
        raise ValueError("Unpinned or non-GHG model")
    if record.get("unit") != "tCO2e" or record.get("horizon_years") != 20:
        raise ValueError("Require comparable 20-year tCO2e project totals")
    if record.get("period_kind") != "scenario_projection":
        raise ValueError("Require a project scenario projection, not observed stock")
    start = record.get("start_year")
    if type(start) is not int or start < 1900:
        raise ValueError("Invalid model start year")
    return finite_number(record.get("net_emissions_tco2e"), "net emissions")

def rmf_2213(baseline, intervention):
    """Signed avoided GHG from two comparable modeled totals; not a credit."""
    a, b = validate_evidence(baseline), validate_evidence(intervention)
    for field in ("territory_id", "country", "boundary_id", "gwp_basis",
                  "model", "model_commit", "unit", "horizon_years", "start_year"):
        if baseline[field] != intervention[field]:
            raise ValueError(f"Non-comparable {field}")
    if baseline["scenario_id"] == intervention["scenario_id"]:
        raise ValueError("Baseline and intervention must be distinct")
    if baseline.get("scenario_role") != "baseline" or intervention.get("scenario_role") != "intervention":
        raise ValueError("Incorrect scenario role")
    delta = finite_number(a - b, "difference")
    return {"indicator": "RMF13 2.2.13", "status": "modelled_projection",
            "territory_id": baseline["territory_id"], "country": baseline["country"],
            "model": baseline["model"], "model_commit": baseline["model_commit"],
            "start_year": baseline["start_year"], "horizon_years": 20,
            "avoided_tco2e": delta, "avoided_mtco2e": delta / 1e6,
            "direction": "avoidance" if delta > 0 else "increase" if delta < 0 else "unchanged",
            "credit_certification": False,
            "evidence": [{"role": r["scenario_role"], "run_id": r["run_id"],
                           "source_reference": r["source_reference"],
                           "input_sha256": r["input_sha256"]} for r in (baseline, intervention)]}

def secap_review(entries):
    """Evidence completeness only; never assigns official risk category."""
    if not isinstance(entries, dict) or set(entries) - set(STANDARDS):
        raise ValueError("Invalid standards")
    results = {}
    for key in STANDARDS:
        value = entries.get(key, {"status": "not_assessed"})
        if not isinstance(value, dict):
            raise ValueError("Invalid evidence record")
        status = value.get("status")
        if status not in {"not_assessed", "applicable", "not_applicable"}:
            raise ValueError("Invalid applicability")
        if status != "not_assessed":
            nonempty(value.get("evidence_reference"), "evidence_reference")
            nonempty(value.get("rationale"), "rationale")
            nonempty(value.get("reviewer_role"), "reviewer_role")
            if status == "applicable":
                nonempty(value.get("risk_and_mitigation"), "risk_and_mitigation")
        results[key] = dict(value)
    return {"framework": "SECAP/PESAC", "standards": results,
            "review_complete": all(r["status"] != "not_assessed" for r in results.values()),
            "risk_category": None, "official_approval": False}
