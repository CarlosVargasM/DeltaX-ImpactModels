"""Run the official EX-ACT ValueChain component from pinned local source.
No data retrieval; caller supplies validated scenario inputs. Outputs are in the
native factor × quantity unit, not automatically converted to tCO2e.
"""
import argparse
import hashlib
import importlib
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
EVIDENCE = json.loads((HERE / "exact-value-chain-smoke.json").read_text())
DEFAULT_MATH = HERE.parent / "upstream/ex-act/djangoexact/math_model/no_time_dependency_final"

def check_source(source):
    source = Path(source).resolve()
    for name, expected in EVIDENCE["source_blobs"].items():
        b = (source / name).read_bytes()
        actual = hashlib.sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest()
        if actual != expected:
            raise ValueError(f"Source hash mismatch: {name}")
    return source

def run_value_chain(inputs, source=DEFAULT_MATH):
    source = check_source(source)
    allowed = {"implementation_time", "capitalization_time", "rate_type", "delay",
               "emission_factor_start_default", "emission_factor_end_default",
               "emission_factor_start_tier_2", "emission_factor_end_tier_2",
               "input_quantity_start", "input_quantity_end", "activity_type"}
    required = allowed - {"emission_factor_start_tier_2", "emission_factor_end_tier_2"}
    if set(inputs) - allowed or required - set(inputs):
        raise ValueError("Unexpected or missing ValueChain inputs")
    for name in ("implementation_time", "capitalization_time", "delay"):
        if type(inputs[name]) is not int or inputs[name] < 0:
            raise ValueError(f"Invalid {name}")
    if inputs["implementation_time"] < 1:
        raise ValueError("Implementation duration must be positive")
    if inputs["rate_type"] not in ("linear", "immediate", "exponential"):
        raise ValueError("Invalid native rate type")
    for name in allowed - {"implementation_time", "capitalization_time", "delay",
                           "rate_type", "activity_type"}:
        if name not in inputs or inputs[name] is None and name.endswith("tier_2"):
            continue
        v = inputs[name]
        if isinstance(v, bool) or not isinstance(v, (int,float)) or not math.isfinite(v) or v < 0:
            raise ValueError(f"Invalid {name}")
    if inputs["activity_type"] not in ("CO2_EQUIVALENT_VC", "ROADS", "ELECTRICITY",
        "FUEL", "SOLID_CONSUMPTION", "NEW_IRRIGATION", "PACKAGING", "TRANSPORT",
        "STORAGE", "PROCESSING"):
        raise ValueError("Activity not in the DeltaX ValueChain adapter scope")
    # Namespace package import from the actual verified upstream files.
    sys.path.insert(0, str(source.parent))
    try:
        name = source.name
        vc = importlib.import_module(name + ".value_chains")
        gas = importlib.import_module(name + ".ghg_emissions_classes")
        # Refuse accidentally reusing another module path with the same name.
        if Path(vc.__file__).resolve() != source / "value_chains.py":
            raise ValueError("Unexpected loaded module path")
        kwargs = dict(inputs, activity_type=gas.ActivityTypes[inputs["activity_type"]])
        model = vc.ValueChain(**kwargs)
        model.calculate_emissions()
        outputs = [float(e.value) for emission_set in model.result.yearly_emissions_by_sector_by_gas
                   for e in emission_set.emissions]
        if len(outputs) != inputs["implementation_time"] + inputs["capitalization_time"] + inputs["delay"] or not all(map(math.isfinite, outputs)):
            raise ValueError("Unexpected native output")
        return {"model":"ex-act", "commit":EVIDENCE["commit"], "component":"ValueChain",
                "annual_native_outputs":outputs, "total_native_output":sum(outputs),
                "status":"component_output_requires_unit_and_evidence_validation",
                "credit_certification":False}
    finally:
        sys.path.remove(str(source.parent))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_MATH)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--self-test", action="store_true")
    args=parser.parse_args()
    if bool(args.input) == args.self_test:
        parser.error("Select --input OR --self-test")
    inputs=EVIDENCE["inputs"] if args.self_test else json.loads(args.input.read_text())
    result=run_value_chain(inputs, args.source)
    if args.self_test:
        assert result["annual_native_outputs"]==EVIDENCE["annual_native_outputs"]
        assert result["total_native_output"]==EVIDENCE["total_native_output"]
        result["status"]="synthetic_smoke_passed"
    print(json.dumps(result, indent=2))
if __name__=="__main__":
    main()
