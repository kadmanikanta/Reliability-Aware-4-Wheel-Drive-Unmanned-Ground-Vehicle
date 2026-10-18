#!/usr/bin/env python3
"""Independently audit extension results and the frozen baseline."""
import csv
import hashlib
import json
from pathlib import Path
import numpy as np
from evaluate_extension import EXT, BASE, extension_fault, estimate, integrate, metric
from train import Predictor

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def table(name):
    with (EXT/"tables"/name).open() as f: return list(csv.DictReader(f))

checks=[]
def check(name, passed, **evidence):
    checks.append(dict(check=name,status="PASS" if passed else "FAIL",**evidence))
    if not passed:
        (EXT/"logs/integrity_audit.json").write_text(json.dumps(dict(status="FAIL",checks=checks),indent=2))
        raise AssertionError(name)

manifest=json.loads((EXT/"provenance/frozen_baseline_artifact_sha256.json").read_text())
check("frozen_baseline_scientific_artifacts_unchanged",all(sha(BASE/p)==d for p,d in manifest.items()),files=len(manifest))
original=json.loads((BASE/"provenance/platform_source_sha256.json").read_text())
repository=BASE.parents[2]
check("journal_and_original_platform_sources_unchanged",all(sha(repository/p)==d for p,d in original.items()),files=len(original))
cfg=json.loads((BASE/"experiment_config.json").read_text())
protocol=json.loads((EXT/"protocol.json").read_text())
expected={s:{t["id"] for t in cfg["trials"] if t["split"]==s and t["id"] not in cfg.get("excluded_trials",{})}
          for s in ("train","validation","test")}
reference=json.loads((BASE/"training_config.json").read_text())
for seed in protocol["neural_seeds"]:
    run=BASE if seed==20261014 else EXT/"seeds"/str(seed)
    training=json.loads((run/"training_config.json").read_text())
    trained=json.loads((run/"logs/training_summary.json").read_text())
    check("seed_"+str(seed)+"_same_training_protocol", all(training[k]==v for k,v in reference.items() if k!="seed")
          and training["seed"]==seed)
    with (run/"logs/training_history.csv").open() as f: history=list(csv.DictReader(f))
    for method in ("M3","M4"):
        h=[r for r in history if r["method"]==method]
        best=min(h,key=lambda r:float(r["validation_trajectory_score"]))
        check(f"seed_{seed}_{method}_checkpoint_selection_and_integrity",
              len(h)==120 and int(best["epoch"])==trained[method]["best_epoch"] and
              sha(run/"models"/(method+".pt"))==trained[method]["checkpoint_sha256"])
    if seed!=20261014:
        check("seed_"+str(seed)+"_test_measurements_physically_absent",
              all({p.name for p in (run/"data"/trial).iterdir()}=={"metadata.json"} for trial in expected["test"]))
        check("seed_"+str(seed)+"_identical_training_validation_measurements",
              all(sha(run/"data"/trial/"synchronized.npz")==sha(BASE/"data"/trial/"synchronized.npz")
                  for trial in expected["train"]|expected["validation"]))
sensor=table("extended_fault_per_trial.csv")
physical=table("physical_per_trial.csv")
check("complete_extended_encoder_table",len(sensor)==144 and len({(r["trial"],r["condition"],r["method"]) for r in sensor})==144)
check("complete_physical_table",len(physical)==72 and len({(r["trial"],r["method"]) for r in physical})==72)
predictor=Predictor(BASE)
max_metric=0.;max_pose=0.
for trial in expected["test"]:
    original=np.load(BASE/"data"/trial/"synchronized.npz")
    for condition,spec in protocol["additional_encoder_conditions"].items():
        d=np.load(EXT/"encoder_faults/data"/trial/(condition+".npz"))
        wheels,mask=extension_fault(original["wheels"],original["t"],spec)
        digest=hashlib.sha256(wheels.tobytes()).hexdigest()
        rows=[r for r in sensor if r["trial"]==trial and r["condition"]==condition]
        check("encoder_identical_inputs_"+trial+"_"+condition,
              np.array_equal(d["wheels"],wheels) and np.array_equal(d["fault_mask"],mask) and
              np.array_equal(d["gt"],original["gt"]) and all(r["input_sha256"]==digest for r in rows))
        median=estimate(wheels,"median",cfg)
        for method in ("M1","M2","M3","M4"):
            row=next(r for r in rows if r["method"]==method)
            for k,v in metric(d[method],d["gt"]).items(): max_metric=max(max_metric,abs(float(row[k])-v))
            velocity=estimate(wheels,"mean",cfg) if method=="M1" else median if method=="M2" else predictor.predict(wheels,median,method)
            max_pose=max(max_pose,float(np.max(np.abs(integrate(d["t"],velocity)-d[method]))))
            check("finite_"+trial+"_"+condition+"_"+method,bool(np.isfinite(d[method]).all()))
physical_configs={}
auditrows=json.loads((EXT/"logs/physical_synchronization_audit.json").read_text())
for env,mu in (("control",1.),("low_friction",.002)):
    run=EXT/env
    physical_configs[env]=json.loads((run/"experiment_config.json").read_text())
    friction=json.loads((run/"logs/friction_verification.json").read_text())
    check("runtime_friction_"+env,friction["status"]=="PASS" and friction["runtime_ground_mu"]==mu and
          friction["runtime_ground_mu2"]==mu and any("dartsim" in p for p in friction["loaded_physics_libraries"]))
    live=json.loads((run/"logs/live_after.json").read_text())
    check("stationary_and_controllers_"+env,live["status"]=="PASS" and live["command_publishers_after_collection"]==0)
    check("clean_shutdown_"+env,(run/"logs/graph_after_shutdown.txt").read_text().strip()=="")
    stamp_intervals=[]
    for t in physical_configs[env]["trials"]:
        if t["split"]!="test" or t["id"] in physical_configs[env].get("excluded_trials",{}):continue
        folder=run/"data"/t["id"]
        d=np.load(folder/"evaluation_physical.npz")
        raw=np.load(folder/"synchronized.npz")
        meta=json.loads((folder/"metadata.json").read_text())
        stamp_intervals.append((meta["start_ns"],meta["end_ns"]))
        digest=hashlib.sha256(raw["wheels"].tobytes()).hexdigest()
        rows=[r for r in physical if r["trial"]==t["id"]]
        check("physical_unmodified_identical_inputs_"+t["id"],
              np.array_equal(d["wheels"],raw["wheels"]) and np.array_equal(d["gt"],raw["gt"]) and
              meta["physical_intervention"]["encoder_corruption"] is False and len(rows)==4 and
              all(r["input_sha256"]==digest for r in rows))
        median=estimate(raw["wheels"],"median",cfg)
        for method in ("M1","M2","M3","M4"):
            row=next(r for r in rows if r["method"]==method)
            for k,v in metric(d[method],d["gt"]).items(): max_metric=max(max_metric,abs(float(row[k])-v))
            velocity=estimate(raw["wheels"],"mean",cfg) if method=="M1" else median if method=="M2" else predictor.predict(raw["wheels"],median,method)
            max_pose=max(max_pose,float(np.max(np.abs(integrate(d["t"],velocity)-d[method]))))
    stamp_intervals.sort()
    check("physical_nonoverlapping_trials_"+env,all(a[1]<b[0] for a,b in zip(stamp_intervals,stamp_intervals[1:])))
check("all_18_physical_timing_and_replay_checks",len(auditrows)==18 and all(a["status"]=="PASS" for a in auditrows),
      max_gt_bracket_s=max(a["max_gt_bracket_s"] for a in auditrows),
      max_encoder_gap_s=max(a["max_encoder_gap_s"] for a in auditrows),
      duplicate_stamps=sum(a["duplicate_encoder_stamps_discarded"] for a in auditrows),
      max_replay_pose_difference=max(v["relative_pose_max_abs"] for a in auditrows for v in a["online_replay"].values()))
for motion in ("straight","turning","combined"):
    sequences=[sorted([str(t["segments"]) for t in physical_configs[env]["trials"]
                       if t["split"]=="test" and t["trajectory"]==motion and
                       t["id"] not in physical_configs[env].get("excluded_trials",{})]) for env in ("control","low_friction")]
    check("matched_physical_commands_"+motion,sequences[0]==sequences[1] and len(sequences[0])==3)
check("physical_slip_acceptance",json.loads((EXT/"logs/physical_slip_acceptance.json").read_text())["status"]=="PASS")
check("saved_metrics_recompute",max_metric<1e-12,max_difference=max_metric)
check("four_method_inference_reproduces_saved_poses",max_pose<1e-10,max_difference=max_pose)
seedrows=table("multiseed_per_trial.csv")
check("complete_multiseed_table",len(seedrows)==360 and {int(r["seed"]) for r in seedrows}==set(protocol["neural_seeds"]))

# Independently recompute every published aggregate from the per-trial table.
for per_trial_name, summary_name, groups in (
    ("extended_fault_per_trial.csv","extended_fault_summary.csv",("condition","method")),
    ("physical_per_trial.csv","physical_summary.csv",("environment","method")),
    ("physical_per_trial.csv","physical_by_motion.csv",("environment","trajectory","method")),
    ("multiseed_per_trial.csv","multiseed_per_seed.csv",("seed","condition","method"))):
    source=table(per_trial_name)
    aggregate=table(summary_name)
    greatest=0.
    for row in aggregate:
        selected=[r for r in source if all(r[k]==row[k] for k in groups)]
        n=sum(int(r["samples"]) for r in selected)
        calculated=dict(trials=len(selected),samples=n,
            position_rmse_m=np.sqrt(sum(float(r["position_rmse_m"])**2*int(r["samples"]) for r in selected)/n),
            heading_rmse_deg=np.sqrt(sum(float(r["heading_rmse_deg"])**2*int(r["samples"]) for r in selected)/n),
            max_position_error_m=max(float(r["max_position_error_m"]) for r in selected),
            mean_final_drift_m=np.mean([float(r["final_drift_m"]) for r in selected]))
        greatest=max(greatest,*(abs(float(row[k])-v) for k,v in calculated.items()))
    check("aggregate_recomputed_"+summary_name,greatest<1e-12,max_difference=float(greatest))
seedpooled=table("multiseed_per_seed.csv")
greatest=0.
for row in table("multiseed_summary.csv"):
    selected=[r for r in seedpooled if r["condition"]==row["condition"] and r["method"]==row["method"]]
    for prefix,field in (("position_rmse","position_rmse_m"),("heading_rmse","heading_rmse_deg")):
        suffix="m" if prefix.startswith("position") else "deg"
        values=[float(r[field]) for r in selected]
        for stat,value in (("mean",np.mean(values)),("std",np.std(values,ddof=1))):
            greatest=max(greatest,abs(float(row[f"{prefix}_{stat}_{suffix}"])-value))
check("seed_means_and_sample_standard_deviations",greatest<1e-12,max_difference=float(greatest))

result=dict(status="PASS",checks=checks,check_count=len(checks),
            baseline_frozen=True,physical_tests=18,encoder_test_trajectories=9,neural_seeds=5,
            caveats=["Twelve duplicate physical encoder stamps retained raw and deduplicated as live zero-dt behavior",
                     "Initial low-friction startup timestamp check failed; preserved retry passed",
                     "Pre-existing lint and CRLF whitespace failures remain separate"])
(EXT/"logs/integrity_audit.json").write_text(json.dumps(result,indent=2))
print(json.dumps({k:v for k,v in result.items() if k!="checks"},indent=2))
