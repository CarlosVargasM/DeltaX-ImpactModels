"""Validate the adapter against all existing MRV ESA archive rows, without acquisition."""
import argparse
import hashlib
import json
from pathlib import Path
from fao_forest_carbon import calculate, esa_record, stock_difference

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--mrv-root",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    archive_bytes=(a.mrv_root/"data/esa-biomass/territories.json").read_bytes()
    master_bytes=(a.mrv_root/"engine/DeltaX-Master-Geometries.json").read_bytes()
    archive=json.loads(archive_bytes)
    master=json.loads(master_bytes)
    sha=hashlib.sha256(archive_bytes).hexdigest()
    rows=[]
    failed=[]
    for territory,item in archive["territories"].items():
        for source in item.get("years",[]):
            year=source["year"]
            try:
                r=calculate(esa_record(archive,master,territory,year,"DeltaX-MRV archive sha256:"+sha))
            except (ValueError,KeyError) as exc:
                failed.append({"territory_id":territory,"year":year,"reason":str(exc)})
                continue
            pool=r["pools"]["aboveground"]
            co2=pool["co2_stock_t"]
            difference=abs(co2-source["co2_t"]) if co2 is not None and source.get("co2_t") is not None else None
            # Source biomass and CO2 are rounded independently to 0.001 t.
            # This is arithmetic reconciliation, not field validation.
            rows.append({"territory_id":territory,"year":year,"geometry_sha256":r["geometry_sha256"],
                         "area_ha":r["area_ha"],"source_coverage_pct":source.get("coverage_pct"),
                         "aboveground_co2_stock_t":co2,"source_difference_t":difference,
                         "other_pools_available":r["available_pools"]-int(co2 is not None),
                         "status":"reconciled" if difference is not None and difference<=.002 else
                                  "arithmetic_mismatch" if difference is not None else "not_calculated"})
    def select(t,y):
        return calculate(esa_record(archive,master,t,y,"DeltaX-MRV archive sha256:"+sha))
    # Demonstration references a named current monitoring geometry; the algorithm has no fixed territory.
    report={"archive_sha256":sha,"master_sha256":hashlib.sha256(master_bytes).hexdigest(),
            "archive_territories":len(archive["territories"]),"rows_checked":len(rows),
            "reconciled":sum(r["status"]=="reconciled" for r in rows),
            "not_calculated":sum(r["status"]=="not_calculated" for r in rows),
            "arithmetic_mismatches":sum(r["status"]=="arithmetic_mismatch" for r in rows),
            "scope_errors":failed,"rows":rows,
            "interpretation":"Arithmetic reconciliation of archived satellite model estimates; no ground truth and no total forest stock.", 
            "demonstration":stock_difference(select("SV-05",2023),select("SV-05",2024)) if "SV-05" in archive["territories"] else None}
    a.out.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k!="rows"},ensure_ascii=False))
    if report["arithmetic_mismatches"]:
        raise SystemExit(1)

if __name__=="__main__":
    main()
