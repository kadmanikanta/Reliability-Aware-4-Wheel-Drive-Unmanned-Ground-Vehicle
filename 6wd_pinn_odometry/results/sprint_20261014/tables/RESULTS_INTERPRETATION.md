# Measured results and interpretation

These observations are generated from the held-out test table. They do not establish physical-slip robustness.

| Condition | M1 position RMSE | M2 position RMSE | M2 reduction vs M1 |
|---|---:|---:|---:|
| C0 | 0.2040 m | 0.2040 m | -0.00% |
| C1 | 1.6415 m | 0.2040 m | 87.58% |
| C2 | 1.0041 m | 0.2040 m | 79.69% |
| C3 | 1.2004 m | 1.1077 m | 7.73% |

| Condition | M3 position RMSE | M4 position RMSE | M4 reduction vs M3 |
|---|---:|---:|---:|
| C0 | 0.0250 m | 0.0267 m | -6.89% |
| C1 | 0.0273 m | 0.0299 m | -9.56% |
| C2 | 0.0306 m | 0.0289 m | 5.43% |
| C3 | 0.0327 m | 0.0324 m | 1.08% |

A negative reduction means worse performance. Model training uses one seed,
and faults retain their training wheel identities, magnitudes and timing pattern.
Do not infer unseen-fault generalization or statistical significance.

M1 and M2 should nearly coincide in C0 because the three encoders on each side
have almost identical simulated velocities. M2 tolerates one corrupted sensor per
side but has no majority guarantee when two of three on one side are corrupted (C3).
Nominal turning errors show a limitation of the ideal rolling kinematic model;
the physical cause of that discrepancy has not been isolated.

Pooled results weight longer trajectories by their sample count.
Use motion_metrics.csv to inspect the three-repeat mean and sample standard deviation
within each motion; avoid interpreting pooled motion variability as a confidence interval.
