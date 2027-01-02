"""Root sensitivity on existing MRV GEDI shots. Density comparisons, never area totals."""
import argparse,hashlib,json,statistics,math
from collections import defaultdict
from datetime import date
from pathlib import Path
from fao_forest_carbon import digest,number,registry
from fao_reference_stock import open_registry,root_reference_cases,cairns

def stats(a):
    return {"n":len(a),"mean":statistics.mean(a),"median":statistics.median(a),"min":min(a),"max":max(a)}
def evaluate(raw,spatial_raw,strata_raw=None,shared_db=None):
    a=json.loads(raw);v=json.loads(spatial_raw)
    if a.get("schema")!="deltax.gedi-biomass/1" or a.get("product")!="NASA GEDI L4A version 2.1" or a.get("doi")!="https://doi.org/10.3334/ORNLDAAC/2056":
        raise ValueError("Unexpected GEDI product")
    if a.get("footprint_columns")!=["date","lon","lat","biomass_t_ha","se_t_ha","beam","shot"]:raise ValueError("GEDI column mismatch")
    if v["scope_errors"]:raise ValueError("Unreconciled spatial support")
    master={}
    for r in v["rows"]:
        tid=r["territory_id"];key=(digest(r["geometry_sha256"]),number(r["area_ha"],"area"))
        if tid in master and master[tid]!=key:raise ValueError("Conflicting master")
        master[tid]=key
    strata=json.loads(strata_raw) if strata_raw else None
    if strata is not None and (strata.get("schema")!="deltax.forest-stratum-candidates/1" or strata.get("master_sha256")!=v["master_sha256"]):raise ValueError("Stratum master mismatch")
    con,factor=open_registry(shared_db);c,_=registry(shared_db);cf=c["fao_living_cf"]
    result={}
    try:
        for tid,t in a["territories"].items():
            if tid not in master or digest(t["geometry_sha256"])!=master[tid][0]:raise ValueError("GEDI geometry mismatch")
            q=strata["territories"].get(tid) if strata else None
            if q and q["geometry_sha256"]!=t["geometry_sha256"]:raise ValueError("Stratum geometry mismatch")
            # Only fully covered recognized ecozones can narrow the candidate
            # menu; historical zone is not a verified current forest origin.
            zones=None
            if q:
                z=q["ecozone_candidates"]
                if z and math.isclose(sum(r["area_ha"] for r in z),master[tid][1],rel_tol=0,abs_tol=max(.0001,master[tid][1]*1e-6)):
                    zones={r["zone"] for r in z}
            seen=set();years=defaultdict(list)
            for row in t.get("footprints",[]):
                if len(row)!=7:raise ValueError("Wrong footprint shape")
                dt,lon,lat,agb,se,beam,shot=row
                y=date.fromisoformat(dt).year;number(lon,"longitude",-180,180);number(lat,"latitude",-90,90)
                number(agb,"AGBD");number(se,"AGBD model SE")
                if not beam or not shot or (beam,shot) in seen:raise ValueError("Invalid/duplicate shot")
                seen.add((beam,shot))
                candidates=root_reference_cases(con,factor,agb,1,cf)["cases"]
                cases={k:pr["belowground_co2_stock_t"] for k,pr in candidates.items() if zones is None or k.split("/")[0] in zones}
                # Cairns equation in the Panama INFC; per-footprint density scenario only.
                if q and q.get("country")=="PA":cases["cairns_panama"]=cairns(con,factor,agb,1,cf)["belowground_co2_stock_t"]
                years[y].append((agb,se,dt,cases))
            if len(seen)!=t["footprints_count"]:raise ValueError("GEDI footprint count mismatch")
            def summarize(rows):
                acc=defaultdict(list)
                for _,_,_,cases in rows:
                    for k,value in cases.items():acc[k].append(value)
                return {"n":len(rows),"unique_dates":len({x[2] for x in rows}),
                        "agb_dry_t_ha":stats([x[0] for x in rows]),"mean_source_agbd_se_t_ha":statistics.mean(x[1] for x in rows),
                        "root_scenario_tCO2_ha":{k:stats(x) for k,x in sorted(acc.items())}}
            allrows=[r for rows in years.values() for r in rows]
            result[tid]={"geometry_sha256":t["geometry_sha256"],"footprint_count":len(seen),
                        "first_date":min((r[2] for r in allrows),default=None),"last_date":max((r[2] for r in allrows),default=None),
                        "historical_zone_filter":None if zones is None else sorted(zones),"all_dates_sample_summary":summarize(allrows) if allrows else None,
                        "sample_years":{str(y):summarize(rs) for y,rs in sorted(years.items())},
                        "selected_model":None,"territorial_root_stock_tCO2":None}
    finally:con.close()
    return {"schema":"deltax.gedi-root-reference/1","source_repository":"DeltaX-MRV","source_path":"data/gedi-biomass/territories.json",
            "source_sha256":hashlib.sha256(raw).hexdigest(),"source_git_blob_sha1":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest(),
            "source_updated_at":a["updated_at"],"source_product":a["product"],"source_doi":a["doi"],
            "master_sha256":v["master_sha256"],"strata_sha256":hashlib.sha256(strata_raw).hexdigest() if strata_raw else None,
            "root_carbon_fraction_scenario":cf,"unit":"tCO2/ha","territories":result,"territories_with_samples":sum(r["footprint_count"]>0 for r in result.values()),
            "footprints_checked":sum(r["footprint_count"] for r in result.values()),"selected_models":0,
            "scenario_evaluations":sum(sum(x["n"] for x in r["all_dates_sample_summary"]["root_scenario_tCO2_ha"].values()) for r in result.values() if r["all_dates_sample_summary"]),
            "caution":"GEDI AGBD model predictions at sampled footprints. Conditional root density only; unknown forest origin and model applicability. Sample averages not area-weighted, no annual flux, no total, no joint error interval. Do not aggregate across overlapping territories."}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--gedi",type=Path,required=True);p.add_argument("--spatial-validation",type=Path,required=True);p.add_argument("--strata",type=Path);p.add_argument("--shared-db",type=Path);p.add_argument("--out",type=Path)
    a=p.parse_args();r=evaluate(a.gedi.read_bytes(),a.spatial_validation.read_bytes(),a.strata.read_bytes() if a.strata else None,a.shared_db)
    j=json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
    if a.out:a.out.write_text(j)
    else:print(j,end="")
if __name__=="__main__":main()
