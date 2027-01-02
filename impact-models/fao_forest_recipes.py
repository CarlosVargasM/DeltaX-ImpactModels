"""Selected field recipes, adapted from FAO 2026 (CC BY 4.0).
See FAO-FOREST-CARBON.md for citation, adaptation notice and unit audit.
All density functions return t/ha unless otherwise indicated.
"""
import math
from fao_forest_carbon import number, fraction, text

def positive(x, key):
    x = number(x, key)
    if x == 0:
        raise ValueError(f"{key} must be positive")
    return x

def area_expansion(row):
    return positive(row.get("expansion_to_ha"), "expansion_to_ha")

def individual_kg(row, c):
    method = row.get("allometry")
    text(row.get("allometry_selection_reference"), "allometry_selection_reference")
    if method == "local_dry_biomass":
        return number(row.get("dry_biomass_kg"), "dry_biomass_kg")
    if method == "shrub_conti":
        cd = positive(row.get("mean_crown_diameter_m"), "mean_crown_diameter_m")
        h = positive(row.get("height_m"), "height_m")
        return math.exp(c["shrub_a"]+c["shrub_b"]*math.log(cd)+c["shrub_c"]*math.log(h))+c["shrub_d"]
    d = positive(row.get("dbh_cm"), "dbh_cm")
    if method == "tree_chave":
        rho = positive(row.get("wood_density_t_m3"), "wood_density_t_m3")
        h = positive(row.get("height_m"), "height_m")
        return c["chave_a"]*(rho*d*d*h)**c["chave_b"]
    if method == "palm_goodman":
        h = number(row.get("stem_height_m"), "stem_height_m", 1)
        dmf = fraction(row.get("dry_mass_fraction"), "dry_mass_fraction")
        return c["palm_a"]**4*dmf*d*d*h
    if method == "liana_schnitzer":
        return math.exp(c["liana_a"]+c["liana_b"]*math.log(d))
    if method == "bamboo_xayalath":
        return c["bamboo_a"]*d**c["bamboo_b"]
    raise ValueError("Unrecognized allometric model")

def inventory_density(rows, c):
    if not isinstance(rows, list):
        raise ValueError("Inventory rows must be a list; explicit empty sample means zero")
    return sum(individual_kg(r,c)*area_expansion(r)/c["kg_per_tonne"] for r in rows)

def carbon_fraction(row, c, default=None):
    if "carbon_fraction" in row:
        text(row.get("factor_reference"), "factor_reference")
        return fraction(row["carbon_fraction"], "carbon_fraction")
    if default is None:
        raise ValueError("Carbon fraction and reference needed")
    return c[default]

def decay_fraction(row, c):
    if "carbon_fraction" in row:
        return carbon_fraction(row,c)
    state=row.get("predominant_decay_class")
    if state == 1:
        return c["fao_living_cf"]
    if state in (2,3):
        return c["fao_deadwood_cf_intermediate"]
    if state in (4,5):
        return c["fao_deadwood_cf_advanced"]
    if row.get("kind") == "stumps" and state is None:
        return c["fao_deadwood_cf_intermediate"]
    raise ValueError("Predominant decay class or explicit carbon fraction needed")

def standing_reduction(d):
    # Lower inclusive; upper exclusive at repeated table boundaries.
    for bound, rate in [(10,.055),(20,.031),(30,.023),(40,.021),(50,.020)]:
        if d < bound:
            if d < 5:
                raise ValueError("FAO standing-dead table begins at 5 cm; supply local dry biomass")
            return rate
    return .019

def deadwood_density(components,c):
    if not isinstance(components,list):
        raise ValueError("Deadwood components missing")
    kinds={r.get("kind") for r in components}
    # Explicit zero measurements are possible; a missing component is not zero.
    required={"standing","dead_roots","fallen_coarse","fallen_fine_medium","stumps"}
    if kinds != required or len(components)!=len(required):
        raise ValueError("Deadwood requires each of five non-overlapping components exactly once")
    bykind={r["kind"]:r for r in components}
    details={}
    for kind in ("standing","dead_roots","fallen_coarse","fallen_fine_medium","stumps"):
        row=bykind[kind]
        text(row.get("source_reference"), "component source_reference")
        if "dry_biomass_t_ha" in row:
            dry=number(row["dry_biomass_t_ha"],"dry_biomass_t_ha")
        elif kind == "standing":
            dry=sum(number(x["live_equivalent_kg"],"live_equivalent_kg")*
                    (1-standing_reduction(number(x["dbh_cm"],"dbh_cm")))*
                    area_expansion(x)/c["kg_per_tonne"] for x in row["pieces"])
        elif kind == "dead_roots":
            text(row.get("root_ratio_reference"),"root_ratio_reference")
            dry=details["standing"]["dry_biomass_t_ha"]*number(row["root_to_shoot_ratio"],"root_to_shoot_ratio")
        elif kind == "fallen_coarse":
            dry=math.pi**2/(8*positive(row["transect_m"],"transect_m"))*sum(
                number(x["diameter_cm"],"diameter_cm")**2*number(x["decay_adjusted_density_t_m3"],"density") for x in row["pieces"])
        elif kind == "fallen_fine_medium":
            dry=sum(math.pi**2/(8*positive(x["transect_m"],"transect_m"))*
                number(x["count"],"count")*number(x["quadratic_mean_diameter_cm"],"quadratic_mean_diameter_cm")**2*
                number(x["density_t_m3"],"density") for x in row["categories"])
        else:
            dry=sum(math.pi*number(x["diameter_cm"],"diameter_cm")**2*number(x["height_m"],"height_m")*
                area_expansion(x)*number(x["decay_adjusted_density_t_m3"],"density")/40000 for x in row["pieces"])
        cf=decay_fraction(row,c)
        details[kind]={"dry_biomass_t_ha":dry,"carbon_t_ha":dry*cf,"carbon_fraction":cf}
    return sum(d["dry_biomass_t_ha"] for d in details.values()),sum(d["carbon_t_ha"] for d in details.values()),details

def litter_density(row,c):
    area=positive(row["sample_area_m2"],"sample_area_m2")
    depth=number(row["thickness_m"],"thickness_m")
    wet=number(row["wet_bulk_density_t_m3"],"wet_bulk_density_t_m3")
    moisture=fraction(row["wet_basis_moisture_fraction"],"wet_basis_moisture_fraction")
    # 1 g/cm3 == 1 t/m3. No extra division by 1000.
    return area*depth*wet*(1-moisture)*area_expansion(row)

def soil_density(soc_g_kg, bulk_density_t_m3, depth_cm, c, coarse_fraction=None):
    soc=number(soc_g_kg,"SOC g/kg",0,c["g_per_kg"])
    density=positive(bulk_density_t_m3,"bulk density")
    depth=positive(depth_cm,"depth_cm")
    correction=1 if coarse_fraction is None else 1-fraction(coarse_fraction,"coarse_fraction")
    return soc*density*depth*c["hectare_m2"]/c["cm_per_m"]/c["g_per_kg"]*correction

def organic_matter_density(layers,c):
    if not layers:
        raise ValueError("Soil layers missing")
    bottom=0
    total=0
    detail=[]
    for r in layers:
        top=number(r["top_cm"],"top_cm")
        end=number(r["bottom_cm"],"bottom_cm")
        if top != bottom or end<=top:
            raise ValueError("Soil layers must be continuous, beginning at zero")
        mo=number(r["organic_matter_g_kg"],"organic_matter_g_kg",0,c["g_per_kg"])
        rho=r.get("bulk_density_t_m3")
        if rho is None:
            pct=mo/10
            mineral=positive(r.get("mineral_density_t_m3",c["fao_mineral_density"]),"mineral density")
            rho=100/(pct/c["fao_organic_density"]+(100-pct)/mineral)
        cf=r.get("coarse_fragment_volume_fraction")
        value=soil_density(mo/c["fao_om_to_soc"],rho,end-top,c,cf)
        detail.append({"top_cm":top,"bottom_cm":end,"carbon_t_ha":value,"bulk_density_t_m3":rho,
                       "coarse_fragment_corrected":cf is not None})
        total+=value
        bottom=end
    return total,detail
