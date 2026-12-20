"""Use the pinned official CAVA Python time-series routine on existing archive cells.

This is observational/reference-cell analysis, not a CAVA projection or farm-wide
measurement. No data retrieval; reads exactly two SHA-256-verified local CSVs.
"""
import argparse
import csv
from datetime import date, timedelta
import hashlib
import json
import math
import os
from pathlib import Path
import statistics
import sys

HERE = Path(__file__).resolve().parent
PIN = json.loads((HERE / "archive-sv05-pin.json").read_text())
VARIABLES = {"T2M": ("tas", "degC"), "T2M_MAX": ("tasmax", "degC"),
             "T2M_MIN": ("tasmin", "degC"), "PRECTOTCORR": ("pr", "mm/day")}

def read_archive(root, spec):
    path = root / spec["file"]
    contents = path.read_bytes()
    if hashlib.sha256(contents).hexdigest() != spec["sha256"]:
        raise ValueError(f"Hash mismatch for {path.name}")
    rows = list(csv.DictReader(contents.decode("utf-8").splitlines()))
    dates = [date.fromisoformat(row["date"]) for row in rows]
    first, last = map(date.fromisoformat, PIN["period"])
    expected = [first + timedelta(days=i) for i in range((last-first).days+1)]
    if dates != expected or len(dates) != PIN["days"]:
        raise ValueError("Missing, duplicate, unordered or unexpected dates")
    for col in VARIABLES:
        vals = [float(row[col]) for row in rows]
        if not all(math.isfinite(x) for x in vals) or any(x <= -999 for x in vals):
            raise ValueError(f"Missing or invalid {col}")
    if any(float(row["PRECTOTCORR"]) < 0 for row in rows):
        raise ValueError("Negative precipitation")
    return rows, dates

def reference(rows, dates):
    return {str(y): {"days": sum(d.year == y for d in dates),
                     "means": {col: statistics.mean(float(r[col]) for r,d in zip(rows,dates) if d.year == y)
                               for col in VARIABLES}}
            for y in sorted(set(d.year for d in dates))}

def native(root, upstream):
    # Prove the checkout is the pinned commit before invoking original source.
    import subprocess
    expected = "1556c61c62e839a571bb03b4399126469451c30e"
    actual = subprocess.check_output(["git","-C",str(upstream),"rev-parse","HEAD"], text=True).strip()
    if actual != expected:
        raise ValueError("Wrong CAVA source revision")
    os.environ["CAVAPY_NO_ANNOUNCEMENTS"] = "1"
    os.environ["MPLBACKEND"] = "Agg"
    sys.path.insert(0, str(upstream.resolve()))
    from cavapy import plot_time_series
    import cavapy
    if not Path(cavapy.__file__).resolve().is_relative_to(upstream.resolve()):
        raise ValueError("Unexpected CAVA source path")
    import matplotlib.pyplot as plt
    import numpy as np
    import xarray as xr
    result = []
    for spec in PIN["inputs"]:
        rows, dates = read_archive(root, spec)
        ref = reference(rows,dates)
        years = sorted(ref)
        calculated = {y: {"days":ref[y]["days"],"coverage":"full_year" if y=="2025" else "partial_year",
                          "native_means":{}} for y in years}
        lon,lat = spec["coordinates"]
        for col,(var,unit) in VARIABLES.items():
            a = xr.DataArray(np.array([float(r[col]) for r in rows]).reshape(-1,1,1),
                dims=("time","latitude","longitude"),
                coords={"time":np.array(dates,dtype="datetime64[D]"),"latitude":[lat],"longitude":[lon]},
                name=var,attrs={"units":unit})
            fig = plot_time_series(a, aggregation="mean", trend_line=False)
            try:
                line = fig.axes[0].lines[0]
                values = {str(int(year)):float(value) for year,value in zip(line.get_xdata(),line.get_ydata())}
                if set(values) != set(years):
                    raise ValueError("Unexpected native annual coverage")
                for y in years:
                    if not math.isclose(values[y],ref[y]["means"][col],rel_tol=1e-10,abs_tol=1e-10):
                        raise ValueError(f"Native/reference mismatch: {col}/{y}")
                    calculated[y]["native_means"][col] = {"value":values[y], "unit":unit}
            finally:
                plt.close(fig)
        result.append({"cell":spec["cell"],"coordinates":spec["coordinates"],"scope":spec["scope"],
                       "input_sha256":spec["sha256"],"years":calculated})
    return {"schema_version":1,"model":"cava-python","model_commit":expected,
            "engine_function":"cavapy.plot_time_series","status":"native_archive_analysis",
            "territory":PIN["territory"],"country":"SV","source":PIN["repository"],
            "source_commit":PIN["commit"],"source_archive":PIN["upstream_archive"],
            "period":PIN["period"],"period_kind":"historical_reference_cells",
            "limitations":PIN["limitations"],"records":result}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive",type=Path,required=True)
    parser.add_argument("--upstream",type=Path,default=HERE.parent/"upstream/cava-python")
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--reference-only",action="store_true")
    a=parser.parse_args()
    if a.reference_only:
        result={"status":"reference_calculation_not_native", "territory":PIN["territory"],
                "records":[{"cell":s["cell"],"reference":reference(*read_archive(a.archive,s))} for s in PIN["inputs"]]}
    else:
        result=native(a.archive,a.upstream)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(a.output)
if __name__=="__main__":
    main()
