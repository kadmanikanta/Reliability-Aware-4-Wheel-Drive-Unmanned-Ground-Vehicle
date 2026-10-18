# Experiment report: 6WD robust and physics-regularized odometry

Run: `sprint_20261014`. Local date: 14 October 2026 (Asia/Kolkata).
Sprint began approximately 09:53 IST; strict deadline 11:53 IST.
Status: **M1–M4 evaluated**. All reported errors use actual Gazebo model ground truth.

## Verification

| Item | Evidence-based status |
|---|---|
| Existing Gazebo 6WD platform and controllers | PASS (see controller and platform logs) |
| One clock bridge and paired M1/M2 node | PASS |
| Direct Gazebo model ground truth | 19 recordings synchronized and audited |
| Planned 6 train / 3 validation / 9 test runs | Recorded 6 / 3 / 9 |
| C0–C3 M1/M2 held-out evaluation | COMPLETE |
| M3/M4 training | COMPLETE |
| M3/M4 held-out evaluation | COMPLETE |
| Controlled physical slip, C4–C6 | NOT EXECUTED |
| Physical robot validation | NOT EXECUTED |

- **PASS:** 13 numerical tests; both ROS package rebuilds.
- **PASS:** final scientific artifact audit; see the linked JSON for each check.
- **PASS:** README/report relative links resolve; figures visually inspected.
- **FAIL (pre-existing):** conference package flake8 test, with 44 style warnings.
- **FAIL (pre-existing):** repository whitespace check on existing CRLF changes;
  these unrelated files remain byte-identical to their pre-sprint state.
- Validated synchronized trials: 19; maximum observed GT bracket: 0.018000 s.
- Evaluated held-out test trajectories: 9; per-trial method/condition rows: 144.
- Numerical tests: see [execution log](sprint_20261014/logs/numerical_tests.txt).
- Existing package tests: one flake8 failure (44 existing style warnings),
  one pass, one copyright test skipped; see [log](sprint_20261014/logs/existing_tests.txt).
- Original parent README, simulation launch/package and root ignore file are
  checked against the pre-sprint SHA-256 manifest; see provenance logs.
- No physical-slip manipulation was performed. No test trajectory was used
  as neural training or validation data.

## Measured results

| Condition | Method | Position RMSE (m) | Heading RMSE (deg) | Max position error (m) | Mean final drift (m) |
|---|---|---:|---:|---:|---:|
| C0 | M1 | 0.2040 | 18.8912 | 0.4559 | 0.2526 |
| C0 | M2 | 0.2040 | 18.8912 | 0.4559 | 0.2526 |
| C0 | M3 | 0.0250 | 2.0322 | 0.0794 | 0.0295 |
| C0 | M4 | 0.0267 | 2.1102 | 0.0855 | 0.0310 |
| C1 | M1 | 1.6415 | 88.5816 | 3.0071 | 2.6770 |
| C1 | M2 | 0.2040 | 18.8912 | 0.4559 | 0.2526 |
| C1 | M3 | 0.0273 | 2.6097 | 0.0733 | 0.0443 |
| C1 | M4 | 0.0299 | 2.7491 | 0.0824 | 0.0482 |
| C2 | M1 | 1.0041 | 90.5645 | 2.4156 | 1.7265 |
| C2 | M2 | 0.2040 | 18.8912 | 0.4559 | 0.2526 |
| C2 | M3 | 0.0306 | 2.8212 | 0.1017 | 0.0431 |
| C2 | M4 | 0.0289 | 2.8075 | 0.0950 | 0.0396 |
| C3 | M1 | 1.2004 | 105.4511 | 2.5256 | 1.9490 |
| C3 | M2 | 1.1077 | 98.5037 | 2.4114 | 1.4857 |
| C3 | M3 | 0.0327 | 3.2711 | 0.1181 | 0.0382 |
| C3 | M4 | 0.0324 | 3.3333 | 0.1140 | 0.0365 |

Pooled RMSE is sample-weighted across test trials. Mean final drift averages
their endpoint position errors; maximum position error is the largest sample
error over those trials. Per-motion repeat variation is reported separately.
Do not interpret variation across different motion families as a confidence interval.

M4 position RMSE relative to M3 is C0: 6.89% higher; C1: 9.56% higher; C2: 5.43% lower; C3: 1.08% lower. This single-seed experiment does not establish a general benefit from the physics loss. Per-motion results also show that neural correction can degrade nominal straight-line odometry, despite improving pooled performance on this protocol. No model was retuned after test evaluation.

## Experimental configuration and data provenance

- [Complete configuration](sprint_20261014/experiment_config.json)
- [Exact executed commands](sprint_20261014/logs/commands.txt)
- [Raw and synchronized datasets](sprint_20261014/data/)
- [Per-trial metrics, including heading RMSE, max error and drift](sprint_20261014/tables/per_trial_metrics.csv)
- [Pooled metrics](sprint_20261014/tables/summary_metrics.csv)
- [Per-motion means and standard deviations](sprint_20261014/tables/motion_metrics.csv)
- [LaTeX table](sprint_20261014/tables/summary_metrics.tex)
- [Interpretation, including adverse M4 results](sprint_20261014/tables/RESULTS_INTERPRETATION.md)
- [Final artifact/split/input integrity audit](sprint_20261014/logs/final_integrity_audit.json)
- [Final live geometry, controller and stationary check](sprint_20261014/logs/live_configuration.json)
- [Synchronization and live/offline replay audit](sprint_20261014/logs/synchronization_audit.json)
- [Training configuration](sprint_20261014/training_config.json)
- [Training history](sprint_20261014/logs/training_history.csv)
- [Training summary and checkpoint hashes](sprint_20261014/logs/training_summary.json)

The dataset consists of 18 completed main trajectories plus
1 pilot recording(s).
One original test recording was rejected for a 136 ms encoder gap exceeding the
predeclared 100 ms limit; its raw files are preserved, and a replacement run with
the same commands is used. Selection was based on timing quality, before neural
training. See excluded_trials in the configuration and the rejected run rejection.json. Planned main split: six train,
three validation and nine test runs. Three test repetitions per straight,
turning and combined motion use identical segment commands, with initial poses
aligned independently. Trials remain in one continuous simulator session;
the simulation is not reset between trials.

| Condition | Definition | Status |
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

## Ground-truth handling

Ground truth is the exact model named `reliability_aware_6wd_ugv` in
`/world/empty_world/dynamic_pose/info` (`gz.msgs.Pose_V`), read through native
Gazebo Transport. The recorded model ID is checked for stability. Child-link
poses are not substituted for the model pose, and wheel-controller odometry is
never used as ground truth.

Gazebo header simulation timestamps and ROS encoder header timestamps are
stored as integer nanoseconds. Ground truth is interpolated onto encoder times;
yaw is unwrapped before interpolation. No extrapolation is allowed. Maximum
ground-truth brackets are limited to 80 ms and encoder intervals to 100 ms.
Backwards timestamps, nonfinite inputs, invalid quaternion norms, missing
model identity or missing overlap fail evaluation. Repeated encoder stamps retain
the first sample, matching the live node's zero-dt skip; raw rows remain preserved
and discarded-duplicate counts are reported in each synchronization audit.

Both truth and prediction are expressed in the robot's initial planar frame by
a single initial SE(2) alignment. There is no trajectory fitting, scale fitting,
or endpoint alignment. Each trial starts a fresh offline integration at its first
encoder sample. Nominal offline velocities and relative poses are checked
against the recorded live M1/M2 topics. Full original world poses, wheel positions,
wheel velocities, commands and live odometry remain in the raw CSV files.

## Estimator and training protocol

M1 and M2 reuse the existing `SixWheelEstimator` implementation. With wheel radius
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
  READY in [CSV](sprint_20261014/tables/summary_metrics.csv).
- Table: per-trajectory, per-condition, per-method metrics —
  READY in [CSV](sprint_20261014/tables/per_trial_metrics.csv).
- Figure: ground-truth/estimated trajectories —
  READY [PDF](sprint_20261014/figures/trajectories.pdf).
- Figure: fault-condition comparisons —
  READY [PDF](sprint_20261014/figures/fault_comparison.pdf).
- Figure: repeat variation by motion —
  READY [PDF](sprint_20261014/figures/repeat_variation.pdf).
- Figure: neural training/validation curves —
  READY [PDF](sprint_20261014/figures/training_curves.pdf).
- Physical slip, C4–C6, hardware and online-neural figures — NOT READY.

## Limitations and unfinished work

- Only simulated motion and **offline sensor corruption** were evaluated. No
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

