"""Convert shared EarthEngine direct OCS polygon results; never acquire soil data here."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from fao_forest_carbon import digest, number, registry

def evaluate(raw, spatial_validation_raw, territory_id=None, shared_db=None):
    a=json.loads(raw)
    if (a.get("schema"),a.get("layer"),a.get("unit"),a.get("depth_cm"),a.get("temporal_scope")) != (
        "deltax.soilgrids-ocs-polygons/1","ocs_0-30cm_mean","tC/ha",30,"static_soil_prediction_not_annual"):
        raise ValueError("Unexpected OCS layer, unit, depth or temporal support")
    if a.get("source")!="ISRIC SoilGrids 2.0 OCS" or a.get("source_doi")!="10.5194/soil-7-217-2021":
        raise ValueError("Unexpected OCS provenance")
    v=json.loads(spatial_validation_raw)
    if digest(a["master_sha256"])!=digest(v["master_sha256"]) or v["scope_errors"]:
        raise ValueError("Master not reconciled")
    master={}
    for r in v["rows"]:
        key=r["territory_id"]
        item=(digest(r["geometry_sha256"]),number(r["area_ha"],"master area"))
        if key in master and master[key]!=item:
            raise ValueError("Conflicting canonical geometry")
        master[key]=item
    c,_=registry(shared_db)
    factor=c["co2_molecular_mass"]/c["c_molecular_mass"]
    out={}
    for tid,t in a["territories"].items():
        if territory_id is not None and tid!=territory_id: continue
        ha=number(t["geometry_area_ha"],"territory area")
        if not ha or tid not in master or master[tid][0]!=digest(t["geometry_sha256"]) or not math.isclose(ha,master[tid][1],rel_tol=0,abs_tol=.0001):
            raise ValueError(f"Canonical geometry mismatch: {tid}")
        covered=number(t["covered_ha"],"covered area")
        cov=number(t["coverage_pct"],"coverage",0,100)
        tol=max(1e-4,ha*1e-6)
        if covered>ha+tol or not math.isclose(cov,100*min(covered,ha)/ha,abs_tol=1e-6):
            raise ValueError("Inconsistent coverage")
        expected="complete_modelled" if covered>0 and abs(covered-ha)<=tol else "partial_modelled" if covered else "unavailable"
        if t["status"]!=expected: raise ValueError("Inconsistent status")
        stock=t["covered_soil_tC"]; density=t["covered_mean_tC_ha"]; full=t["territorial_soil_tC"]
        if not covered:
            if any(x is not None for x in (stock,density,full)): raise ValueError("Unavailable stock must be null")
        else:
            stock=number(stock,"covered stock")
            density=number(density,"covered stock density")
            if not math.isclose(stock,density*covered,rel_tol=1e-9,abs_tol=1e-9):
                raise ValueError("Inconsistent density/stock")
            if expected=="complete_modelled":
                if not math.isclose(number(full,"territorial stock"),stock,rel_tol=1e-9,abs_tol=1e-9):
                    raise ValueError("Inconsistent full stock")
            elif full is not None: raise ValueError("Do not extrapolate missing coverage")
        out[tid]={"name":t["name"],"geometry_sha256":t["geometry_sha256"],"geometry_area_ha":ha,
            "covered_ha":covered,"coverage_pct":cov,"status":expected,
            "covered_soil_carbon_t":stock,"covered_soil_co2_stock_t":None if stock is None else stock*factor,
            "covered_co2_stock_t_ha":None if density is None else density*factor,
            "territorial_soil_co2_stock_t":None if full is None else full*factor,
            "period":None,"annual_flux":None,"complete_five_pool_total":None}
    if territory_id is not None and not out: raise ValueError("Unknown territory ID")
    return {"schema":"deltax.soil-polygon-carbon/1","source_repository":"DeltaX-EarthEngine",
        "source_path":"data/soilgrids/ocs-territories.json","source_sha256":hashlib.sha256(raw).hexdigest(),
        "source_git_blob_sha1":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest(),
        "spatial_validation_sha256":hashlib.sha256(spatial_validation_raw).hexdigest(),
        "master_sha256":a["master_sha256"],"soil_source":a["source"],"source_url":a["source_url"],
        "source_doi":a["source_doi"],"source_license":a["source_license"],"source_retrieved_at":a["retrieved_at"],
        "depth_cm":30,"native_resolution_m":a["native_resolution_m"],"method":"direct_OCS_area_weighted",
        "temporal_scope":a["temporal_scope"],"uncertainty":a["uncertainty"],"credit_certification":False,
        "territories_evaluated":len(out),"complete_modelled":sum(x["status"]=="complete_modelled" for x in out.values()),
        "partial_modelled":sum(x["status"]=="partial_modelled" for x in out.values()),
        "unavailable":sum(x["status"]=="unavailable" for x in out.values()),
        "caution":"Static model prediction; not annual, not field measured or capture. Never add to dated ESA stock without compatible time support. No extrapolation or second fragment correction.",
        "territories":out}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--archive",type=Path)
    g.add_argument("--earthengine-root",type=Path)
    p.add_argument("--spatial-validation",type=Path,required=True)
    p.add_argument("--territory")
    p.add_argument("--shared-db",type=Path)
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    path=a.archive or a.earthengine_root/"data/soilgrids/ocs-territories.json"
    result=evaluate(path.read_bytes(),a.spatial_validation.read_bytes(),a.territory,a.shared_db)
    data=json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
    if a.out: a.out.write_text(data)
    else: print(data,end="")
if __name__=="__main__": main()
