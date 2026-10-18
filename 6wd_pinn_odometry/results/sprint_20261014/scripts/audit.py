#!/usr/bin/env python3
"""Audit held-out artifacts, input identity, split isolation and preserved sources."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

from evaluate import corrupt, metric, read_csv, integrate
from train import Predictor


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run",type=Path,required=True)
    args = parser.parse_args()
    run = args.run.resolve()
    repository = run.parents[2]
    config = json.loads((run/"experiment_config.json").read_text())
    training = json.loads((run/"training_config.json").read_text())
    trained = json.loads((run/"logs/training_summary.json").read_text())
    checks = []
    def check(name, passed, **evidence):
        checks.append(dict(check=name,status="PASS" if passed else "FAIL",**evidence))
        if not passed:
            raise AssertionError(name)
    exclusions = config.get("excluded_trials",{})
    expected = {s:{t["id"] for t in config["trials"] if t["split"]==s and t["id"] not in exclusions}
                for s in ("train","validation","test")}
    check("complete_predefined_split",all(len(expected[s])==n for s,n in (("train",6),("validation",3),("test",9))),
          counts={s:len(v) for s,v in expected.items()})
    check("disjoint_trajectory_IDs",not (expected["train"] & expected["validation"] or
           expected["train"] & expected["test"] or expected["validation"] & expected["test"]))
    check("trainer_manifest_matches_config",
          all(set(training["split_manifest"][s])==expected[s] for s in expected))
    intervals, duplicate_count, synchronized_count, max_gt_gap, max_enc_gap, max_replay = [],0,0,0,0,0
    for split, ids in expected.items():
        for trial in ids:
            folder = run/"data"/trial
            meta=json.loads((folder/"metadata.json").read_text())
            audit=json.loads((folder/"synchronization_audit.json").read_text())
            intervals.append((meta["start_ns"],meta["end_ns"],trial,split))
            duplicate_count += audit["duplicate_encoder_stamps_discarded"]
            synchronized_count += audit["samples"]
            max_gt_gap=max(max_gt_gap,audit["max_gt_bracket_s"])
            max_enc_gap=max(max_enc_gap,audit["max_encoder_gap_s"])
            max_replay=max(max_replay,*(v["relative_pose_max_abs"] for v in audit["online_replay"].values()))
            check("recording_"+trial,audit["status"]=="PASS" and meta["split"]==split)
    intervals.sort()
    check("no_timestamp_overlap_between_trajectories",
          all(a[1]<b[0] for a,b in zip(intervals,intervals[1:])))
    check("all_accepted_recording_timing_and_replay",
          max_gt_gap<=config["max_ground_truth_gap_s"] and max_enc_gap<=config["max_encoder_gap_s"] and max_replay<1e-6,
          samples=synchronized_count,max_ground_truth_bracket_s=max_gt_gap,
          max_encoder_interval_s=max_enc_gap,duplicate_encoder_stamps_discarded=duplicate_count,
          max_live_replay_pose_difference=max_replay)
    with (run/"tables/per_trial_metrics.csv").open() as f:
        table=list(csv.DictReader(f))
    keys={(r["trial"],r["condition"],r["method"]) for r in table}
    required={(t,c,m) for t in expected["test"] for c in ("C0","C1","C2","C3") for m in ("M1","M2","M3","M4")}
    check("complete_four_method_test_table",keys==required and len(table)==len(required),rows=len(table))
    max_metric_difference=0
    predictor=Predictor(run)
    max_inference_difference=0
    for trial in expected["test"]:
        raw=np.load(run/"data"/trial/"synchronized.npz")
        for condition in ("C0","C1","C2","C3"):
            data=np.load(run/"data"/trial/f"evaluation_{condition}.npz")
            measured,mask=corrupt(raw["wheels"],raw["t"],condition,config)
            digest=hashlib.sha256(measured.tobytes()).hexdigest()
            check(f"identical_inputs_{trial}_{condition}",
                  np.array_equal(data["wheels"],measured) and np.array_equal(data["fault_mask"],mask)
                  and np.array_equal(data["gt"],raw["gt"])
                  and all(r["input_sha256"]==digest for r in table if r["trial"]==trial and r["condition"]==condition))
            for method in ("M1","M2","M3","M4"):
                row=next(r for r in table if r["trial"]==trial and r["condition"]==condition and r["method"]==method)
                if method in ("M3","M4"):
                    rerun_velocity=predictor.predict(measured,data["M2_velocity"],method)
                    rerun_pose=integrate(data["t"],rerun_velocity)
                    max_inference_difference=max(max_inference_difference,
                                                float(np.abs(rerun_pose-data[method]).max()))
                recomputed=metric(data[method],data["gt"])
                for k,v in recomputed.items():
                    max_metric_difference=max(max_metric_difference,abs(float(row[k])-v))
                check(f"finite_predictions_{trial}_{condition}_{method}",bool(np.isfinite(data[method]).all()))
    check("metrics_recompute_from_saved_predictions",max_metric_difference<1e-12,
          max_difference=max_metric_difference)
    check("frozen_checkpoint_inference_reproduces_saved_trajectories",
          max_inference_difference<1e-10,max_difference=max_inference_difference)
    for method in ("M3","M4"):
        digest=hashlib.sha256((run/"models"/(method+".pt")).read_bytes()).hexdigest()
        check(method+"_checkpoint_integrity",digest==trained[method]["checkpoint_sha256"])
    with (run/"logs/training_history.csv").open() as f:
        history=list(csv.DictReader(f))
    for method in ("M3","M4"):
        hist=[r for r in history if r["method"]==method]
        selected=min(hist,key=lambda r:float(r["validation_trajectory_score"]))
        check(method+"_validation_only_selection",
              int(selected["epoch"])==trained[method]["best_epoch"] and len(hist)==training["epochs"],
              epochs=len(hist),selected_epoch=int(selected["epoch"]))
    manifest=json.loads((run/"provenance/platform_source_sha256.json").read_text())
    check("original_platform_and_journal_sources_preserved",
          all(hashlib.sha256((repository/p).read_bytes()).hexdigest()==digest for p,digest in manifest.items()),
          files=len(manifest))
    before=json.loads((run/"logs/platform_verification.json").read_text())
    after=json.loads((run/"logs/platform_verification_after.json").read_text())
    live=json.loads((run/"logs/live_configuration.json").read_text())
    check("live_platform_before_and_after_collection",
          before["result"]==after["result"]==live["status"]=="PASS")
    check("safe_stationary_completion",live["stationary_max_abs_wheel_speed_rad_s"]<.01
          and live["command_publishers_after_collection"]==0,
          max_wheel_speed_rad_s=live["stationary_max_abs_wheel_speed_rad_s"])
    check("clean_simulation_shutdown",(run/"logs/graph_after_shutdown.txt").read_text().strip()=="")
    # Hash scientific artifacts; exclude environments, logs still being written and this manifest.
    files={}
    for subtree in ("data","scripts","tables","figures","models"):
        for p in sorted((run/subtree).rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts:
                files[str(p.relative_to(run))]=hashlib.sha256(p.read_bytes()).hexdigest()
    for name in ("experiment_config.json","training_config.json","requirements-ml-lock.txt"):
        files[name]=hashlib.sha256((run/name).read_bytes()).hexdigest()
    (run/"artifact_sha256.json").write_text(json.dumps(files,indent=2))
    result=dict(status="PASS",checks=checks,artifact_count=len(files),
                accepted_train_validation_test=[6,3,9],
                rejected_recordings=list(exclusions),
                scope_limits=["Physical-slip intervention not executed","One neural initialization seed",
                              "Pre-existing package flake8 failure is separate from scientific checks"])
    (run/"logs/final_integrity_audit.json").write_text(json.dumps(result,indent=2))
    print(json.dumps({k:v for k,v in result.items() if k!="checks"},indent=2))
    print(f"{len(checks)} integrity checks PASS")


if __name__ == "__main__":
    main()
