#!/usr/bin/env python3
"""Render extension figures from saved tables/predictions without changing measurements."""
import csv
import numpy as np
from evaluate_extension import EXT, bar_plot, physical_plots, multiseed_plot

def read(name):
    with (EXT/"tables"/name).open() as f: rows=list(csv.DictReader(f))
    for row in rows:
        for key in row:
            if key not in ("environment","condition","method"):
                row[key]=float(row[key])
    return rows

bar_plot(read("extended_fault_summary.csv"),"condition",["C4","C5","G1","G2"],"extended_faults")
bar_plot(read("physical_summary.csv"),"environment",["control","low_friction"],"physical_comparison")
multiseed_plot(read("multiseed_summary.csv"))
representative={}
for env in ("control","low_friction"):
    for motion in ("straight","turning","combined"):
        representative[(env,motion)]=np.load(EXT/env/"data"/f"{env}_{motion}_1"/"evaluation_physical.npz")
physical_plots(representative)
print("Rendered all five extension figure pairs from saved measurements.")
