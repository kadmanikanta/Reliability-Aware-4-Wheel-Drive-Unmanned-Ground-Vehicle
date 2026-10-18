#!/usr/bin/env python3
"""Make manuscript tables/figures directly from frozen experimental artifacts."""
import csv
import hashlib
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

P=Path(__file__).resolve().parents[1]
B=P.parent/"sprint_20261014"
E=P.parent/"robustness_20261014"
plt.rcParams.update({"font.size":8,"axes.labelsize":8,"legend.fontsize":7,
                     "pdf.fonttype":42,"ps.fonttype":42})
colors=dict(M1="#d55e00",M2="#0072b2",M3="#009e73",M4="#cc79a7")
sources=[]
def read(p):
    sources.append(p)
    with p.open() as f:return list(csv.DictReader(f))
base=read(B/"tables/summary_metrics.csv")
extra=read(E/"tables/extended_fault_summary.csv")
physical=read(E/"tables/physical_summary.csv")
seed=read(E/"tables/multiseed_summary.csv")
paired=read(E/"tables/multiseed_paired_differences.csv")
def save(fig,name):
    fig.savefig(P/"figures"/(name+".pdf"),bbox_inches="tight")
    fig.savefig(P/"figures"/(name+".png"),dpi=300,bbox_inches="tight")
    plt.close(fig)

# All sensor conditions, paired sample-weighted errors.
out=[r"\begin{tabular}{lrrrrrrrr}",r"\toprule",
     r"& \multicolumn{4}{c}{Position RMSE (m)} & \multicolumn{4}{c}{Heading RMSE ($^\circ$)} \\",
     r"\cmidrule(lr){2-5}\cmidrule(lr){6-9}",
     r"Condition & M1 & M2 & M3 & M4 & M1 & M2 & M3 & M4 \\",r"\midrule"]
for condition in ("C0","C1","C2","C3","C4","C5","G1","G2"):
    data=base+extra
    vals=[next(float(r[field]) for r in data if r["condition"]==condition and r["method"]==m)
          for field in ("position_rmse_m","heading_rmse_deg") for m in colors]
    out.append(condition+" & "+" & ".join(f"{v:.4f}" if i<4 else f"{v:.2f}" for i,v in enumerate(vals))+r" \\")
out += [r"\bottomrule",r"\end{tabular}"]
(P/"tables/encoder_results.tex").write_text("\n".join(out)+"\n")
out=[r"\begin{tabular}{llrrrr}",r"\toprule",
     r"Surface & Method & Pos. RMSE (m) & Heading ($^\circ$) & Max. error (m) & Final drift (m) \\",r"\midrule"]
for r in physical:
    name="Control" if r["environment"]=="control" else "Low friction"
    vals=[float(r[k]) for k in ("position_rmse_m","heading_rmse_deg","max_position_error_m","mean_final_drift_m")]
    out.append(name+" & "+r["method"]+" & "+" & ".join(f"{v:.4f}" if i!=1 else f"{v:.2f}" for i,v in enumerate(vals))+r" \\")
out += [r"\bottomrule",r"\end{tabular}"]
(P/"tables/physical_results.tex").write_text("\n".join(out)+"\n")
out=[r"\begin{tabular}{lrrr}",r"\toprule",
     r"& \multicolumn{2}{c}{Position RMSE mean $\pm$ SD (m)} & M4 wins \\",
     r"Condition & M3 & M4 & / 5 seeds \\",r"\midrule"]
for c in ("C0","C1","C2","C3"):
    vals=[]
    for m in ("M3","M4"):
        r=next(r for r in seed if r["condition"]==c and r["method"]==m)
        vals.append(f'\\({float(r["position_rmse_mean_m"]):.4f}\\pm{float(r["position_rmse_std_m"]):.4f}\\)')
    wins=next(r["seeds_M4_better"] for r in paired if r["condition"]==c)
    out.append(c+" & "+" & ".join(vals)+" & "+wins+r" \\")
out += [r"\bottomrule",r"\end{tabular}"]
(P/"tables/seed_results.tex").write_text("\n".join(out)+"\n")

# Compact six-panel trajectory comparison (C0 versus same-side C3).
fig,axes=plt.subplots(2,3,figsize=(7.05,3.9))
for row,c in enumerate(("C0","C3")):
    for col,motion in enumerate(("straight","turning","combined")):
        path=B/"data"/f"test_{motion}_1"/f"evaluation_{c}.npz"
        sources.append(path)
        d=np.load(path); ax=axes[row,col]
        ax.plot(d["gt"][:,0],d["gt"][:,1],"k-",lw=1.6,label="Gazebo truth")
        for m,color in colors.items():
            ax.plot(d[m][:,0],d[m][:,1],color=color,lw=1,label=m,
                    ls="--" if m=="M1" else "-")
        ax.set(title=f"{c}: {motion}",xlabel="x (m)",ylabel="y (m)")
        ax.set_aspect("equal",adjustable="datalim");ax.grid(alpha=.2)
fig.legend(*axes[0,0].get_legend_handles_labels(),loc="lower center",ncol=5,
           frameon=False,bbox_to_anchor=(.5,-.02))
fig.tight_layout(rect=(0,.04,1,1),pad=.7)
save(fig,"trajectories")

# Physical straight time series: actual dynamic-slip evidence.
fig,axes=plt.subplots(2,2,figsize=(7.05,3.6),sharex="col")
for col,env in enumerate(("control","low_friction")):
    path=E/env/"data"/f"{env}_straight_1"/"evaluation_physical.npz"
    sources.append(path);d=np.load(path)
    ax=axes[0,col]
    ax.plot(d["t"],d["wheel_v"],label="Wheel speed",color="#0072b2")
    ax.plot(d["t"],d["true_body_v"],label="Body speed (truth)",color="black",ls="--")
    ax.set(title="Control" if col==0 else "Low friction",ylabel="Forward speed (m/s)")
    ax.legend(loc="upper right")
    ax=axes[1,col]
    for m,color in colors.items():
        err=np.linalg.norm(d[m][:,:2]-d["gt"][:,:2],axis=1)
        ax.plot(d["t"],err,color=color,label=m,ls="--" if m=="M1" else "-")
    ax.set(xlabel="Time (s)",ylabel="Position error (m)")
    ax.legend(ncol=2,loc="upper right")
    for row in range(2):axes[row,col].grid(alpha=.2)
fig.tight_layout(pad=.8)
save(fig,"physical_slip")

# Training-seed uncertainty at a legible single-column size.
fig,ax=plt.subplots(figsize=(3.4,2.15))
for i,m in enumerate(("M3","M4")):
    selected=[next(r for r in seed if r["condition"]==c and r["method"]==m)
              for c in ("C0","C1","C2","C3")]
    ax.errorbar(np.arange(4)+(i-.5)*.10,[float(r["position_rmse_mean_m"]) for r in selected],
                yerr=[float(r["position_rmse_std_m"]) for r in selected],fmt="o",
                capsize=3,color=colors[m],label=m)
ax.set(xticks=np.arange(4),xticklabels=["C0","C1","C2","C3"],ylabel="Position RMSE (m)")
ax.legend(ncol=2,loc="upper left");ax.grid(alpha=.2)
fig.tight_layout(pad=.6)
save(fig,"seed_variation")
manifest={str(p.relative_to(P.parent)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(set(sources))}
(P/"logs/source_data_sha256.json").write_text(json.dumps(manifest,indent=2))
print("Generated 3 measured table fragments and 3 figure pairs; source hashes recorded.")
