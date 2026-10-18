#!/usr/bin/env python3
"""Train matched residual networks on train trials; select epochs on validation only."""
import argparse
import copy
import csv
import hashlib
import json
from pathlib import Path
import random
import time

import numpy as np
from scipy.signal import savgol_filter
import torch
from torch import nn

from evaluate import corrupt, estimate, integrate, metric, synchronize

SCALE = np.array([0.2, 0.6], dtype=np.float32)


class ResidualNet(nn.Module):
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(8, 32), nn.Tanh(),
                                 nn.Linear(32, 32), nn.Tanh(), nn.Linear(32, 2))
        nn.init.zeros_(self.net[-1].weight)
        nn.init.zeros_(self.net[-1].bias)

    def forward(self, x):
        return self.net(x)


def features(wheels, median, radius=0.04):
    return np.column_stack([wheels*radius, median]).astype(np.float32)


def body_velocity(t, gt):
    # Smoothed derivatives are labels only. No GT or future inputs reach inference.
    # Resample to a uniform grid before Savitzky-Golay differentiation.
    step = float(np.median(np.diff(t)))
    grid = np.arange(t[0], t[-1]+step*.1, step)
    smooth = np.column_stack([np.interp(grid, t, gt[:, k]) for k in range(3)])
    window = min(31, len(grid)//2*2-1)
    derivative = savgol_filter(smooth, window, 3, deriv=1, delta=step, axis=0)
    deriv = np.column_stack([np.interp(t, grid, derivative[:, k]) for k in range(3)])
    v = deriv[:, 0]*np.cos(gt[:, 2])+deriv[:, 1]*np.sin(gt[:, 2])
    return np.column_stack([v, deriv[:, 2]]).astype(np.float32)


def rollout(velocity, dt):
    """Differentiable midpoint unicycle SE(2) propagation over a full window."""
    dyaw = velocity[..., 1]*dt
    yaw = torch.cumsum(dyaw, dim=1)
    mid = yaw-dyaw/2
    distance = velocity[..., 0]*dt
    return torch.stack([(distance*torch.cos(mid)).sum(1),
                        (distance*torch.sin(mid)).sum(1), dyaw.sum(1)], dim=1)


def sequence_target(gt, starts, ends):
    displacement = gt[ends, :2]-gt[starts, :2]
    h = gt[starts, 2]
    c, s = np.cos(h), np.sin(h)
    return np.column_stack([c*displacement[:, 0]+s*displacement[:, 1],
                            -s*displacement[:, 0]+c*displacement[:, 1],
                            gt[ends, 2]-gt[starts, 2]])


def prepare(run, config):
    groups = {"train": [], "validation": []}
    split_manifest = {"train": [], "validation": [], "test": []}
    # Metadata inspection establishes split identity. Test measurement files are
    # never opened by this training program.
    for folder in sorted((run / "data").iterdir()):
        if not (folder / "metadata.json").exists():
            continue
        metadata = json.loads((folder / "metadata.json").read_text())
        if metadata["id"] in config.get("excluded_trials", {}):
            continue
        split = metadata["split"]
        if split == "pilot":
            continue
        split_manifest[split].append(metadata["id"])
        if split not in groups:
            continue
        meta, t, wheels, gt, _ = synchronize(folder, config)
        label = body_velocity(t, gt)
        for condition in ("C0", "C1", "C2", "C3"):
            noisy, _ = corrupt(wheels, t, condition, config)
            median = estimate(noisy, "median", config).astype(np.float32)
            groups[split].append(dict(id=meta["id"], condition=condition,
                                      t=t, gt=gt, x=features(noisy, median, config["wheel_radius_m"]),
                                      base=median, y=(label-median)/SCALE))
    expected = {k: sorted(t["id"] for t in config["trials"] if t["split"] == k and t["id"] not in config.get("excluded_trials", {}))
                for k in split_manifest}
    if split_manifest != expected:
        raise ValueError(f"Missing or unexpected split members: {split_manifest} != {expected}")
    if set(split_manifest["train"]) & (set(split_manifest["validation"]) | set(split_manifest["test"])):
        raise ValueError("Trajectory split leakage")
    all_train = np.concatenate([d["x"] for d in groups["train"]])
    mean, std = all_train.mean(0), np.maximum(all_train.std(0), 0.01)
    tensors = {}
    for split, data in groups.items():
        chunks = {k: [] for k in ("x", "base", "y", "dt", "endpoint", "horizon")}
        for d in data:
            d["z"] = (d["x"]-mean)/std
            # 0.5 s contiguous windows at native encoder timestamps, stride 0.1 s.
            # No window crosses trials. Fault boundaries are retained.
            length, stride = 50, 10
            starts = np.arange(0, len(d["t"])-length, stride)
            indices = starts[:, None]+np.arange(1, length+1)[None, :]
            chunks["x"].append(d["z"][indices])
            chunks["base"].append(d["base"][indices])
            chunks["y"].append(d["y"][indices])
            chunks["dt"].append(np.diff(d["t"])[indices-1])
            chunks["endpoint"].append(sequence_target(d["gt"], starts, starts+length))
            chunks["horizon"].append(d["t"][starts+length]-d["t"][starts])
        tensors[split] = {k: torch.tensor(np.concatenate(v), dtype=torch.float32)
                          for k, v in chunks.items()}
    provenance = dict(split_manifest=split_manifest,
                      train_rows=int(len(all_train)),
                      train_windows=len(tensors["train"]["x"]),
                      validation_windows=len(tensors["validation"]["x"]),
                      scaler_source="training trajectories only",
                      ground_truth_input=False,
                      feature_order=["r*w_FL", "r*w_ML", "r*w_RL", "r*w_FR",
                                     "r*w_MR", "r*w_RR", "median_v", "median_w"],
                      held_out_policy="No test measurement file opened during training or checkpoint selection")
    return groups, tensors, mean, std, provenance


def losses(model, data, indices, physics_weight):
    x = data["x"][indices]
    residual = model(x)
    supervised = ((residual-data["y"][indices])**2).mean()
    velocity = data["base"][indices]+residual*torch.tensor(SCALE)
    pred_end = rollout(velocity, data["dt"][indices])
    # Constraint: measured SE(2) state transitions must agree with integration
    # of the learned body twist under planar nonholonomic kinematics.
    # It is a nonlinear multi-step constraint, not a duplicate velocity loss.
    scale = data["horizon"][indices, None]*torch.tensor([.2, .2, .6])
    physics = (((pred_end-data["endpoint"][indices])/scale)**2).mean()
    return supervised+physics_weight*physics, supervised, physics


def validation_score(model, trajectories):
    with torch.no_grad():
        values = []
        for d in trajectories:
            correction = model(torch.tensor(d["z"])).numpy()*SCALE
            pred = integrate(d["t"], d["base"]+correction)
            m = metric(pred, d["gt"])
            values.append(m["position_rmse_m"]+0.2*m["heading_rmse_rad"])
        return float(np.mean(values))


class Predictor:
    def __init__(self, run):
        self.models = {}
        for method in ("M3", "M4"):
            checkpoint = torch.load(run / "models" / (method+".pt"),
                                    map_location="cpu", weights_only=False)
            model = ResidualNet()
            model.load_state_dict(checkpoint["state"])
            model.eval()
            self.models[method] = (model, np.asarray(checkpoint["mean"]),
                                   np.asarray(checkpoint["std"]), checkpoint["radius"])
        torch.set_num_threads(2)

    def predict(self, wheels, median, method):
        model, mean, std, radius = self.models[method]
        x = (features(wheels, median, radius)-mean)/std
        with torch.no_grad():
            residual = model(torch.tensor(x, dtype=torch.float32)).numpy()*SCALE
        return median+residual


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--epochs", type=int, default=120)
    parser.add_argument("--physics-weight", type=float, default=1.0)
    args = parser.parse_args()
    run = args.run
    if any((run / "models" / (m+".pt")).exists() for m in ("M3", "M4")):
        raise FileExistsError("Preserving existing trained checkpoints; use a separate run")
    config = json.loads((run / "experiment_config.json").read_text())
    seed = config["seed"]
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    groups, tensors, mean, std, provenance = prepare(run, config)
    initial = copy.deepcopy(ResidualNet().state_dict())
    settings = dict(seed=seed, epochs=args.epochs, architecture=[8,32,32,2], activation="tanh",
                    optimizer="Adam", learning_rate=.001, batch_windows=64,
                    supervised="MSE of scaled residual body forward/yaw velocity",
                    physics="0.5 s midpoint-unicycle SE(2) transition consistency with measured GT",
                    physics_weight_M3=0, physics_weight_M4=args.physics_weight,
                    selection="minimum validation mean(position_RMSE_m + 0.2*heading_RMSE_rad)",
                    labels="31-point cubic Savitzky-Golay derivative on uniform time grid",
                    output_residual_scale=SCALE.tolist(),
                    torch_version=torch.__version__, **provenance)
    (run / "training_config.json").write_text(json.dumps(settings, indent=2))
    logs, results = [], {}
    started = time.monotonic()
    for method, weight in (("M3", 0.), ("M4", args.physics_weight)):
        model = ResidualNet()
        model.load_state_dict(initial)
        optimizer = torch.optim.Adam(model.parameters(), lr=.001)
        generator = torch.Generator().manual_seed(seed)
        best_score, best_epoch, best_state = float("inf"), -1, None
        n = len(tensors["train"]["x"])
        for epoch in range(1, args.epochs+1):
            model.train()
            permutation = torch.randperm(n, generator=generator)
            totals = np.zeros(3)
            for index in permutation.split(64):
                optimizer.zero_grad()
                loss, sup, phys = losses(model, tensors["train"], index, weight)
                if not torch.isfinite(loss):
                    raise RuntimeError("Nonfinite training loss")
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 5.)
                optimizer.step()
                totals += np.array([loss.item(), sup.item(), phys.item()])*len(index)
            model.eval()
            with torch.no_grad():
                index = torch.arange(len(tensors["validation"]["x"]))
                val_loss, val_sup, val_phys = losses(model, tensors["validation"], index, weight)
            score = validation_score(model, groups["validation"])
            if score < best_score:
                best_score, best_epoch = score, epoch
                best_state = copy.deepcopy(model.state_dict())
            row = dict(method=method, epoch=epoch, train_total=totals[0]/n,
                       train_supervised=totals[1]/n, train_physics=totals[2]/n,
                       validation_total=val_loss.item(), validation_supervised=val_sup.item(),
                       validation_physics=val_phys.item(), validation_trajectory_score=score)
            logs.append(row)
            if epoch == 1 or epoch % 10 == 0:
                print(json.dumps(row), flush=True)
            # Save logs as training proceeds, including partial runs.
            with (run / "logs/training_history.csv").open("w") as f:
                writer = csv.DictWriter(f, fieldnames=list(row))
                writer.writeheader()
                writer.writerows(logs)
        torch.save(dict(state=best_state, mean=mean.tolist(), std=std.tolist(),
                        radius=config["wheel_radius_m"], best_epoch=best_epoch,
                        best_validation_score=best_score, method=method, physics_weight=weight),
                   run / "models" / (method+".pt"))
        results[method] = dict(best_epoch=best_epoch, validation_score=best_score,
                               parameters=sum(p.numel() for p in model.parameters()),
                               checkpoint_sha256=hashlib.sha256(
                                   (run/"models"/(method+".pt")).read_bytes()).hexdigest())
    results["wall_time_s"] = time.monotonic()-started
    (run / "logs/training_summary.json").write_text(json.dumps(results, indent=2))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"pdf.fonttype": 42, "ps.fonttype": 42})
    fig, axes = plt.subplots(1, 3, figsize=(11, 3))
    for method in ("M3","M4"):
        subset = [r for r in logs if r["method"] == method]
        for ax, field in zip(axes, ("train_supervised", "train_physics", "validation_trajectory_score")):
            ax.plot([r["epoch"] for r in subset], [r[field] for r in subset], label=method)
            ax.set(xlabel="Epoch", ylabel=field.replace("_"," "))
            ax.set_yscale("log")
            ax.grid(alpha=.2)
            ax.legend()
    fig.tight_layout()
    for ext in ("png","pdf"):
        fig.savefig(run / f"figures/training_curves.{ext}", dpi=250)
    print(json.dumps(results, indent=2))
    import subprocess
    import sys
    subprocess.run([sys.executable, str(Path(__file__).with_name("report.py")),
                    "--run", str(run)], check=True)


if __name__ == "__main__":
    main()
