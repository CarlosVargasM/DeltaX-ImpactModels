"""Independent DeltaX forest-carbon primitives aligned with five FAO pools.
No FAO endorsement, no synthetic operational inputs, no satellite acquisition.
"""
import argparse
import hashlib
import json
import math
import sqlite3
from pathlib import Path

HERE = Path(__file__).resolve().parent
POOLS = ("aboveground", "belowground", "deadwood", "litter", "soil")
VERSION = "1"
GUIDE = "https://doi.org/10.4060/ce2704es"

def number(value, key, minimum=0, maximum=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"Invalid {key}")
    if value < minimum or (maximum is not None and value > maximum):
        raise ValueError(f"Out of range {key}")
    return value

def text(value, key):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Missing {key}")
    return value

def digest(value):
    if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
        raise ValueError("Invalid geometry SHA-256")
    return value

def registry(db=None):
    # db is the existing authorized shared SQL path. In-memory registry is
    # suitable for reproducible standalone runs, not a second persistent store.
    if db is not None and not Path(db).is_file():
        raise ValueError("Shared SQL registry must already exist")
    connection = sqlite3.connect(str(db) if db is not None else ":memory:")
    try:
        if db is not None:
            tables = {r[0] for r in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if not {"territories", "sources", "deltax_results"} <= tables:
                raise ValueError("Not the DeltaX shared SQL registry")
        connection.executescript((HERE / "fao_forest_carbon.sql").read_text())
        constants = dict(connection.execute("SELECT code,value FROM forest_carbon_constant_registry WHERE version=?", (VERSION,)))
        methods = {r[0]: dict(formula=r[1], reference=r[2], status=r[3]) for r in connection.execute(
            "SELECT method_id,formula,reference,status FROM forest_carbon_method_registry WHERE version=?", (VERSION,))}
        return constants, methods
    finally:
        connection.close()

def fraction(value, key):
    return number(value, key, 0, 1)

def calculate(record, shared_db=None):
    """One spatial/temporal support, with explicit missing pools and source references."""
    from fao_forest_recipes import (inventory_density, deadwood_density, litter_density,
                                    organic_matter_density, carbon_fraction)
    constants, methods = registry(shared_db)
    factor = constants["co2_molecular_mass"] / constants["c_molecular_mass"]
    territory = text(record.get("territory_id"), "territory_id")
    geometry = digest(record.get("geometry_sha256"))
    period = text(record.get("period"), "period")
    area = number(record.get("area_ha"), "area_ha")
    if area == 0:
        raise ValueError("Empty spatial support")
    inputs = record.get("pools", {})
    if not isinstance(inputs, dict) or set(inputs) - set(POOLS):
        raise ValueError("Invalid pools")
    result = {}
    agb = None
    for pool in POOLS:
        p = inputs.get(pool)
        if p is None:
            result[pool] = {"status": "unavailable", "carbon_t": None, "co2_stock_t": None,
                            "reason": "No compatible evidence supplied"}
            continue
        source = text(p.get("source_reference"), "source_reference")
        method = text(p.get("method"), "method")
        if method not in methods:
            raise ValueError("Unknown method")
        # Each supplied pool expressly identifies its spatial and temporal support.
        if p.get("geometry_sha256") != geometry or p.get("period") != period:
            raise ValueError("Pool and territory scope differ")
        value = None
        dry = None
        details = {}
        if method == "dry_biomass" and pool != "soil":
            dry = number(p.get("dry_biomass_t"), "dry_biomass_t")
        elif method == "fao_aboveground_inventory" and pool == "aboveground":
            dry = inventory_density(p.get("individuals"),constants)*area
            cf = carbon_fraction(p,constants,"fao_living_cf")
            value = dry*cf
            details = {"carbon_fraction":cf}
        elif method == "fao_deadwood_components" and pool == "deadwood":
            dry_ha,c_ha,components = deadwood_density(p.get("components"),constants)
            dry,value = dry_ha*area,c_ha*area
            details = {"components":components}
        elif method == "fao_litter_sample" and pool == "litter":
            dry = litter_density(p,constants)*area
            # Guide permits two factors; choice is explicit.
            cf = carbon_fraction(p,constants)
            value = dry*cf
            details = {"carbon_fraction":cf,"unit_audit":"t/m3; no additional 0.001"}
        elif method == "fao_soil_organic_matter" and pool == "soil":
            density,layers = organic_matter_density(p.get("layers"),constants)
            value = density*area
            details = {"layers":layers,"coarse_fragment_corrected":all(x["coarse_fragment_corrected"] for x in layers)}
        elif method == "root_ratio" and pool == "belowground":
            if agb is None:
                result[pool] = {"status": "unavailable", "carbon_t": None, "co2_stock_t": None,
                                "reason": "Aboveground dry biomass missing"}
                continue
            dry = agb * number(p.get("root_to_shoot_ratio"), "root_to_shoot_ratio")
        elif method == "deadwood_volume" and pool == "deadwood":
            dry = number(p.get("volume_m3"), "volume_m3") * number(p.get("dry_density_t_m3"), "decay-adjusted dry density")
        elif method == "litter_layer" and pool == "litter":
            dry = area * constants["hectare_m2"] * number(p.get("thickness_m"), "thickness_m") * number(p.get("dry_density_t_m3"), "dry litter density")
        elif method == "soil_layers" and pool == "soil":
            layers = p.get("layers")
            if not isinstance(layers, list) or not layers:
                raise ValueError("Soil layers missing")
            # Require a continuous, explicit depth profile starting at the surface.
            bottom = 0
            value = 0
            for l in layers:
                top = number(l.get("top_cm"), "top_cm")
                end = number(l.get("bottom_cm"), "bottom_cm")
                if top != bottom or end <= top:
                    raise ValueError("Soil layers overlap, have gaps or are reversed")
                bottom = end
                depth = (end - top) / constants["cm_per_m"]
                value += (area * constants["hectare_m2"] * depth *
                    number(l.get("bulk_density_t_m3"), "bulk_density_t_m3") *
                    number(l.get("organic_carbon_g_kg"), "organic_carbon_g_kg", 0, constants["g_per_kg"]) /
                    constants["g_per_kg"] * (1 - fraction(l.get("coarse_fragment_volume_fraction"), "coarse fraction")))
        else:
            raise ValueError(f"Method {method} incompatible with {pool}")
        if dry is not None:
            if pool == "aboveground":
                agb = dry
            if value is None:
                text(p.get("factor_reference"), "factor_reference")
                value = dry * fraction(p.get("carbon_fraction"), "carbon_fraction")
        sd = p.get("carbon_sd_t")
        if sd is not None:
            sd = number(sd, "carbon_sd_t")
            text(p.get("uncertainty_reference"), "uncertainty_reference")
        value = number(value, "computed carbon_t")
        result[pool] = dict(status="estimated", carbon_t=value, co2_stock_t=value * factor,
                            carbon_sd_t=sd, dry_biomass_t=dry, method=method,
                            method_reference=methods[method]["reference"], source_reference=source,
                            input=p, recipe_details=details)
    available = [p for p in result.values() if p["carbon_t"] is not None]
    subtotal = sum(p["carbon_t"] for p in available) if available else None
    complete = len(available) == len(POOLS)
    # Unknown correlation: sum standard deviations only as a conservative upper
    # bound, and never imply the bound covers unquantified sources of error.
    sd_bound = sum(p["carbon_sd_t"] for p in available) if available and all(p["carbon_sd_t"] is not None for p in available) else None
    return dict(schema="deltax.forest-carbon/1", implementation="independent_DeltaX_IPCC_primitives",
        fao_guide=GUIDE, guide_full_text_verified=True, guide_coverage="selected main recipes, not all annex alternatives", method_version=VERSION,
        territory_id=territory, geometry_sha256=geometry, period=period, area_ha=area,
        scope=record.get("scope"), source_row_status=record.get("source_row_status"),
        source_coverage_pct=record.get("source_coverage_pct"), pools=result, complete=complete, available_pools=len(available),
        subtotal_carbon_t=subtotal, subtotal_co2_stock_t=None if subtotal is None else subtotal*factor,
        total_carbon_t=subtotal if complete else None, total_co2_stock_t=subtotal*factor if complete else None,
        available_pool_sd_upper_bound_tC=sd_bound, credit_certification=False,
        stock_not_net_atmospheric_removal=True)

def stock_difference(previous, current):
    """Signed year-to-year difference, preserving missing pools and method comparability.
    This is stock accounting, not net atmospheric removal or a validated forecast.
    """
    for field in ("territory_id", "geometry_sha256", "area_ha", "scope", "method_version"):
        if previous.get(field) != current.get(field):
            raise ValueError(f"Non-comparable {field}")
    if previous["period"] >= current["period"]:
        raise ValueError("Periods must be chronologically ordered")
    delta = {}
    for pool in POOLS:
        a, b = previous["pools"][pool], current["pools"][pool]
        if a["carbon_t"] is None or b["carbon_t"] is None:
            delta[pool] = None
            continue
        ia, ib = a["input"], b["input"]
        keys = ("method", "carbon_fraction", "factor_reference", "root_to_shoot_ratio",
                "source_product", "source_doi", "biomass_scope")
        # Prefer explicit unchanged source product and method; user-provided
        # pools without a source product must provide identical references.
        if any(ia.get(k) != ib.get(k) for k in keys):
            delta[pool] = None
            continue
        if not ia.get("source_product") and ia["source_reference"] != ib["source_reference"]:
            delta[pool] = None
            continue
        if ia["method"].startswith("fao_"):
            ref=ia.get("comparison_method_reference")
            if not ref or ref != ib.get("comparison_method_reference"):
                delta[pool]=None
                continue
        if pool == "soil" and ia["method"] in ("soil_layers","fao_soil_organic_matter"):
            if [(l["top_cm"],l["bottom_cm"]) for l in ia["layers"]] != [(l["top_cm"],l["bottom_cm"]) for l in ib["layers"]]:
                delta[pool] = None
                continue
        delta[pool] = {"delta_carbon_t":b["carbon_t"]-a["carbon_t"],
                       "delta_co2_stock_t":b["co2_stock_t"]-a["co2_stock_t"]}
    values = [v for v in delta.values() if v is not None]
    complete = len(values) == len(POOLS)
    return {"territory_id":current["territory_id"], "from":previous["period"], "to":current["period"],
            "pool_differences":delta, "complete":complete,
            "subtotal_delta_co2_stock_t":sum(v["delta_co2_stock_t"] for v in values) if values else None,
            "total_delta_co2_stock_t":sum(v["delta_co2_stock_t"] for v in values) if complete else None,
            "difference_uncertainty":None, "credit_certification":False,
            "stock_change_not_net_atmospheric_removal":True}

def esa_record(archive, master, territory, year, reference):
    """Read MRV's existing annual numeric product; do not fetch satellite data."""
    if archive.get("schema") != "deltax.esa-biomass/1":
        raise ValueError("Unrecognized MRV ESA archive schema")
    item = archive["territories"][territory]
    if territory in master["cooperatives"]:
        official_hash = master["cooperatives"][territory]["sha256"]
    else:
        g = master["additional_sites"][territory]["geometry"]
        official_hash = hashlib.sha256(json.dumps(g, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    h = digest(item["geometry_sha256"])
    if h != official_hash:
        raise ValueError("Archive geometry differs from current master")
    area = number(item.get("area_ha"), "area_ha")
    pool = None
    row = next((r for r in item.get("years", []) if r["year"] == year), None)
    # Do not extrapolate partial pixel coverage to entire territory.
    if row and row.get("status") == "calculated" and row.get("coverage_pct") == 100:
        cf = fraction(archive.get("carbon_fraction"), "carbon_fraction")
        pool = dict(method="dry_biomass", dry_biomass_t=row["biomass_t"], carbon_fraction=cf,
             factor_reference="MRV ESA archive carbon_fraction; IPCC 2006 Vol 4 Ch 4 Table 4.3",
             geometry_sha256=h, period=str(year), source_reference=reference,
             source_product=archive["source"], source_doi=archive["doi"], coverage_pct=row["coverage_pct"],
             source_co2_stock_t=row.get("co2_t"), biomass_scope=archive["variable"])
        if row.get("biomass_sd_t_ha") is not None:
            pool.update(carbon_sd_t=number(row["biomass_sd_t_ha"], "biomass_sd_t_ha")*area*cf,
                        uncertainty_reference=archive["uncertainty"])
    return dict(territory_id=territory, geometry_sha256=h, period=str(year), area_ha=area,
                scope="MRV canonical monitoring geometry; ESA aboveground woody biomass only; not legal area or forest inventory",
                pools={"aboveground":pool}, source_row_status=None if row is None else row.get("status"),
                source_coverage_pct=None if row is None else row.get("coverage_pct"))

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--input", type=Path, help="Explicit five-pool input record")
    p.add_argument("--mrv-root", type=Path, help="Existing local MRV checkout (read-only)")
    p.add_argument("--territory")
    p.add_argument("--year", type=int)
    p.add_argument("--shared-db", type=Path, help="Existing authorized shared SQL registry; migrate methods/constants in place")
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    if bool(a.input) == bool(a.mrv_root):
        p.error("Specify exactly one of --input or --mrv-root")
    if a.input:
        record = json.loads(a.input.read_text())
    else:
        if not a.territory or a.year is None:
            p.error("--territory and --year are required with --mrv-root")
        path = a.mrv_root / "data/esa-biomass/territories.json"
        raw = path.read_bytes()
        master = json.loads((a.mrv_root/"engine/DeltaX-Master-Geometries.json").read_text())
        record = esa_record(json.loads(raw), master, a.territory, a.year,
                            "DeltaX-MRV:data/esa-biomass/territories.json sha256:"+hashlib.sha256(raw).hexdigest())
    output = calculate(record, a.shared_db)
    payload = json.dumps(output, indent=2, ensure_ascii=False, allow_nan=False)+"\n"
    if a.out:
        a.out.write_text(payload)
    else:
        print(payload, end="")

if __name__ == "__main__":
    main()
