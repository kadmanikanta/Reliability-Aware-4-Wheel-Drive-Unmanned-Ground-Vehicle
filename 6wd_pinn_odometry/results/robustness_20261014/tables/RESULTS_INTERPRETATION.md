# Measured interpretation

Neural correction improves the familiar C0–C3 pooled benchmark, but can degrade
already accurate nominal straight odometry. Median aggregation handles one bad
encoder per side; same-side majority faults defeat it.

On unseen C4, M2 position RMSE is 0.2040 m while M3/M4 reach 0.8828/0.8812 m.
On G1, M2 remains 0.2040 m while M3/M4 reach 0.6452/0.6370 m. The neural models
therefore do not establish general robustness to unseen encoder faults.

Across five seeds, M4 has lower mean position RMSE for C0/C2 and higher error for
C1/C3. C3 is 0.0302 ± 0.0044 m for M3 and 0.0381 ± 0.0133 m for M4.
The physics loss does not establish consistent superiority. No test-driven
retuning, best-test-seed selection or statistical significance claim is made.

Physical low friction increases M1/M2 position RMSE from 0.2447 m to 0.5820 m.
Frozen normal-friction M3/M4 reach 0.6700/0.6716 m under low friction, worse in
position than M2 despite lower heading RMSE. This is a measured transfer failure,
not a successful slip-robust neural odometry result. An instantaneous wheel-only
residual network lacks independent body-motion sensing to resolve arbitrary slip.

- Simulation only. Hardware, IMU fusion, online neural ROS deployment, calibrated
  terrain, payload studies, friction sweeps and physical-slip training remain future work.
- M4 uses a multi-step kinematic regularizer and training truth transitions. It is
  not a general PDE PINN or full contact-dynamics solver.
- Two friction settings, one continuous session each, three repeats per motion.
  Environment order and simulator seeds were not randomized.
- Five neural seeds quantify variation on one fixed dataset. SD is not a confidence
  interval or uncertainty across environments/robots.
- C0–C3 share fault definitions with training. C4/G1 expose adverse generalization.
  C5 retains valid timestamps; true dropout/frozen time remains untested.
- One baseline test failed the fixed 100 ms timing limit (136 ms) and was replaced
  before training. Rejected data remain. One baseline training duplicate and twelve
  physical duplicates use the live first-sample/zero-dt-skip policy.
- Low-friction startup timing initially failed; retained retry and all accepted
  recording audits passed. Numerical differentiation causes brief control transients.
- Existing flake8 reports 44 warnings; one package test passes and one is skipped.
  Root whitespace checks flag pre-existing CRLF changes. These sources are preserved.
- Installation was verified in the existing Ubuntu-24.04 WSL workspace, not a fresh
  machine. Checkpoints/environments are local ignored artifacts; cloning requires
  retraining or separately distributed checkpoints.
- Collection began 14 October 2026. Final validation/documentation resumed 15 October
  after interruption. This package was not completed within the original two-hour
  wall-clock deadline.
