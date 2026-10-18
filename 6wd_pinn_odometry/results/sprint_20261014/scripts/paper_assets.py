#!/usr/bin/env python3
"""Export paper tables and captions from measured held-out metrics."""
import argparse
import csv
from pathlib import Path

import numpy as np


def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", type=Path, required=True)
    args = parser.parse_args()
    run = args.run
    summary = rows(run/"tables/summary_metrics.csv")
    detail = rows(run/"tables/per_trial_metrics.csv")
    if {r["split"] for r in detail} != {"test"}:
        raise ValueError("Paper artifacts require held-out test data only")
    if len({r["trial"] for r in detail}) != 9:
        raise ValueError("Paper artifacts require all nine test trajectories")
    fields = ("position_rmse_m","heading_rmse_deg","max_position_error_m","final_drift_m")
    grouped = []
    methods = sorted({r["method"] for r in detail})
    for trajectory in ("straight","turning","combined"):
        for condition in ("C0","C1","C2","C3"):
            for method in methods:
                subset = [r for r in detail if r["trajectory"] == trajectory
                          and r["condition"] == condition and r["method"] == method]
                if len(subset) != 3:
                    raise ValueError("Expected exactly three repeats per motion/condition/method")
                row = dict(trajectory=trajectory,condition=condition,method=method,repeats=3)
                for field in fields:
                    values = [float(r[field]) for r in subset]
                    row[field+"_mean"] = np.mean(values)
                    row[field+"_std"] = np.std(values,ddof=1)
                grouped.append(row)
    with (run/"tables/motion_metrics.csv").open("w") as f:
        writer = csv.DictWriter(f,fieldnames=list(grouped[0]))
        writer.writeheader()
        writer.writerows(grouped)
    # booktabs is the only LaTeX package needed by these table fragments.
    table = [
        r"\begin{table*}[t]",r"\centering",
        r"\caption{Held-out simulated odometry under offline encoder corruption.",
        r"Each row pools nine trajectories (three repeats per motion).",
        r"Physical wheel slip was not experimentally manipulated.}",
        r"\label{tab:encoder-fault-odometry}",
        r"\begin{tabular}{llrrrr}",r"\toprule",
        r"Condition & Method & Position RMSE (m) & Heading RMSE ($^\circ$) & Max. error (m) & Mean final drift (m) \\",
        r"\midrule"]
    for r in summary:
        table.append(" & ".join([r["condition"],r["method"]]+
                     [f'{float(r[k]):.4f}' for k in ("position_rmse_m","heading_rmse_deg",
                      "max_position_error_m","mean_final_drift_m")])+r" \\")
    table += [r"\bottomrule",r"\end{tabular}",r"\end{table*}"]
    (run/"tables/summary_metrics.tex").write_text("\n".join(table)+"\n")
    md = ["# Measured results and interpretation","",
          "These observations are generated from the held-out test table. They do not establish physical-slip robustness.",
          "", "| Condition | M1 position RMSE | M2 position RMSE | M2 reduction vs M1 |",
          "|---|---:|---:|---:|"]
    for condition in ("C0","C1","C2","C3"):
        a,b = [next(float(r["position_rmse_m"]) for r in summary if r["condition"]==condition and r["method"]==m)
               for m in ("M1","M2")]
        md.append(f"| {condition} | {a:.4f} m | {b:.4f} m | {100*(a-b)/a:.2f}% |")
    if {"M3","M4"} <= set(methods):
        md += ["","| Condition | M3 position RMSE | M4 position RMSE | M4 reduction vs M3 |",
               "|---|---:|---:|---:|"]
        for condition in ("C0","C1","C2","C3"):
            a,b = [next(float(r["position_rmse_m"]) for r in summary if r["condition"]==condition and r["method"]==m)
                   for m in ("M3","M4")]
            md.append(f"| {condition} | {a:.4f} m | {b:.4f} m | {100*(a-b)/a:.2f}% |")
        md += ["","A negative reduction means worse performance. Model training uses one seed,",
               "and faults retain their training wheel identities, magnitudes and timing pattern.",
               "Do not infer unseen-fault generalization or statistical significance."]
    md += ["","M1 and M2 should nearly coincide in C0 because the three encoders on each side",
           "have almost identical simulated velocities. M2 tolerates one corrupted sensor per",
           "side but has no majority guarantee when two of three on one side are corrupted (C3).",
           "Nominal turning errors show a limitation of the ideal rolling kinematic model;",
           "the physical cause of that discrepancy has not been isolated.",
           "","Pooled results weight longer trajectories by their sample count.",
           "Use motion_metrics.csv to inspect the three-repeat mean and sample standard deviation",
           "within each motion; avoid interpreting pooled motion variability as a confidence interval."]
    (run/"tables/RESULTS_INTERPRETATION.md").write_text("\n".join(md)+"\n")
    captions = """# Paper figure and table captions

All figures are based on actual Gazebo model poses and measured encoders.
C1–C3 are offline encoder corruption, not controlled physical-slip interventions.

- **trajectories.pdf:** Ground-truth and estimated planar paths for the first
  held-out repeat of straight, turning and combined motion under C0–C3. Each
  panel uses a single initial SE(2) alignment; no trajectory fitting is applied.
- **fault_comparison.pdf:** Sample-weighted position and wrapped-heading RMSE
  across nine held-out trajectories per condition, compared against Gazebo model
  ground truth. Each estimator receives the identical six encoder measurements.
- **repeat_variation.pdf:** Mean position RMSE and sample standard deviation over
  three repeated test runs, separately for each motion and fault condition.
  Bars are run variation, not confidence intervals or neural-seed uncertainty.
- **training_curves.pdf:** Supervised training loss, SE(2) consistency loss and
  validation trajectory score for matched M3/M4 networks. Checkpoints are selected
  using validation data; test data do not contribute to these curves.
- **summary_metrics.tex:** Two-column LaTeX table of pooled error metrics, requiring
  the booktabs package. The reported mean final drift averages endpoint position
  errors over nine test runs. Maximum error is the largest sample error.
- **motion_metrics.csv:** Three-repeat mean and sample standard deviation of
  position RMSE, heading RMSE, maximum position error and final drift by motion,
  fault condition and estimator.

IEEE submission readiness still requires author review, appropriate citations,
paper-specific numbering and caption placement. No hardware or controlled-slip
figure is supplied.
"""
    (run/"figures/CAPTIONS.md").write_text(captions)
    if (run/"logs/training_history.csv").exists():
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        plt.rcParams.update({"font.size": 9, "pdf.fonttype": 42, "ps.fonttype": 42})
        history = rows(run/"logs/training_history.csv")
        fig, axes = plt.subplots(1, 3, figsize=(11, 3))
        for method in ("M3", "M4"):
            subset = [r for r in history if r["method"] == method]
            for ax, field in zip(axes, ("train_supervised", "train_physics", "validation_trajectory_score")):
                ax.plot([int(r["epoch"]) for r in subset], [float(r[field]) for r in subset], label=method)
                ax.set(xlabel="Epoch", ylabel=field.replace("_", " "))
                ax.set_yscale("log")
                ax.grid(alpha=.2)
                ax.legend()
        fig.tight_layout()
        for ext in ("png", "pdf"):
            fig.savefig(run/f"figures/training_curves.{ext}", dpi=250)
        plt.close(fig)
    print(f"Exported {len(grouped)} per-motion rows and {len(summary)} LaTeX table rows")


if __name__ == "__main__":
    main()
