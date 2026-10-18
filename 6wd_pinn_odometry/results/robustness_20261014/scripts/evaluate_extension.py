#!/usr/bin/env python3
"""Evaluate frozen models on new sensor faults and separately on physical friction trials."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

EXT = Path(__file__).resolve().parents[1]
BASE = EXT.parent / "sprint_20261014"
sys.path.insert(0, str(BASE/"scripts"))
from evaluate import synchronize, estimate, integrate, metric, errors, write_table
from train import Predictor


def extension_fault(wheels, t, spec):
    out = wheels.copy()
    lo, hi = spec["window_fraction"]
    window = (t>=lo*t[-1]) & (t<hi*t[-1])
    mask = window.copy()
    if spec["kind"] == "intermittent_stale_velocity":
        phase = (t-lo*t[-1]) % spec["period_s"]
        mask &= phase < spec["hold_duration_s"]
        source_index = None
        for i in range(len(t)):
            if mask[i]:
                if i == 0 or not mask[i-1]:
                    source_index = max(0,i-1)
                out[i,spec["index"]] = wheels[source_index,spec["index"]]
    else:
        for index in spec["indices"]:
            out[mask,index] += spec["bias_rad_s"]
    return out, mask


def summarize(rows, groups, path):
    result=[]
    for key in sorted({tuple(r[k] for k in groups) for r in rows}):
        subset=[r for r in rows if tuple(r[k] for k in groups)==key]
        total=sum(r["samples"] for r in subset)
        row=dict(zip(groups,key))
        row.update(trials=len(subset),samples=total,
                   position_rmse_m=float(np.sqrt(sum(r["position_rmse_m"]**2*r["samples"] for r in subset)/total)),
                   heading_rmse_deg=float(np.sqrt(sum(r["heading_rmse_deg"]**2*r["samples"] for r in subset)/total)),
                   max_position_error_m=max(r["max_position_error_m"] for r in subset),
                   mean_final_drift_m=float(np.mean([r["final_drift_m"] for r in subset])))
        result.append(row)
    write_table(path,result)
    return result


def sensor():
    protocol=json.loads((EXT/"protocol.json").read_text())
    config=json.loads((BASE/"experiment_config.json").read_text())
    predictor=Predictor(BASE)
    rows=[]
    for trial in config["trials"]:
        if trial["split"]!="test" or trial["id"] in config.get("excluded_trials",{}):
            continue
        original=np.load(BASE/"data"/trial["id"]/"synchronized.npz")
        t,wheels,gt=original["t"],original["wheels"],original["gt"]
        folder=EXT/"encoder_faults"/"data"/trial["id"]
        folder.mkdir(parents=True,exist_ok=True)
        for condition,spec in protocol["additional_encoder_conditions"].items():
            measured,mask=extension_fault(wheels,t,spec)
            digest=hashlib.sha256(measured.tobytes()).hexdigest()
            velocities={"M1":estimate(measured,"mean",config),"M2":estimate(measured,"median",config)}
            for method in ("M3","M4"):
                velocities[method]=predictor.predict(measured,velocities["M2"],method)
            saved=dict(t=t,gt=gt,wheels=measured,fault_mask=mask)
            for method,velocity in velocities.items():
                pred=integrate(t,velocity)
                rows.append(dict(trial=trial["id"],trajectory=trial["trajectory"],
                                 condition=condition,method=method,samples=len(t),
                                 input_sha256=digest,**metric(pred,gt)))
                saved[method]=pred
            np.savez_compressed(folder/f"{condition}.npz",**saved)
    write_table(EXT/"tables/extended_fault_per_trial.csv",rows)
    summary=summarize(rows,("condition","method"),EXT/"tables/extended_fault_summary.csv")
    bar_plot(summary,"condition",["C4","C5","G1","G2"],"extended_faults")
    print(json.dumps(summary,indent=2))


def slip_statistics(t,wheels,gt,config):
    # Central 0.2 s position difference, independent of neural training labels.
    low=np.maximum(t[0],t-.1); high=np.minimum(t[-1],t+.1)
    xy=np.column_stack([(np.interp(high,t,gt[:,i])-np.interp(low,t,gt[:,i]))/(high-low)
                        for i in (0,1)])
    true_v=xy[:,0]*np.cos(gt[:,2])+xy[:,1]*np.sin(gt[:,2])
    wheel_v=estimate(wheels,"median",config)[:,0]
    eligible=wheel_v>.05
    ratio=(wheel_v-true_v)/np.maximum(np.abs(wheel_v),.05)
    duration=np.r_[0,np.diff(t)]
    stats=dict(mean_signed_slip_ratio_active=float(np.average(ratio[eligible],weights=duration[eligible])),
               duration_slip_gt_20pct_s=float(np.sum(duration[eligible & (ratio>.2)])),
               active_duration_s=float(duration[eligible].sum()),
               max_abs_tail_body_speed_m_s=float(np.max(np.abs(true_v[t>t[-1]-2]))),
               wheel_integrated_distance_m=float(np.sum(wheel_v*duration)),
               ground_truth_path_length_m=float(np.linalg.norm(np.diff(gt[:,:2],axis=0),axis=1).sum()))
    return stats,wheel_v,true_v,ratio,eligible


def physical():
    predictor=Predictor(BASE)
    rows=[];slips=[];representative={};audits=[]
    for environment in ("control","low_friction"):
        run=EXT/environment
        config=json.loads((run/"experiment_config.json").read_text())
        friction=json.loads((run/"logs/friction_verification.json").read_text())
        if friction["status"]!="PASS":
            raise ValueError("Unverified physical intervention")
        expected=[t for t in config["trials"] if t["split"]=="test"
                  and t["id"] not in config.get("excluded_trials",{})]
        if len(expected)!=9:
            raise ValueError("Expected nine physical trials per environment")
        for trial in expected:
            folder=run/"data"/trial["id"]
            meta,t,wheels,gt,audit=synchronize(folder,config)
            audits.append(dict(environment=environment,**audit))
            if meta["physical_intervention"] != config["physical_intervention"]:
                raise ValueError("Recorded intervention metadata mismatch")
            digest=hashlib.sha256(wheels.tobytes()).hexdigest()
            velocities={"M1":estimate(wheels,"mean",config),"M2":estimate(wheels,"median",config)}
            for method in ("M3","M4"):
                velocities[method]=predictor.predict(wheels,velocities["M2"],method)
            saved=dict(t=t,gt=gt,wheels=wheels)
            for method,velocity in velocities.items():
                pred=integrate(t,velocity)
                rows.append(dict(environment=environment,trial=trial["id"],trajectory=trial["trajectory"],
                                 method=method,samples=len(t),input_sha256=digest,**metric(pred,gt)))
                saved[method]=pred
            stats,wv,tv,ratio,eligible=slip_statistics(t,wheels,gt,config)
            slips.append(dict(environment=environment,trial=trial["id"],trajectory=trial["trajectory"],**stats))
            saved.update(wheel_v=wv,true_body_v=tv,slip_ratio=ratio,slip_eligible=eligible)
            np.savez_compressed(folder/"evaluation_physical.npz",**saved)
            if trial["id"].endswith("_1"):
                representative[(environment,trial["trajectory"])]=saved
    write_table(EXT/"tables/physical_per_trial.csv",rows)
    write_table(EXT/"tables/physical_slip_measurements.csv",slips)
    summary=summarize(rows,("environment","method"),EXT/"tables/physical_summary.csv")
    summarize(rows,("environment","trajectory","method"),EXT/"tables/physical_by_motion.csv")
    (EXT/"logs/physical_synchronization_audit.json").write_text(json.dumps(audits,indent=2))
    check=[s for s in slips if s["environment"]=="low_friction" and s["trajectory"]=="straight"]
    if not all(s["duration_slip_gt_20pct_s"]>=1 for s in check):
        raise ValueError("Physical-slip acceptance criterion failed")
    if not all(s["max_abs_tail_body_speed_m_s"]<.01 for s in slips):
        raise ValueError("A trial did not settle at end")
    (EXT/"logs/physical_slip_acceptance.json").write_text(json.dumps(
        dict(status="PASS",straight_trial_evidence=check,
             criterion="Wheel speed > 0.05 m/s and signed longitudinal slip > 20% for >= 1 s",
             unmodified_encoders=True,models="Frozen baseline seed 20261014, no low-friction training",
             tail_stationary_check_m_s=.01),indent=2))
    bar_plot(summary,"environment",["control","low_friction"],"physical_comparison")
    physical_plots(representative)
    print(json.dumps(summary,indent=2))


def bar_plot(summary,key,conditions,name):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size":9,"pdf.fonttype":42,"ps.fonttype":42})
    colors=["#d55e00","#0072b2","#009e73","#cc79a7"]
    fig,axes=plt.subplots(1,2,figsize=(9,3.4))
    for ax,field,label in zip(axes,("position_rmse_m","heading_rmse_deg"),
                             ("Position RMSE (m)","Heading RMSE (deg)")):
        for i,method in enumerate(("M1","M2","M3","M4")):
            values=[next(r[field] for r in summary if r[key]==c and r["method"]==method)
                    for c in conditions]
            ax.bar(np.arange(len(conditions))+(i-1.5)*.18,values,.18,color=colors[i],label=method)
        ax.set(xticks=np.arange(len(conditions)),xticklabels=conditions,ylabel=label)
        ax.grid(axis="y",alpha=.2)
        ax.legend(ncol=4,loc="lower center",bbox_to_anchor=(.5,1.02))
    fig.tight_layout()
    for ext in ("png","pdf"):fig.savefig(EXT/f"figures/{name}.{ext}",dpi=250)
    plt.close(fig)


def physical_plots(data):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size":9,"pdf.fonttype":42,"ps.fonttype":42})
    colors=dict(M1="#d55e00",M2="#0072b2",M3="#009e73",M4="#cc79a7")
    fig,axes=plt.subplots(3,2,figsize=(9,8),sharex="col")
    for col,environment in enumerate(("control","low_friction")):
        d=data[(environment,"straight")]
        axes[0,col].plot(d["t"],d["wheel_v"],label="Wheel-derived speed")
        axes[0,col].plot(d["t"],d["true_body_v"],label="Gazebo body speed")
        axes[0,col].set(title=environment.replace("_"," ").title(),ylabel="Forward speed (m/s)")
        axes[0,col].legend()
        ratio=np.where(d["slip_eligible"],d["slip_ratio"],np.nan)
        axes[1,col].plot(d["t"],ratio,color="k")
        axes[1,col].axhline(.2,color="gray",ls="--",label="20% threshold")
        axes[1,col].set(ylabel="Signed longitudinal slip ratio")
        axes[1,col].legend()
        for method in colors:
            error=np.linalg.norm(d[method][:,:2]-d["gt"][:,:2],axis=1)
            axes[2,col].plot(d["t"],error,label=method,color=colors[method])
        axes[2,col].set(ylabel="Position error (m)",xlabel="Time (s)")
        axes[2,col].legend(ncol=2)
        for row in range(3): axes[row,col].grid(alpha=.2)
    fig.tight_layout()
    for ext in ("png","pdf"):fig.savefig(EXT/f"figures/physical_slip_timeseries.{ext}",dpi=250)
    plt.close(fig)
    fig,axes=plt.subplots(3,2,figsize=(8,9))
    for row,motion in enumerate(("straight","turning","combined")):
        for col,env in enumerate(("control","low_friction")):
            ax=axes[row,col];d=data[(env,motion)]
            ax.plot(d["gt"][:,0],d["gt"][:,1],"k-",lw=2,label="Gazebo truth")
            for method in colors:
                ax.plot(d[method][:,0],d[method][:,1],color=colors[method],label=method)
            ax.set(title=f"{env} / {motion}",xlabel="x (m)",ylabel="y (m)")
            ax.axis("equal");ax.grid(alpha=.2)
    handles,labels=axes[0,0].get_legend_handles_labels()
    fig.legend(handles,labels,loc="lower center",ncol=5)
    fig.tight_layout(rect=(0,.04,1,1))
    for ext in ("png","pdf"):fig.savefig(EXT/f"figures/physical_trajectories.{ext}",dpi=250)
    plt.close(fig)


def multiseed():
    config=json.loads((BASE/"experiment_config.json").read_text())
    rows=[]
    for seed in json.loads((EXT/"protocol.json").read_text())["neural_seeds"]:
        run=BASE if seed==20261014 else EXT/"seeds"/str(seed)
        predictor=Predictor(run)
        for trial in config["trials"]:
            if trial["split"]!="test" or trial["id"] in config.get("excluded_trials",{}): continue
            for condition in ("C0","C1","C2","C3"):
                d=np.load(BASE/"data"/trial["id"]/f"evaluation_{condition}.npz")
                for method in ("M3","M4"):
                    v=predictor.predict(d["wheels"],d["M2_velocity"],method)
                    pred=integrate(d["t"],v)
                    rows.append(dict(seed=seed,trial=trial["id"],condition=condition,
                                     method=method,samples=len(d["t"]),**metric(pred,d["gt"])))
    write_table(EXT/"tables/multiseed_per_trial.csv",rows)
    summary=summarize(rows,("seed","condition","method"),EXT/"tables/multiseed_per_seed.csv")
    aggregate=[]
    for condition in ("C0","C1","C2","C3"):
        for method in ("M3","M4"):
            selected=[r for r in summary if r["condition"]==condition and r["method"]==method]
            aggregate.append(dict(condition=condition,method=method,seeds=len(selected),
                position_rmse_mean_m=float(np.mean([r["position_rmse_m"] for r in selected])),
                position_rmse_std_m=float(np.std([r["position_rmse_m"] for r in selected],ddof=1)),
                heading_rmse_mean_deg=float(np.mean([r["heading_rmse_deg"] for r in selected])),
                heading_rmse_std_deg=float(np.std([r["heading_rmse_deg"] for r in selected],ddof=1))))
    write_table(EXT/"tables/multiseed_summary.csv",aggregate)
    paired=[]
    for condition in ("C0","C1","C2","C3"):
        differences=[]
        for seed in json.loads((EXT/"protocol.json").read_text())["neural_seeds"]:
            a,b=[next(r["position_rmse_m"] for r in summary if r["seed"]==seed and r["condition"]==condition and r["method"]==m)
                 for m in ("M3","M4")]
            differences.append(b-a)
        paired.append(dict(condition=condition,mean_M4_minus_M3_m=float(np.mean(differences)),
                           std_M4_minus_M3_m=float(np.std(differences,ddof=1)),
                           seeds_M4_better=sum(d<0 for d in differences),seeds=len(differences)))
    write_table(EXT/"tables/multiseed_paired_differences.csv",paired)
    multiseed_plot(aggregate)
    print(json.dumps(aggregate,indent=2))


def multiseed_plot(aggregate):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"pdf.fonttype":42,"ps.fonttype":42,"font.size":9})
    fig,axes=plt.subplots(1,2,figsize=(9,3.4))
    for i,method in enumerate(("M3","M4")):
        for ax,field,stdfield,label in zip(axes,
          ("position_rmse_mean_m","heading_rmse_mean_deg"),
          ("position_rmse_std_m","heading_rmse_std_deg"),
          ("Position RMSE (m)","Heading RMSE (deg)")):
            selected=[next(r for r in aggregate if r["condition"]==c and r["method"]==method)
                      for c in ("C0","C1","C2","C3")]
            ax.errorbar(np.arange(4)+(i-.5)*.1,[r[field] for r in selected],
                        yerr=[r[stdfield] for r in selected],marker="o",capsize=3,label=method,
                        color={"M3":"#009e73","M4":"#cc79a7"}[method])
            ax.set(xticks=np.arange(4),xticklabels=["C0","C1","C2","C3"],ylabel=label)
            ax.legend();ax.grid(alpha=.2)
    fig.tight_layout()
    for ext in ("png","pdf"):fig.savefig(EXT/f"figures/multiseed_comparison.{ext}",dpi=250)
    plt.close(fig)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("stage",choices=("sensor","physical","multiseed"))
    a=p.parse_args()
    {"sensor":sensor,"physical":physical,"multiseed":multiseed}[a.stage]()
