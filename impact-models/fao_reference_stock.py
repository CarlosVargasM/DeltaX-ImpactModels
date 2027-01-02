"""Explicit institutional reference/scenario calculator.
Keep separate from observed/territorial accounting. Reuse shared SQL; no source downloads.
"""
import argparse
import hashlib
import json
import math
import sqlite3
from pathlib import Path
from fao_forest_carbon import HERE, VERSION, registry, number, text, POOLS

def open_registry(db=None):
    c,_=registry(db)
    con=sqlite3.connect(str(db) if db is not None else ":memory:")
    con.row_factory=sqlite3.Row
    con.executescript((HERE/"fao_reference_stock.sql").read_text())
    factor=c["co2_molecular_mass"]/c["c_molecular_mass"]
    return con,factor

def profile_result(con, factor, profile_id, area_ha=1):
    """Area is a caller-supplied scenario, not inferred land-cover area."""
    area=number(area_ha,"area_ha")
    if area<=0:
        raise ValueError("Area must be positive")
    r=con.execute("""SELECT p.*,s.institution,s.url,s.reference_period,s.source_scope
        FROM forest_reference_profiles p JOIN forest_reference_sources s USING(source_id)
        WHERE p.profile_id=? AND p.version=?""",(profile_id,VERSION)).fetchone()
    if not r:
        raise ValueError("Unknown reference profile")
    r=dict(r)
    scale=1/factor if r["unit"]=="tCO2/ha" else 1
    pools={"aboveground":r["woody"],"belowground":r["roots"],"deadwood":r["deadwood"],"litter":r["litter"],"soil":r["soil"]}
    if pools["aboveground"] is not None and r["herbaceous"] is not None:
        pools["aboveground"]+=r["herbaceous"]
    derived={}
    for p,v in pools.items():
        partial=p=="deadwood" and r["country"]=="PE" and v is not None
        derived[p]={"status":"unavailable" if v is None else "reference_partial_component" if partial else "reference",
                    "source_density":v,"source_unit":r["unit"],"density_tC_ha":None if v is None else v*scale,
                    "scenario_carbon_t":None if v is None else v*scale*area,
                    "scenario_co2_stock_t":None if v is None else v*scale*area*factor}
        if p=="soil":
            derived[p]["depth_cm"]=r["soil_depth_cm"]
    present=[p for p in derived.values() if p["scenario_carbon_t"] is not None]
    complete=all(p["status"]=="reference" for p in derived.values())
    total=sum(p["scenario_carbon_t"] for p in present) if present else None
    return dict(schema="deltax.reference-carbon/1",status="conditional_reference_scenario",profile_id=profile_id,
        country=r["country"],stratum=r["stratum"],source_id=r["source_id"],source_url=r["url"],source_locator=r["locator"],
        source_period=r["reference_period"],source_scope=r["source_scope"],notes=r["notes"],
        area_ha_assumed=area,pools=derived,all_five_reference_pools=complete,
        scenario_subtotal_carbon_t=total,scenario_subtotal_co2_t=None if total is None else total*factor,
        scenario_complete_co2_t=total*factor if complete else None,
        source_published_total_density=r["source_total"],source_published_total_unit=r["unit"],
        source_published_total_used=False,territorial_observation=False,credit_certification=False,
        operational_territorial_total=None,stock_not_capture=True)

def root_reference_cases(con, factor, agb_t, area_ha, carbon_fraction, *, region="tropical_americas"):
    """Candidate model results conditional on homogeneous actual forest stratum.
    No automatic class assignment from crop, location or a mean ESA pixel.
    """
    agb=number(agb_t,"woody dry biomass")
    area=number(area_ha,"area")
    if area==0:
        raise ValueError("Empty support")
    cf=number(carbon_fraction,"carbon fraction",0,1)
    density=agb/area
    band="le125" if density<=125 else "gt125"
    results={}
    if region=="tropical_americas":
        roots=con.execute("SELECT * FROM forest_reference_root_factors WHERE version=? AND agb_class=? ORDER BY factor_id",(VERSION,band))
        for row in roots:
            key=row["ecological_zone"]+"/"+row["origin"]
            ratio=row["ratio"]
            results[key]={"factor_id":row["factor_id"],"ratio":ratio,"factor_uncertainty":row["uncertainty"],
                          "factor_uncertainty_type":row["uncertainty_type"],"belowground_dry_t":agb*ratio,
                          "belowground_co2_stock_t":agb*ratio*cf*factor,
                          "source_id":row["source_id"]}
    elif region is not None:
        raise ValueError("No registered IPCC root-factor domain")
    return {"biomass_class":band,"cases":results}

def cairns(con, factor, agb_t, area_ha, carbon_fraction):
    """Panama INFC equation 7; nonlinear, evaluate per homogeneous analysis unit."""
    agb=number(agb_t,"AGB")
    area=number(area_ha,"area")
    if area==0:
        raise ValueError("Empty support")
    cf=number(carbon_fraction,"carbon fraction",0,1)
    coeff=dict((r["parameter"],r["value"]) for r in con.execute(
        "SELECT parameter,value FROM forest_reference_model_parameters WHERE model_id='cairns_panama' AND version=?",(VERSION,)))
    value=0 if agb==0 else math.exp(coeff["intercept"]+coeff["slope"]*math.log(agb/area))*area
    return {"belowground_dry_t":value,"belowground_co2_stock_t":value*cf*factor,
            "source_id":"pa_infc_2021","source_locator":"eq.7 p.54",
            "note":"Homogeneous-unit approximation, not cellwise sum or measured roots"}

def dom_reference_cases(con, factor):
    result={}
    for r in con.execute("SELECT * FROM forest_reference_dom_factors WHERE version=? ORDER BY zone,pool",(VERSION,)):
        result.setdefault(r["zone"],{})[r["pool"]]={"density_tC_ha":r["mean_tc_ha"],"density_tCO2_ha":r["mean_tc_ha"]*factor,
          "observed_source_min_tC_ha":r["min_tc_ha"],"observed_source_max_tC_ha":r["max_tc_ha"],"source_id":r["source_id"]}
    return result

def archive_scenarios(con,factor,archive_raw,validation_raw):
    """Use previously reconciled archive (matching byte hash and scope).
    All model outputs are hypothetical forest-stratum comparisons, never selected
    or promoted to the operational five-pool total.
    """
    archive=json.loads(archive_raw)
    validation=json.loads(validation_raw)
    sha=hashlib.sha256(archive_raw).hexdigest()
    if sha!=validation["archive_sha256"] or validation["scope_errors"] or validation["arithmetic_mismatches"]:
        raise ValueError("Archive not reconciled against master")
    confirmed={(r["territory_id"],r["year"]):r for r in validation["rows"]}
    rows=[]
    for tid, item in archive["territories"].items():
        area=number(item["area_ha"],"area_ha")
        for row in item["years"]:
            y=row["year"]; v=confirmed.get((tid,y))
            if not v or v["status"]!="reconciled" or v["geometry_sha256"]!=item["geometry_sha256"] or v["area_ha"]!=area:
                raise ValueError("Missing or mismatched reconciled source row")
            if row["status"]!="calculated" or row["coverage_pct"]!=100:
                continue
            agb=number(row["biomass_t"],"AGB")
            cf=number(archive["carbon_fraction"],"carbon fraction",0,1)
            r=root_reference_cases(con,factor,agb,area,cf)
            cases={k:round(x["belowground_co2_stock_t"],6) for k,x in r["cases"].items()}
            # Source relates roots to forest AGB density, not mixed entire-territory AGB.
            rows.append({"territory_id":tid,"year":y,"geometry_sha256":item["geometry_sha256"],
              "area_ha":area,"agb_class_assuming_homogeneous_forest":r["biomass_class"],
              "root_reference_tCO2_cases":cases,
              "cairns_panama_tCO2_case":round(cairns(con,factor,agb,area,cf)["belowground_co2_stock_t"],6),
              "selected_model":None,"operational_belowground_tCO2":None})
    return dict(schema="deltax.root-sensitivity/1",status="hypothetical_forest_stratum_sensitivity",
        archive_sha256=sha,master_sha256=validation["master_sha256"],source_product=archive["source"],
        source_doi=archive["doi"],input_archive_territories=len(archive["territories"]),rows_calculated=len(rows),
        selected_model_count=0,credit_certification=False,stock_not_capture=True,
        caveat="ESA area-mean woody biomass is not class-specific; hypothetical entire area homogeneous. No assignment, no temporal or spatial extrapolation of measured roots, no joint uncertainty.",
        factor_catalog=[dict(r) for r in con.execute("SELECT * FROM forest_reference_root_factors WHERE version=?",(VERSION,))],
        rows=rows)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--profile")
    mode.add_argument("--all-profiles",action="store_true")
    mode.add_argument("--esa-archive",type=Path)
    p.add_argument("--validation",type=Path)
    p.add_argument("--area-ha",type=float,default=1)
    p.add_argument("--shared-db",type=Path)
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    con,factor=open_registry(a.shared_db)
    try:
        if a.profile:
            result=profile_result(con,factor,a.profile,a.area_ha)
        elif a.all_profiles:
            ids=[r[0] for r in con.execute("SELECT profile_id FROM forest_reference_profiles WHERE version=? ORDER BY profile_id",(VERSION,))]
            result={"schema":"deltax.reference-profiles/1","profiles":[profile_result(con,factor,i,a.area_ha) for i in ids],
                    "ipcc_dom_reference":dom_reference_cases(con,factor)}
        else:
            if not a.validation:
                p.error("--validation required")
            result=archive_scenarios(con,factor,a.esa_archive.read_bytes(),a.validation.read_bytes())
    finally:
        con.close()
    s=json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
    if a.out:
        a.out.write_text(s)
    else:
        print(s,end="")
if __name__=="__main__":
    main()
