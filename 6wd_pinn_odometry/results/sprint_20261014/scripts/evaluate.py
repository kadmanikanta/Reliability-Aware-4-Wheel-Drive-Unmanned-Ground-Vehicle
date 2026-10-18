#!/usr/bin/env python3
"""Synchronize real recordings; replay existing M1/M2 and optional learned models."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

PROJECT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT / "ros2_ws/src/conference_odometry"))
from conference_odometry.estimators import SixWheelEstimator, LEFT_WHEELS, RIGHT_WHEELS


def read_csv(path, allow_duplicate_stamps=False):
    with path.open() as f:
        reader = csv.reader(f)
        header = next(reader)
        rows = list(reader)
    if not rows:
        raise ValueError(f"Empty recording: {path}")
    # Keep timestamps separately in int64; no conversion through floating point.
    stamps = np.array([int(r[0]) for r in rows], dtype=np.int64)
    values = np.array([[float(v) for v in r[1:]] for r in rows])
    if not np.isfinite(values).all() or np.any(np.diff(stamps) < 0):
        raise ValueError(f"Invalid values or backwards timestamps: {path}")
    repeated = np.r_[False, np.diff(stamps) == 0]
    if np.any(repeated):
        if not allow_duplicate_stamps:
            raise ValueError(f"Repeated timestamps: {path}")
        # The live node integrates the first sample and ignores subsequent dt=0 samples.
        stamps, values = stamps[~repeated], values[~repeated]
    return stamps, values, header


def local_frame(pose):
    xy = pose[:, :2] - pose[0, :2]
    c, s = np.cos(pose[0, 2]), np.sin(pose[0, 2])
    return np.column_stack([c*xy[:, 0]+s*xy[:, 1],
                            -s*xy[:, 0]+c*xy[:, 1],
                            np.unwrap(pose[:, 2])-pose[0, 2]])


def synchronize(folder, config):
    meta = json.loads((folder / "metadata.json").read_text())
    ge, g, _ = read_csv(folder / "gt.csv")
    en, wheels, _ = read_csv(folder / "encoders.csv", allow_duplicate_stamps=True)
    raw_encoder_count = sum(1 for _ in (folder / "encoders.csv").open()) - 1
    duplicate_encoder_stamps = raw_encoder_count - len(en)
    ids = np.unique(g[:, 0])
    if len(ids) != 1 or ids[0] != meta["model_id"]:
        raise ValueError("Ground-truth model ID mismatch")
    if meta["ground_truth_entity"] != config["model_name"] or meta["ground_truth_frame"] != "empty_world":
        raise ValueError("Unexpected ground-truth entity or frame")
    qnorm = np.linalg.norm(g[:, 4:8], axis=1)
    if np.max(np.abs(qnorm-1)) > 1e-5:
        raise ValueError("Invalid ground-truth quaternion")
    mask = (en >= meta["start_ns"]) & (en <= meta["end_ns"])
    en, wheels = en[mask], wheels[mask, :6]
    idx = np.searchsorted(ge, en, side="right")
    if np.any(idx == 0) or np.any(idx == len(ge)):
        raise ValueError("Missing bracketing ground truth; no extrapolation allowed")
    gaps = (ge[idx] - ge[idx-1])*1e-9
    if np.max(gaps) > config["max_ground_truth_gap_s"]:
        raise ValueError(f"Ground truth gap too large: {gaps.max()}")
    if np.max(np.diff(en))*1e-9 > config["max_encoder_gap_s"]:
        raise ValueError("Encoder gap exceeds configured limit")
    # Gazebo model poses are world poses; child link poses are deliberately unused.
    gt_world = np.column_stack([
        np.interp((en-ge[0])*1e-9, (ge-ge[0])*1e-9, g[:, j])
        for j in (1, 2)])
    heading = np.interp((en-ge[0])*1e-9, (ge-ge[0])*1e-9, np.unwrap(g[:, 8]))
    gt_world = np.column_stack([gt_world, heading])
    gt = local_frame(gt_world)
    t = (en-en[0])*1e-9
    if len(t) < 100:
        raise ValueError("Too few synchronized samples")
    np.savez_compressed(folder / "synchronized.npz", stamp_ns=en, t=t,
                        wheels=wheels, gt=gt, gt_world=gt_world)
    with (folder / "synchronized.csv").open("w") as f:
        writer = csv.writer(f)
        writer.writerow(["stamp_ns", "time_s"] + list(LEFT_WHEELS+RIGHT_WHEELS)
                        + ["gt_local_x_m", "gt_local_y_m", "gt_local_yaw_rad"])
        for i in range(len(t)):
            writer.writerow([int(en[i]), t[i], *wheels[i], *gt[i]])
    online = {}
    for method in ("mean", "median"):
        stamp, pose, _ = read_csv(folder / (method + ".csv"))
        _, ii, jj = np.intersect1d(en, stamp, return_indices=True)
        if len(ii) < len(en)*0.95:
            raise ValueError(f"Too little online {method} overlap")
        velocity = estimate(wheels, method, config)
        residual = np.abs(velocity[ii]-pose[jj, 3:5]).max()
        # Reintegrate over matching segment and compare relative SE(2) poses.
        pred = integrate(t, velocity)
        p0 = ii[0]
        online_local = local_frame(pose[jj, :3])
        replay_local = local_frame(pred[ii])
        pose_error = np.abs(online_local-replay_local).max()
        online[method] = {"matched": len(ii), "velocity_max_abs": float(residual),
                          "relative_pose_max_abs": float(pose_error)}
        if residual > 1e-10 or pose_error > 1e-6:
            raise ValueError(f"Offline replay diverges from online {method}: {online[method]}")
    audit = dict(id=meta["id"], split=meta["split"], samples=len(t),
                 duration_s=float(t[-1]), duplicate_encoder_stamps_discarded=int(duplicate_encoder_stamps),
                 encoder_timestamp_policy="retain first repeated stamp as live node does; reject backwards time",
                 max_gt_bracket_s=float(gaps.max()),
                 max_encoder_gap_s=float(np.diff(t).max()), model_id=int(ids[0]),
                 quaternion_norm_max_error=float(np.abs(qnorm-1).max()),
                 gt_displacement_m=float(np.linalg.norm(gt[-1, :2])),
                 gt_path_length_m=float(np.linalg.norm(np.diff(gt[:, :2], axis=0), axis=1).sum()),
                 online_replay=online, status="PASS")
    (folder / "synchronization_audit.json").write_text(json.dumps(audit, indent=2))
    return meta, t, wheels, gt, audit


def corrupt(wheels, t, condition, config):
    result = wheels.copy()
    spec = config["conditions"][condition]
    lo, hi = config["fault_window_fraction"]
    mask = (t >= lo*t[-1]) & (t < hi*t[-1])
    for index in spec.get("indices", []):
        if spec["type"] == "zero_encoder":
            result[mask, index] = 0
        else:
            result[mask, index] += spec["bias_rad_s"]
    return result, mask


def estimate(wheels, method, config):
    estimator = SixWheelEstimator(config["wheel_radius_m"], config["wheel_separation_m"])
    output = []
    for sample in wheels:
        result = estimator.estimate(dict(zip(LEFT_WHEELS+RIGHT_WHEELS, sample)), method)
        output.append([result.linear_x, result.angular_z])
    return np.asarray(output)


def integrate(t, velocity):
    dt = np.diff(t)
    if np.any(dt <= 0) or np.any(dt > 0.5):
        raise ValueError("Nonpositive or excessive integration interval")
    increments = velocity[1:, 1]*dt
    heading = np.r_[0, np.cumsum(increments)]
    midpoint = heading[:-1]+increments/2
    dx = velocity[1:, 0]*np.cos(midpoint)*dt
    dy = velocity[1:, 0]*np.sin(midpoint)*dt
    return np.column_stack([np.r_[0, np.cumsum(dx)], np.r_[0, np.cumsum(dy)], heading])


def errors(pred, gt):
    pos = np.linalg.norm(pred[:, :2]-gt[:, :2], axis=1)
    yaw = np.arctan2(np.sin(pred[:, 2]-gt[:, 2]), np.cos(pred[:, 2]-gt[:, 2]))
    return pos, yaw


def metric(pred, gt):
    pos, yaw = errors(pred, gt)
    return dict(position_rmse_m=float(np.sqrt(np.mean(pos**2))),
                heading_rmse_rad=float(np.sqrt(np.mean(yaw**2))),
                heading_rmse_deg=float(np.rad2deg(np.sqrt(np.mean(yaw**2)))),
                max_position_error_m=float(pos.max()), final_drift_m=float(pos[-1]),
                final_heading_error_deg=float(np.rad2deg(abs(yaw[-1]))))


def write_table(path, rows):
    with path.open("w") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--include-pilot", action="store_true")
    parser.add_argument("--neural", action="store_true")
    args = parser.parse_args()
    run = args.run
    config = json.loads((run / "experiment_config.json").read_text())
    audits, rows, trajectories, pooled = [], [], {}, {}
    neural = None
    if args.neural:
        from train import Predictor
        neural = Predictor(run)
    for folder in sorted((run / "data").iterdir()):
        if not (folder / "metadata.json").exists():
            continue
        meta = json.loads((folder / "metadata.json").read_text())
        if meta["id"] in config.get("excluded_trials", {}):
            continue
        if meta["split"] == "pilot" and not args.include_pilot:
            continue
        meta, t, wheels, gt, audit = synchronize(folder, config)
        audits.append(audit)
        if meta["split"] != "test" and not args.include_pilot:
            continue
        for condition in ("C0", "C1", "C2", "C3"):
            corrupted, mask = corrupt(wheels, t, condition, config)
            velocities = {m: estimate(corrupted, method, config)
                          for m, method in (("M1", "mean"), ("M2", "median"))}
            if neural:
                for method in ("M3", "M4"):
                    velocities[method] = neural.predict(corrupted, velocities["M2"], method)
            measurements_hash = hashlib.sha256(corrupted.tobytes()).hexdigest()
            pred_store = {"t": t, "gt": gt, "wheels": corrupted, "fault_mask": mask}
            for method, velocity in velocities.items():
                pred = integrate(t, velocity)
                row = dict(trial=meta["id"], trajectory=meta["trajectory"], split=meta["split"],
                           condition=condition, method=method, samples=len(t),
                           input_sha256=measurements_hash, **metric(pred, gt))
                rows.append(row)
                pred_store[method] = pred
                pred_store[method+"_velocity"] = velocity
                pooled.setdefault((condition, method), []).append(errors(pred, gt))
            np.savez_compressed(folder / f"evaluation_{condition}.npz", **pred_store)
            if meta["id"].endswith("_1") or meta["split"] == "pilot":
                trajectories[(meta["trajectory"], condition)] = pred_store
    if not rows:
        raise RuntimeError("No evaluable data")
    write_table(run / "tables/per_trial_metrics.csv", rows)
    summary = []
    for (condition, method), values in sorted(pooled.items()):
        pos = np.concatenate([v[0] for v in values])
        yaw = np.concatenate([v[1] for v in values])
        subset = [r for r in rows if r["condition"] == condition and r["method"] == method]
        summary.append(dict(condition=condition, method=method, trials=len(values), samples=len(pos),
                            position_rmse_m=float(np.sqrt(np.mean(pos**2))),
                            heading_rmse_deg=float(np.rad2deg(np.sqrt(np.mean(yaw**2)))),
                            max_position_error_m=float(pos.max()),
                            mean_final_drift_m=float(np.mean([r["final_drift_m"] for r in subset])),
                            trial_rmse_mean_m=float(np.mean([r["position_rmse_m"] for r in subset])),
                            trial_rmse_std_m=float(np.std([r["position_rmse_m"] for r in subset], ddof=1)) if len(subset)>1 else 0))
    write_table(run / "tables/summary_metrics.csv", summary)
    (run / "logs/synchronization_audit.json").write_text(json.dumps(audits, indent=2))
    plot(run, trajectories, rows, summary)
    print(json.dumps(summary, indent=2))
    import subprocess
    subprocess.run([sys.executable, str(Path(__file__).with_name("report.py")),
                    "--run", str(run)], check=True)


def plot(run, trajectories, rows, summary):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 9, "axes.grid": True, "grid.alpha": .25,
                         "pdf.fonttype": 42, "ps.fonttype": 42})
    methods = sorted(set(r["method"] for r in rows))
    colors = dict(M1="#d55e00", M2="#0072b2", M3="#009e73", M4="#cc79a7")
    fig, axes = plt.subplots(3, 4, figsize=(12, 8), squeeze=False)
    for i, traj in enumerate(("straight", "turning", "combined")):
        for j, cond in enumerate(("C0", "C1", "C2", "C3")):
            ax = axes[i, j]
            data = trajectories.get((traj, cond))
            if data:
                ax.plot(data["gt"][:, 0], data["gt"][:, 1], "k-", lw=2, label="Gazebo ground truth")
                for method in methods:
                    ax.plot(data[method][:, 0], data[method][:, 1], color=colors[method], label=method)
                ax.scatter([0], [0], c="k", s=12)
            ax.set(title=f"{traj.capitalize()} / {cond}", xlabel="x (m)", ylabel="y (m)")
            ax.axis("equal")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=len(methods)+1)
    fig.tight_layout(rect=(0, .045, 1, 1))
    for ext in ("png", "pdf"):
        fig.savefig(run / f"figures/trajectories.{ext}", dpi=250)
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.5))
    for ax, key, title in zip(axes, ("position_rmse_m", "heading_rmse_deg"),
                             ("Position RMSE (m)", "Heading RMSE (deg)")):
        for k, method in enumerate(methods):
            values = [next(r[key] for r in summary if r["method"] == method and r["condition"] == c)
                      for c in ("C0", "C1", "C2", "C3")]
            ax.bar(np.arange(4)+(k-(len(methods)-1)/2)*.18, values, .18,
                   color=colors[method], label=method)
        ax.set(xticks=np.arange(4), xticklabels=["C0", "C1", "C2", "C3"], ylabel=title)
        ax.legend()
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(run / f"figures/fault_comparison.{ext}", dpi=250)
    plt.close(fig)
    # Repeat variation is shown by trajectory rather than conflated with sample-level uncertainty.
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.5))
    for ax, traj in zip(axes, ("straight", "turning", "combined")):
        for k, method in enumerate(methods):
            data = [[r["position_rmse_m"] for r in rows if r["method"] == method
                     and r["condition"] == c and r["trajectory"] == traj]
                    for c in ("C0", "C1", "C2", "C3")]
            means = [np.mean(v) if v else 0 for v in data]
            stds = [np.std(v, ddof=1) if len(v)>1 else 0 for v in data]
            ax.errorbar(np.arange(4)+(k-(len(methods)-1)/2)*.12, means, yerr=stds,
                        marker="o", capsize=3, color=colors[method], label=method)
        ax.set(title=traj.capitalize(), xticks=np.arange(4), xticklabels=["C0","C1","C2","C3"],
               ylabel="Trial position RMSE (m)")
    axes[-1].legend()
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(run / f"figures/repeat_variation.{ext}", dpi=250)
    plt.close(fig)


if __name__ == "__main__":
    main()
