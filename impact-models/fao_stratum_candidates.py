"""Consume numeric national reference areas; estimate distinct pool scenarios only."""
import argparse,hashlib,json,math,unicodedata
from pathlib import Path
from fao_forest_carbon import HERE,VERSION,digest,number
from fao_reference_stock import open_registry,profile_result

POOLS=("belowground","deadwood","litter")
def norm(label):
    a=unicodedata.normalize("NFKD",label)
    return " ".join("".join(x for x in a if not unicodedata.combining(x)).casefold().split())
def check_partition(r,area):
    reported=number(r["area_ha"],"map geometry area")
    if not math.isclose(reported,area,rel_tol=0,abs_tol=.0001):
        raise ValueError("Map area mismatch")
    area=reported
    classes=r["class_area_ha"]
    if not isinstance(classes,dict):raise ValueError("Missing class areas")
    for k,v in classes.items():
        if not isinstance(k,str) or not k.strip():raise ValueError("Invalid class label")
        number(v,"class area")
    covered=number(r["classified_ha"],"classified area")
    tol=max(.0001,area*1e-6)
    if abs(sum(classes.values())-covered)>tol:raise ValueError("Class sum mismatch")
    s=covered+sum(number(r[k],k) for k in ("ambiguous_ha","unlabelled_ha","uncovered_ha"))
    if abs(s-area)>tol:raise ValueError("Invalid partition")
    pct=number(r["coverage_pct"],"coverage",0,100)
    if not math.isclose(pct,min(100.,covered/area*100),abs_tol=1e-6):raise ValueError("Invalid coverage")
    return classes

def evaluate(raw,validation_raw,territory_id=None,shared_db=None):
    a=json.loads(raw);v=json.loads(validation_raw)
    if a.get("schema")!="deltax.forest-reference-strata/1" or a.get("area_crs")!="EPSG:6933":
        raise ValueError("Unrecognized provider reference schema")
    if digest(a["master_sha256"])!=digest(v["master_sha256"]) or v["scope_errors"]:
        raise ValueError("Unreconciled master")
    master={}
    for row in v["rows"]:
        k=row["territory_id"];q=(digest(row["geometry_sha256"]),number(row["area_ha"],"master area"))
        if k in master and master[k]!=q:raise ValueError("Conflicting spatial reference")
        master[k]=q
    c,factor=open_registry(shared_db)
    result={}
    try:
        c.executescript((HERE/"fao_stratum_candidates.sql").read_text())
        for tid,t in a["territories"].items():
            if territory_id is not None and territory_id!=tid:continue
            if tid not in master or digest(t["geometry_sha256"])!=master[tid][0]:raise ValueError("Canonical geometry mismatch")
            area=master[tid][1]
            lc=t["land_cover"];zc=t["ecological_zone"]; source=t["land_cover_source"]
            if source not in ({"marn":("SV",),"panama_2021":("PA",)}):
                if source is not None:raise ValueError("Unknown land cover source")
            elif t["country"]!=({"marn":"SV","panama_2021":"PA"}[source]):raise ValueError("Country/source mismatch")
            land=check_partition(lc,area);zones=check_partition(zc,area)
            exact_area=lc["area_ha"]
            estimates={p:{"reference_area_ha":0.,"conditional_co2_stock_t":None} for p in POOLS}
            mapped=[];unmapped={}
            for label,ha in sorted(land.items()):
                if not ha:continue
                row=c.execute("SELECT profile_id,rationale FROM forest_reference_stratum_crosswalk WHERE source_id=? AND normalized_label=? AND version=?",(source,norm(label),VERSION)).fetchone()
                if row is None:
                    unmapped[label]=ha;continue
                ref=profile_result(c,factor,row["profile_id"],ha)
                if ref["country"]!=t["country"]:raise ValueError("Cross-country density mismatch")
                mapped.append({"source_label":label,"area_ha":ha,"profile_id":row["profile_id"],"inventory_period":ref["source_period"],
                              "rationale":row["rationale"],"source_id":ref["source_id"],
                              "pools":{p:ref["pools"][p] for p in POOLS}})
                for p in POOLS:
                    pool=ref["pools"][p]
                    if pool["status"]=="reference":
                        d=estimates[p];d["reference_area_ha"]+=ha
                        d["conditional_co2_stock_t"]=(d["conditional_co2_stock_t"] or 0.)+pool["scenario_co2_stock_t"]
            for p,d in estimates.items():
                d["unestimated_area_ha"]=max(0,exact_area-d["reference_area_ha"])
                d["operational_territorial_co2_stock_t"]=None
            # Ecozone factor candidates do not assign forest origin or AGB class.
            # The provider publishes margins only, not joint land-cover/zone/biomass support.
            geo=[]
            for label,ha in sorted(zones.items()):
                k=c.execute("SELECT zone FROM forest_reference_ecozone_crosswalk WHERE label=?",(norm(label),)).fetchone()
                if k:
                    factors=[dict(x) for x in c.execute("SELECT factor_id,origin,agb_class,ratio FROM forest_reference_root_factors WHERE ecological_zone=? AND version=? ORDER BY factor_id",(k["zone"],VERSION))]
                    geo.append({"source_label":label,"area_ha":ha,"zone":k["zone"],"candidate_root_factors":factors,
                                "selected_model":None,"reason":"Independent zone margin; joint forest origin and stratum AGB missing."})
            result[tid]={"name":t["name"],"country":t["country"],"geometry_sha256":t["geometry_sha256"],"master_area_ha":area,"map_geometry_area_ha":exact_area,
                         "land_cover_source":source,"land_cover_reference_year":a["sources"].get(source,{}).get("reference_year"),
                         "land_cover_classified_ha":lc["classified_ha"],"mapped_inventory_area_ha":sum(x["area_ha"] for x in mapped),
                         "mapped_reference_classes":mapped,"unmapped_classes":unmapped,"ecozone_reference_year":a["sources"]["gez"].get("reference_year"),
                         "ecozone_classified_ha":zc["classified_ha"],"ecozone_candidates":geo,"pools":estimates,
                         "operational_five_pool_total":None,"annual_removal":None}
    finally:c.close()
    if territory_id and not result:raise ValueError("Unknown territory ID")
    return {"schema":"deltax.forest-stratum-candidates/1","source_repository":"DeltaX-EarthEngine","source_path":"data/forest-reference/territories.json",
           "source_sha256":hashlib.sha256(raw).hexdigest(),"source_git_blob_sha1":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest(),
           "master_sha256":a["master_sha256"],"territories_checked":len(result),
           "territories_with_landcover":sum(t["land_cover_classified_ha"]>0 for t in result.values()),
           "territories_with_profile_candidates":sum(t["mapped_inventory_area_ha"]>0 for t in result.values()),
           "territories_with_ecozone_candidates":sum(bool(t["ecozone_candidates"]) for t in result.values()),
           "territories_with_pool_scenarios":{p:sum(t["pools"][p]["conditional_co2_stock_t"] is not None for t in result.values()) for p in POOLS},
           "operational_five_pool_totals":0,"selected_root_models":0,"credit_certification":False,
           "caution":"Reference scenarios using mapped class areas and national mean densities from separate periods. No automatic extrapolation, no current or annual stock, no capture; do not add to ESA or SoilGrids.",
           "territories":result}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--archive",type=Path,required=True);p.add_argument("--spatial-validation",type=Path,required=True)
    p.add_argument("--territory");p.add_argument("--shared-db",type=Path);p.add_argument("--out",type=Path)
    a=p.parse_args();r=evaluate(a.archive.read_bytes(),a.spatial_validation.read_bytes(),a.territory,a.shared_db)
    j=json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
    if a.out:a.out.write_text(j)
    else:print(j,end="")
if __name__=="__main__":main()
