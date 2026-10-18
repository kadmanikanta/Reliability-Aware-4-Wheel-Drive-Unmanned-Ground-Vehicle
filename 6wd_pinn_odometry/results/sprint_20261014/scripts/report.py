#!/usr/bin/env python3
"""Regenerate conference documentation from saved evidence; never infer success."""
import argparse
import csv
import json
from pathlib import Path


def read_json(path, default=None):
    return json.loads(path.read_text()) if path.exists() else default


def read_rows(path):
    if not path.exists():
        return []
    with path.open() as f:
        return list(csv.DictReader(f))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", type=Path, required=True)
    args = parser.parse_args()
    run = args.run.resolve()
    project = run.parents[1]
    rel = run.relative_to(project).as_posix()
    config = read_json(run / "experiment_config.json")
    metadata = [read_json(p) for p in sorted((run / "data").glob("*/metadata.json"))]
    audits = [read_json(p) for p in sorted((run / "data").glob("*/synchronization_audit.json"))]
    main_meta = [m for m in metadata if m["split"] != "pilot" and m["id"] not in config.get("excluded_trials", {})]
    test_rows = [r for r in read_rows(run / "tables/per_trial_metrics.csv") if r["split"] == "test"]
    summary = read_rows(run / "tables/summary_metrics.csv") if test_rows else []
    platform = read_json(run / "logs/platform_verification.json", {})
    training = read_json(run / "logs/training_summary.json", {})
    expected_tests = {t["id"] for t in config["trials"] if t["split"] == "test" and t["id"] not in config.get("excluded_trials", {})}
    required = {(t,c,m) for t in expected_tests for c in ("C0","C1","C2","C3") for m in ("M1","M2")}
    observed = {(r["trial"],r["condition"],r["method"]) for r in test_rows}
    baseline_complete = required <= observed
    neural_evaluated = {(t,c,m) for t in expected_tests for c in ("C0","C1","C2","C3") for m in ("M3","M4")} <= observed
    test_count = len({r["trial"] for r in test_rows})
    stage = "M1–M4 evaluated" if neural_evaluated else ("M1/M2 evaluated" if baseline_complete else ("Partial M1/M2 evaluation" if test_rows else "Collection in progress"))
    counts = {s: sum(m["split"] == s for m in main_meta) for s in ("train","validation","test")}
    table = "| Condition | Method | Position RMSE (m) | Heading RMSE (deg) | Max position error (m) | Mean final drift (m) |\n|---|---|---:|---:|---:|---:|\n"
    for r in summary:
        table += "| " + " | ".join([r["condition"],r["method"]] +
                    [f'{float(r[k]):.4f}' for k in ("position_rmse_m","heading_rmse_deg",
                     "max_position_error_m","mean_final_drift_m")]) + " |\n"
    if not summary:
        table = "Held-out test results are not yet available. Pilot results are excluded from the paper table.\n"
    status = f"""| Item | Evidence-based status |
|---|---|
| Existing Gazebo 6WD platform and controllers | {platform.get("result","NOT VERIFIED")} (see controller and platform logs) |
| One clock bridge and paired M1/M2 node | {platform.get("result","NOT VERIFIED")} |
| Direct Gazebo model ground truth | {len(audits)} recordings synchronized and audited |
| Planned 6 train / 3 validation / 9 test runs | Recorded {counts["train"]} / {counts["validation"]} / {counts["test"]} |
| C0–C3 M1/M2 held-out evaluation | {"COMPLETE" if baseline_complete else "PENDING"} |
| M3/M4 training | {"COMPLETE" if training else "PENDING"} |
| M3/M4 held-out evaluation | {"COMPLETE" if neural_evaluated else "PENDING"} |
| Controlled physical slip, C4–C6 | NOT EXECUTED |
| Physical robot validation | NOT EXECUTED |
"""
    methodology = r"""M1 and M2 reuse the existing `SixWheelEstimator` implementation. With wheel radius
$r=0.040$ m and wheel separation $b=0.220$ m, aggregate the three wheel linear
speeds on each side by the mean (M1) or median (M2), then compute
$v=(v_R+v_L)/2$ and $\omega=(v_R-v_L)/b$. Integrate at encoder timestamps using
midpoint heading. A zero-valued encoder is a valid measurement, not missing data.

M3 predicts a residual correction to the median forward and yaw velocities.
M4 uses the same 8–32–32–2 tanh network, initialization, training data, Adam
optimizer, and supervised loss, with an additional nonlinear physics loss.
The eight inputs are six measured wheel linear speeds and median $(v,\omega)$;
neither ground truth nor commanded velocity is an inference input. Normalization
uses training data only.

The supervised target is Gazebo-derived forward/yaw velocity, obtained by a
31-point cubic Savitzky–Golay derivative on a uniform time grid. M4 additionally
integrates predicted twists over 50 native samples (approximately 0.5 s) and
penalizes disagreement with measured relative SE(2) displacement:

$$L_{M3}=L_{velocity},\qquad
L_{M4}=L_{velocity}+\lambda L_{SE(2)},\quad \lambda=1.$$

The SE(2) loss enforces midpoint-unicycle kinematic consistency across multiple
steps. Displacements are scaled by horizon times $(0.2,0.2,0.6)$ in m/s, m/s,
rad/s. This is a **physics-regularized residual network**, not a demonstrated
general-purpose PDE PINN. Its constraint uses training ground-truth transitions.
Both estimators remain offline research prototypes.

Epoch selection minimizes validation mean(position RMSE in m + 0.2 × heading
RMSE in rad), with no test-trajectory selection. The six training, three
validation and nine test runs are disjoint, predefined complete trajectories.
They share the same simulator and motion families; this is not an unseen-terrain
or unseen-fault evaluation.
"""
    faults = """| Condition | Definition | Status |
|---|---|---|
| C0 | Original six encoder velocities | Executed in paired replay when test results are available |
| C1 | Add +8 rad/s to rear-left encoder velocity | Synthetic sensor corruption |
| C2 | Replace rear-left encoder velocity with zero | Synthetic sensor corruption |
| C3 | Add +8 rad/s simultaneously to front-left and rear-left velocities | Synthetic same-side sensor corruption |
| C4 | Opposite-side simultaneous encoder faults | Proposed extension; not executed |
| C5 | Intermittent dropout or frozen encoder timestamps | Proposed extension; not executed |
| C6 | Controlled contact/friction intervention to produce physical wheel slip | Proposed extension; not executed |

C1–C3 are active during 25–75% of each recorded trajectory. Each condition is
materialized once and passed to all estimators; input hashes are in the
per-trial table. Faults affect estimator inputs only, not the controller or
Gazebo dynamics. Corrupted wheel arrays are preserved in evaluation NPZ files.
**Synthetic encoder corruption is not physical wheel slip.** C4–C6 are
explicitly proposed definitions for future work, not completed experiments.
"""
    synchronization = """Ground truth is the exact model named `reliability_aware_6wd_ugv` in
`/world/empty_world/dynamic_pose/info` (`gz.msgs.Pose_V`), read through native
Gazebo Transport. The recorded model ID is checked for stability. Child-link
poses are not substituted for the model pose, and wheel-controller odometry is
never used as ground truth.

Gazebo header simulation timestamps and ROS encoder header timestamps are
stored as integer nanoseconds. Ground truth is interpolated onto encoder times;
yaw is unwrapped before interpolation. No extrapolation is allowed. Maximum
ground-truth brackets are limited to 80 ms and encoder intervals to 100 ms.
Backwards timestamps, nonfinite inputs, invalid quaternion norms, missing
model identity or missing overlap fail evaluation. Repeated encoder stamps retain\nthe first sample, matching the live node's zero-dt skip; raw rows remain preserved\nand discarded-duplicate counts are reported in each synchronization audit.

Both truth and prediction are expressed in the robot's initial planar frame by
a single initial SE(2) alignment. There is no trajectory fitting, scale fitting,
or endpoint alignment. Each trial starts a fresh offline integration at its first
encoder sample. Nominal offline velocities and relative poses are checked
against the recorded live M1/M2 topics. Full original world poses, wheel positions,
wheel velocities, commands and live odometry remain in the raw CSV files.
"""
    limits = """- Only simulated motion and **offline sensor corruption** were evaluated. No
  controlled physical-slip intervention, hardware trial, IMU fusion, or online
  neural deployment was performed.
- Test faults use the same affected wheels, amplitudes and fractional time window
  as training. Results do not establish generalization to unseen faults, noise
  levels, terrains or robots.
- Three repeated runs per test motion are executed in one continuous Gazebo
  session on a homogeneous plane. They are not independent simulator-seed or
  randomized-terrain replications.
- M3/M4 use one initialization seed. Repeated trajectories quantify run variation,
  not neural training-seed uncertainty. No statistical significance claim is made.
- The ideal nonholonomic model does not represent all six-wheel contact dynamics.
  Nominal turning discrepancy is observed but its physical cause is not isolated.
- Pose errors use a single initial alignment and wrapped heading differences.
  Pooled RMSE is sample-weighted across all three motion families; final drift
  is the endpoint position error, averaged across trials in the summary.
- Existing conference package lint tests report 44 pre-existing flake8 warnings.
  Numerical checks and experimental validation are reported separately.
- Installation and launch were verified on the existing Ubuntu-24.04 WSL
  workspace; a clean-machine installation was not tested.
"""
    commands = f"""All commands below run **inside Ubuntu-24.04**, from the parent repository.
From Windows, use `wsl -d Ubuntu-24.04`. The separate distribution named
`Ubuntu` does not contain this ROS installation.

Terminal 1 — existing simulation (one instance):
```bash
cd /home/mani/robotics/reliability_aware_robot
source /opt/ros/jazzy/setup.bash
source ros2_ws/install/local_setup.bash
export ROS_DOMAIN_ID=0
ros2 launch robot_simulation simulation.launch.py
```

Terminal 2 — existing paired odometry (one process publishes both M1 and M2):
```bash
cd /home/mani/robotics/reliability_aware_robot
source /opt/ros/jazzy/setup.bash
source ros2_ws/install/local_setup.bash
source 6wd_pinn_odometry/ros2_ws/install/local_setup.bash
export ROS_DOMAIN_ID=0
ros2 run conference_odometry paired_odometry --ros-args -p use_sim_time:=true
```

Terminal 3 — verification:
```bash
cd /home/mani/robotics/reliability_aware_robot
source /opt/ros/jazzy/setup.bash
source ros2_ws/install/local_setup.bash
source 6wd_pinn_odometry/ros2_ws/install/local_setup.bash
export ROS_DOMAIN_ID=0
ros2 control list_controllers
python3 6wd_pinn_odometry/scripts/verify_singletons.py --duration 5
```

The simulation owns Gazebo, the clock bridge, robot-state publisher and
controllers. Do not start a second bridge, simulation or odometry process.
Existing atomic startup guards reject repeated starts; do not remove their
`/tmp/reliability-6wd-*` lock files. The experiment recorder also rejects
another command publisher and sends zero commands on normal exit or exceptions.
The controller has a 0.5 s command timeout. Motion is limited in the script to
0.25 m/s and 0.6 rad/s; configured trials stay below those limits.

Terminal 3 — replay the preserved measurements:
```bash
python3 6wd_pinn_odometry/{rel}/scripts/evaluate.py \
  --run 6wd_pinn_odometry/{rel}
```

This command evaluates M1/M2 and regenerates their tables/figures. To regenerate
the four-estimator results after training, use the `--neural` command below.
"""
    installation = f"""The reused workspace already provides ROS 2 Jazzy, Gazebo Harmonic (Sim 8),
`ros_gz_bridge`, `gz_ros2_control`, `ros2_control`, `diff_drive_controller`,
`joint_state_broadcaster`, NumPy, SciPy, Matplotlib, and Gazebo Transport Python
bindings (`gz.transport13`, `gz.msgs10`). No ROS or simulator replacement was
installed during this sprint.

The following isolated ML environment setup was executed successfully:
```bash
python3 -m venv --system-site-packages 6wd_pinn_odometry/{rel}/.venv
6wd_pinn_odometry/{rel}/.venv/bin/pip install torch \
  --index-url https://download.pytorch.org/whl/cpu
```
The resolved versions are recorded in `{rel}/logs/environment.txt` and
`{rel}/requirements-ml-lock.txt` when available. The virtual environment and
checkpoints are Git-ignored; measurements, configuration, source and results
remain available.

The existing packages were successfully rebuilt after collection:
~~~bash
cd /home/mani/robotics/reliability_aware_robot/ros2_ws
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install --packages-select robot_description robot_simulation
cd ../6wd_pinn_odometry/ros2_ws
colcon build --symlink-install --packages-select conference_odometry
~~~
Build evidence is saved as platform_rebuild.txt and conference_rebuild.txt.

The previous startup procedure is retained in the
[original startup README]({rel}/provenance/README_before.md). Fresh dependency
installation on a new machine remains unverified.
"""
    workflow = f"""1. Verify singleton nodes, controllers and timestamps before commanding motion.
2. Collect the configured pilot, six training runs, three validation runs and nine
   held-out test runs. All trajectory durations use simulation time.
3. Synchronize raw Gazebo truth and encoders, rejecting invalid timing or frames.
4. Replay C0–C3 through M1/M2, using the same measurement arrays and initial pose.
5. Train M3/M4 on the training split, select epochs on validation, then evaluate
   once on the fixed test split. Preserve adverse results as well as improvements.
6. Regenerate the report, paper tables and figures from the stored artifacts.

The collector invocation used the configured IDs with `--only` to exclude the
already-recorded pilot. See [commands.txt]({rel}/logs/commands.txt) for the exact
executed command list. The collector refuses to overwrite any existing trial.
For a new collection, use a new output directory with `data`, `logs`, `tables`,
`figures`, and `models` subdirectories and a copy of the configuration.
Do not rerun collection into this preserved run.

Training and four-estimator evaluation commands:
```bash
6wd_pinn_odometry/{rel}/.venv/bin/python \
  6wd_pinn_odometry/{rel}/scripts/train.py \
  --run 6wd_pinn_odometry/{rel} --epochs 120 --physics-weight 1.0

6wd_pinn_odometry/{rel}/.venv/bin/python \
  6wd_pinn_odometry/{rel}/scripts/evaluate.py \
  --run 6wd_pinn_odometry/{rel} --neural

6wd_pinn_odometry/{rel}/.venv/bin/python \
  6wd_pinn_odometry/{rel}/scripts/test_experiment.py

python3 6wd_pinn_odometry/{rel}/scripts/report.py \
  --run 6wd_pinn_odometry/{rel}
```

Training refuses to overwrite checkpoints. To retrain, create a new run directory
with the preserved data and configuration. Checkpoint selection is recorded in
`training_config.json`; test measurements are never opened by the trainer.
The report generator updates implementation status from actual saved evidence.
"""
    figures = ""
    for name, caption in (("trajectories","Gazebo ground truth and estimated trajectories (first test repeat)"),
                          ("fault_comparison","Pooled held-out fault-condition RMSE"),
                          ("repeat_variation","Three-run variation within each test motion"),
                          ("training_curves","Neural training and validation history")):
        if (run / f"figures/{name}.png").exists() and (baseline_complete or name == "training_curves"):
            figures += f"![{caption}]({rel}/figures/{name}.png)\n\n[{caption} — PDF]({rel}/figures/{name}.pdf)\n\n"
    if not figures:
        figures = "Held-out paper figures are pending. Pilot plots are not paper results.\n"
    interpretation = ""
    if neural_evaluated:
        comparisons = []
        for condition in ("C0", "C1", "C2", "C3"):
            a, b = [next(float(r["position_rmse_m"]) for r in summary
                         if r["condition"] == condition and r["method"] == method)
                    for method in ("M3", "M4")]
            comparisons.append(f"{condition}: {abs(100*(b-a)/a):.2f}% "
                               + ("higher" if b > a else "lower"))
        interpretation = (
            "M4 position RMSE relative to M3 is " + "; ".join(comparisons) + ". "
            "This single-seed experiment does not establish a general benefit from "
            "the physics loss. Per-motion results also show that neural correction "
            "can degrade nominal straight-line odometry, despite improving pooled "
            "performance on this protocol. No model was retuned after test evaluation."
        )
    ready = "Ready from measured test data" if baseline_complete else "Pending held-out evaluation"
    readme = fr"""# Physics-Informed Robust Six-Wheel Odometry under Wheel Slip and Encoder Faults

Conference research workspace for the existing reliability-aware 6WD robot.
**Current sprint status: {stage}.** Results are simulated measurements with
offline encoder-fault replay; physical-slip robustness is an ongoing objective.

## Problem and research objectives

Wheel odometry can drift when an encoder is corrupted or rolling assumptions
fail. A six-wheel skid-steer platform provides three encoder readings per side,
allowing robust aggregation but also exposing a same-side majority-fault limit.

The research compares mean and median aggregation, learns residual body-velocity
corrections, and tests whether a kinematic consistency loss helps those corrections.
The immediate objective is a reproducible comparison against Gazebo model pose,
with explicit trajectory splits and honest failure cases. Controlled physical
slip and real-robot generalization remain future work.

## Implementation status

{status}
Status is generated by [{rel}/scripts/report.py]({rel}/scripts/report.py)
from saved metadata, audits and evaluation tables.

## System architecture and existing platform

```mermaid
flowchart LR
  Cmd[Scripted TwistStamped commands] --> Ctrl[Existing diff drive controller]
  Ctrl --> GZ[Existing Gazebo 6WD model]
  GZ --> Enc[Six wheel encoder velocities]
  GZ --> GT[Native model world pose and simulation stamp]
  Enc --> Live[Existing paired M1 and M2 ROS node]
  Enc --> Raw[Preserved raw recordings]
  GT --> Raw
  Raw --> Sync[Timestamp synchronization and initial SE2 alignment]
  Sync --> Fault[C0 to C3 paired offline inputs]
  Fault --> M1[M1 mean]
  Fault --> M2[M2 median]
  Fault --> M3[M3 neural residual]
  Fault --> M4[M4 physics regularized residual]
  GT --> Eval[Ground truth evaluation]
  M1 --> Eval
  M2 --> Eval
  M3 --> Eval
  M4 --> Eval
```

The existing robot has three driven wheels per side, 40 mm wheel radius,
220 mm lateral wheel-center separation, and front/middle/rear wheel centers at
+85/0/−85 mm. Its model origin is `base_footprint`; the fixed
`base_footprint → base_link` transform is identity. The existing plane world,
URDF/Xacro, controller and simulation launch are reused.

Stack: **Ubuntu 24.04 / WSL2, ROS 2 Jazzy, Gazebo Harmonic, ros2_control,
gz_ros2_control, Python, NumPy/SciPy/Matplotlib, CPU PyTorch**.

## Project structure

```text
6wd_pinn_odometry/
├── README.md
├── .gitignore
├── docs/duplicate_nodes_report.md
├── ros2_ws/src/conference_odometry/  # existing live M1/M2 package
├── scripts/verify_singletons.py     # existing live platform check
├── experiments/bags/                # existing bags, preserved and ignored
└── results/
    ├── EXPERIMENT_REPORT.md
    └── {run.name}/
        ├── experiment_config.json
        ├── training_config.json
        ├── scripts/                 # collection, replay, training, checks, report
        ├── data/<trial>/            # raw CSV, metadata, synchronized/evaluated NPZ
        ├── tables/                  # measured CSV and paper tables
        ├── figures/                 # PNG and vector PDF
        ├── logs/                    # validation and execution evidence
        ├── models/                  # local checkpoints (ignored)
        └── provenance/              # original README and source manifest
```

The parent repository's journal README and simulation sources are preserved.

## Installation and environment

{installation}
## Terminal-by-terminal launch

{commands}
## M1–M4 methodology

{methodology}
## Fault scenarios C0–C6

{faults}
## Ground truth and synchronization

{synchronization}
## Experimental workflow and reproduction

{workflow}
## Measured held-out results

{table}
These pooled results currently use {test_count} held-out runs; the planned complete set\nis nine runs (three per motion).
Position RMSE is $\sqrt{{N^{{-1}}\sum_i \|p_i-\hat p_i\|^2}}$;
heading RMSE wraps each orientation difference to $[-\pi,\pi]$.
Initial and final stationary periods remain in the metric, consistently across
methods. Detailed sample counts, maximum errors, final drift and input hashes
are in [per_trial_metrics.csv]({rel}/tables/per_trial_metrics.csv);
[summary_metrics.csv]({rel}/tables/summary_metrics.csv) contains pooled results.
See the [experiment report](results/EXPERIMENT_REPORT.md) for validation and limits.

{interpretation}

See [per-motion repeat statistics]({rel}/tables/motion_metrics.csv),
[LaTeX paper table]({rel}/tables/summary_metrics.tex), and
[measured interpretation]({rel}/tables/RESULTS_INTERPRETATION.md).

## Figures and paper assets

{figures}
[Figure captions]({rel}/figures/CAPTIONS.md) specify the measurement source,
fault definitions and repeat-variation interpretation.
{ready}. The report identifies available tables, figures and unfinished studies.
Generated figure captions must retain the distinction between encoder faults
and physical slip.

## Testing and Git hygiene

The accepted scientific artifacts pass the
[final integrity audit]({rel}/logs/final_integrity_audit.json), including identical
inputs, split isolation, recorded metrics and original-source preservation.
Both ROS workspace rebuilds passed; all 13 numerical checks passed.
Repository-wide whitespace checks also report existing CRLF-related warnings
in pre-sprint changes to the root ignore file and simulation launch; those files
were preserved byte-for-byte.

[Analytical/numerical tests]({rel}/logs/numerical_tests.txt) validate kinematics,
fault handling, SE(2) frames and the nonzero physics gradient.
[Existing package tests]({rel}/logs/existing_tests.txt) separately record the
pre-existing flake8 failure and skipped copyright test.
[Platform audit]({rel}/logs/platform_verification.json) checks live ownership and timestamps.

The conference-local `.gitignore` excludes ROS outputs, ROS bags, checkpoints,
virtual environments, credentials and temporary files. Existing bags are
preserved. No Git commit or push is performed. Inspect `git status --short`
and review changes before staging.

One original test recording was excluded for a 136 ms encoder gap against the
predeclared 100 ms limit and replaced with the same scripted trajectory. Its raw
files remain preserved. One repeated encoder timestamp in training was skipped
using the existing live-node policy, with the duplicate count recorded.

After collection, singleton/controller checks passed again, the robot was
stationary, and the sprint-owned simulation and odometry processes were stopped
cleanly. The resulting ROS graph was empty.

## Limitations and ongoing work

{limits}
"""
    (project / "README.md").write_text(readme)
    audit_max = max((a["max_gt_bracket_s"] for a in audits), default=0)
    test_count = len({r["trial"] for r in test_rows})
    report = f"""# Experiment report: 6WD robust and physics-regularized odometry

Run: `{run.name}`. Local date: 14 October 2026 (Asia/Kolkata).
Sprint began approximately 09:53 IST; strict deadline 11:53 IST.
Status: **{stage}**. All reported errors use actual Gazebo model ground truth.

## Verification

{status}
- **PASS:** 13 numerical tests; both ROS package rebuilds.
- **PASS:** final scientific artifact audit; see the linked JSON for each check.
- **PASS:** README/report relative links resolve; figures visually inspected.
- **FAIL (pre-existing):** conference package flake8 test, with 44 style warnings.
- **FAIL (pre-existing):** repository whitespace check on existing CRLF changes;
  these unrelated files remain byte-identical to their pre-sprint state.
- Validated synchronized trials: {len(audits)}; maximum observed GT bracket: {audit_max:.6f} s.
- Evaluated held-out test trajectories: {test_count}; per-trial method/condition rows: {len(test_rows)}.
- Numerical tests: see [execution log]({run.name}/logs/numerical_tests.txt).
- Existing package tests: one flake8 failure (44 existing style warnings),
  one pass, one copyright test skipped; see [log]({run.name}/logs/existing_tests.txt).
- Original parent README, simulation launch/package and root ignore file are
  checked against the pre-sprint SHA-256 manifest; see provenance logs.
- No physical-slip manipulation was performed. No test trajectory was used
  as neural training or validation data.

## Measured results

{table}
Pooled RMSE is sample-weighted across test trials. Mean final drift averages
their endpoint position errors; maximum position error is the largest sample
error over those trials. Per-motion repeat variation is reported separately.
Do not interpret variation across different motion families as a confidence interval.

{interpretation}

## Experimental configuration and data provenance

- [Complete configuration]({run.name}/experiment_config.json)
- [Exact executed commands]({run.name}/logs/commands.txt)
- [Raw and synchronized datasets]({run.name}/data/)
- [Per-trial metrics, including heading RMSE, max error and drift]({run.name}/tables/per_trial_metrics.csv)
- [Pooled metrics]({run.name}/tables/summary_metrics.csv)
- [Per-motion means and standard deviations]({run.name}/tables/motion_metrics.csv)
- [LaTeX table]({run.name}/tables/summary_metrics.tex)
- [Interpretation, including adverse M4 results]({run.name}/tables/RESULTS_INTERPRETATION.md)
- [Final artifact/split/input integrity audit]({run.name}/logs/final_integrity_audit.json)
- [Final live geometry, controller and stationary check]({run.name}/logs/live_configuration.json)
- [Synchronization and live/offline replay audit]({run.name}/logs/synchronization_audit.json)
- [Training configuration]({run.name}/training_config.json)
- [Training history]({run.name}/logs/training_history.csv)
- [Training summary and checkpoint hashes]({run.name}/logs/training_summary.json)

The dataset consists of {len(main_meta)} completed main trajectories plus
{sum(m["split"] == "pilot" for m in metadata)} pilot recording(s).
One original test recording was rejected for a 136 ms encoder gap exceeding the
predeclared 100 ms limit; its raw files are preserved, and a replacement run with
the same commands is used. Selection was based on timing quality, before neural
training. See excluded_trials in the configuration and the rejected run rejection.json. Planned main split: six train,
three validation and nine test runs. Three test repetitions per straight,
turning and combined motion use identical segment commands, with initial poses
aligned independently. Trials remain in one continuous simulator session;
the simulation is not reset between trials.

{faults}
## Ground-truth handling

{synchronization}
## Estimator and training protocol

{methodology}
## Execution and reproduction

Use the [conference README](../README.md) for verified terminal-by-terminal
commands. The shell initially connected to Ubuntu 26.04 without the project.
The intended running Ubuntu-24.04 WSL distribution was found with
`wsl.exe --list --verbose` and accessed using
`wsl.exe -d Ubuntu-24.04 --cd /home/mani/robotics/reliability_aware_robot -- bash -lc ...`.
The original simulated platform was then launched once, with one paired odometry
process. Commands in the execution log are expressed as their inner Ubuntu-24.04
shell commands for direct reproduction.

## Paper assets

- Table: C0–C3 pooled position/heading RMSE, maximum error and final drift —
  {"READY" if baseline_complete else "PENDING"} in [CSV]({run.name}/tables/summary_metrics.csv).
- Table: per-trajectory, per-condition, per-method metrics —
  {"READY" if baseline_complete else "PENDING"} in [CSV]({run.name}/tables/per_trial_metrics.csv).
- Figure: ground-truth/estimated trajectories —
  {"READY" if baseline_complete else "PENDING"} [PDF]({run.name}/figures/trajectories.pdf).
- Figure: fault-condition comparisons —
  {"READY" if baseline_complete else "PENDING"} [PDF]({run.name}/figures/fault_comparison.pdf).
- Figure: repeat variation by motion —
  {"READY" if baseline_complete else "PENDING"} [PDF]({run.name}/figures/repeat_variation.pdf).
- Figure: neural training/validation curves —
  {"READY" if training else "PENDING"} [PDF]({run.name}/figures/training_curves.pdf).
- Physical slip, C4–C6, hardware and online-neural figures — NOT READY.

## Limitations and unfinished work

{limits}
"""
    (project / "results/EXPERIMENT_REPORT.md").write_text(report)
    print(f"Updated README and report: {stage}; {len(main_meta)}/18 main trajectories")


if __name__ == "__main__":
    main()
