"""Read the existing EarthEngine numeric SoilGrids archive, never fetch or duplicate it."""
import argparse
import hashlib
import json
from pathlib import Path
from fao_forest_carbon import registry, number
from fao_forest_recipes import soil_density

def evaluate_archive(raw, depth_cm=30, territory_id=None, shared_db=None):
    a=json.loads(raw)
    if a.get("schema")!=1 or not a.get("source","").startswith("ISRIC SoilGrids"):
        raise ValueError("Unrecognized shared SoilGrids archive")
    if a["properties"]["soc"]["unit"]!="g/kg" or a["properties"]["bdod"]["unit"]!="kg/dm3":
        raise ValueError("Archive must provide decoded SOC and bulk density units")
    idx=a["statistics"].index("mean")
    intervals=[tuple(map(int,x.split("-"))) for x in a["depths_cm"]]
    if depth_cm not in [b for _,b in intervals]:
        raise ValueError("Depth must end at an existing archive layer boundary")
    chosen=[(i,t,b) for i,(t,b) in enumerate(intervals) if b<=depth_cm]
    if not chosen or chosen[0][1]!=0 or any(x[2]!=y[1] for x,y in zip(chosen,chosen[1:])):
        raise ValueError("Archive layers must be continuous")
    c,_=registry(shared_db)
    factor=c["co2_molecular_mass"]/c["c_molecular_mass"]
    result=[]
    for entity in a["territories"]:
        if territory_id is not None and entity["id"]!=territory_id:
            continue
        r={k:entity.get(k) for k in ("id","name","country","latitude","longitude","coordinate_status")}
        r.update(source_status=entity["status"],status="unavailable",soil_carbon_t_ha=None,soil_co2_stock_t_ha=None,
                 territory_carbon_t=None,territory_co2_stock_t=None,spatial_support="single_reference_point_250m_prediction",
                 temporal_support="static_soilgrids_prediction_not_an_annual_observation",depth_cm=depth_cm,layers=[])
        if entity["status"]!="available":
            result.append(r)
            continue
        values=entity.get("values",{})
        layers=[]
        for i,t,b in chosen:
            try:
                soc=values["soc"][i][idx]
                rho=values["bdod"][i][idx]
            except (KeyError,IndexError,TypeError):
                break
            if soc is None or rho is None:
                break
            # Unit metadata is decoded by EarthEngine. No extra division by its source divisor.
            cf=None
            if "cfvo" in values:
                unit=a["properties"]["cfvo"]["unit"]
                raw_cf=values["cfvo"][i][idx]
                if raw_cf is not None:
                    if unit in ("%","vol%"):
                        cf=number(raw_cf,"cfvo vol%",0,100)/100
                    elif unit=="fraction":
                        cf=number(raw_cf,"cfvo fraction",0,1)
                    else:
                        raise ValueError("Unsupported decoded cfvo unit")
            value=soil_density(soc,rho,b-t,c,cf)
            layers.append(dict(top_cm=t,bottom_cm=b,soc_g_kg=soc,bdod_kg_dm3=rho,
                               coarse_fragment_volume_fraction=cf,coarse_fragment_correction_applied=cf is not None,carbon_t_ha=value))
        if len(layers)==len(chosen):
            corrected=all(x["coarse_fragment_volume_fraction"] is not None for x in layers)
            # Do not mix correction methods for one profile. If any cfvo missing,
            # consistently report the full profile uncorrected.
            if not corrected:
                for l in layers:
                    l["coarse_fragment_correction_applied"]=False
                    l["carbon_t_ha"]=soil_density(l["soc_g_kg"],l["bdod_kg_dm3"],l["bottom_cm"]-l["top_cm"],c)
            value=sum(x["carbon_t_ha"] for x in layers)
            r.update(status="reference_point_corrected" if corrected else "reference_point_uncorrected",
                     soil_carbon_t_ha=value,soil_co2_stock_t_ha=value*factor,layers=layers,
                     coarse_fragment_corrected=corrected,interval=None,
                     interval_reason="Source marginal quantiles are not a joint stock prediction interval")
        result.append(r)
    if territory_id is not None and not result:
        raise ValueError("Unknown territory ID")
    return dict(schema="deltax.soilgrids-reference-point-carbon/1",source_repository="DeltaX-EarthEngine",
                source_path="data/soilgrids/territories.json",source_sha256=hashlib.sha256(raw).hexdigest(),
                source_git_blob_sha1=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest(),
                source=a["source"],source_doi=a["doi"],source_retrieved_at=a["retrieved_at"],source_license=a["license"],
                method="soilgrids_reference_point",depth_cm=depth_cm,
                total_points=len(result),estimated_points=sum(r["soil_carbon_t_ha"] is not None for r in result),
                corrected_points=sum(r["status"]=="reference_point_corrected" for r in result),
                territorial_totals_available=0,credit_certification=False,
                caution="Point model estimate; uncorrected profiles can overestimate stock. No polygon extrapolation or addition to ESA territorial totals.",
                territories=result)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--archive",type=Path)
    g.add_argument("--earthengine-root",type=Path)
    p.add_argument("--depth-cm",type=int,default=30)
    p.add_argument("--territory")
    p.add_argument("--shared-db",type=Path)
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    path=a.archive or a.earthengine_root/"data/soilgrids/territories.json"
    r=evaluate_archive(path.read_bytes(),a.depth_cm,a.territory,a.shared_db)
    encoded=json.dumps(r,indent=2,ensure_ascii=False)+"\n"
    if a.out:
        a.out.write_text(encoded)
    else:
        print(encoded,end="")
if __name__=="__main__":
    main()
